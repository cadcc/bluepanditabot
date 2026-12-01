import asyncio
import html
import re
import time
from typing import Dict, List, Optional, Set, Tuple

import httpx
from telegram import Bot, Message, Update
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import CallbackContext

from commands.base import Command
from commands.decorators import command
from config import mufasa
from config.logger import logger
from utils import try_delete, try_msg

# Accepts 12345678-5 or 12.345.678-5 (DV may be K/k).
RUT_REGEX = re.compile(r"^(?P<body>\d{1,3}(?:\.\d{3})+|\d{1,9})-(?P<dv>[0-9kK])$")

USAGE = "Uso: <code>/codigo 12345678-5</code> o <code>/codigo 12.345.678-5</code>"

# Telegram does not tell bots when a message is deleted, so the bot checks
# its /codigo answers every WATCH_INTERVAL seconds, for WATCH_DURATION seconds
# after the command, and resends any answer that is gone. Once WATCH_DURATION
# is up, the answer is deleted.
WATCH_INTERVAL = 30
WATCH_DURATION = 24 * 60 * 60

# Strong references to the running watchers, so they aren't garbage collected.
_watchers: Set[asyncio.Task] = set()


def asker_name(message: Message) -> str:
    """
    Name of who sent `message`, for the footer of the answer. Plain text, not
    a mention, so the asker isn't notified.
    """
    if message.sender_chat:  # anonymous group admin or a channel
        return message.sender_chat.title or "Anónimo"
    return message.from_user.full_name


def compute_dv(body: int) -> str:
    """Compute a RUT's digito verificador (modulo 11)."""
    total, factor = 0, 2
    for digit in reversed(str(body)):
        total += int(digit) * factor
        factor = factor + 1 if factor < 7 else 2
    remainder = 11 - total % 11
    if remainder == 11:
        return "0"
    if remainder == 10:
        return "K"
    return str(remainder)


def parse_rut(text: str) -> Optional[Tuple[int, str]]:
    """Return (body, dv) if text is a well formed RUT, None otherwise."""
    match = RUT_REGEX.match(text.strip())
    if not match:
        return None
    body = int(match.group("body").replace(".", ""))
    if body == 0:
        return None
    return body, match.group("dv").upper()


async def mufasa_get(client: httpx.AsyncClient, endpoint: str, params) -> List[dict]:
    """GET a MUFASA endpoint and return its JSON list."""
    response = await client.get(
        mufasa.base_url.rstrip("/") + "/" + endpoint,
        params=params,
        headers={
            "Authorization": f"Bearer {mufasa.token}",
            "Accept": "application/json",
        },
    )
    response.raise_for_status()
    return response.json()


async def fetch_carreras_of_rut(rut_body: int) -> List[Tuple[str, str]]:
    """
    Return the (nombre, estado_texto) of each carrera a RUT is or was enrolled
    in. If a carrera appears more than once, only its last appearance is kept
    (at the position of that last appearance).

    /carreras_alumnos only gives id_carrera, so the nombre is looked up in
    /carreras. MUFASA expects the RUT without its DV.
    """
    async with httpx.AsyncClient(timeout=30) as client:
        alumno = await mufasa_get(client, "carreras_alumnos", {"rut": str(rut_body)})
        last_estado: Dict[str, str] = {}
        for c in alumno:
            id_carrera = str(c.get("id_carrera"))
            last_estado.pop(id_carrera, None)  # move to its last position
            last_estado[id_carrera] = c.get("estado_texto") or "?"
        if not last_estado:
            return []

        carreras = await mufasa_get(client, "carreras", {"id_carrera[]": list(last_estado)})

    nombres: Dict[str, str] = {
        str(c.get("id_carrera")): c.get("nombre") for c in carreras if c.get("nombre")
    }
    return [
        (nombres.get(id_carrera, f"Carrera desconocida (id {id_carrera})"), estado)
        for id_carrera, estado in last_estado.items()
    ]


async def message_exists(bot: Bot, chat_id: int, message_id: int) -> bool:
    """
    Whether a message the bot sent still exists. Raises TelegramError if
    Telegram's answer doesn't tell.

    Asks Telegram to remove the message's reply markup, which it doesn't have:
    Telegram answers "message is not modified" if the message exists and
    "message to edit not found" if it was deleted. Nothing is changed either way.
    """
    try:
        await bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id)
    except BadRequest as e:
        error = str(e).lower()
        if "not modified" in error:
            return True
        if "not found" in error:
            return False
        raise
    return True


async def watch_answer(
    bot: Bot, answer: Message, text: str, command_message: Message
) -> None:
    """
    Resends a /codigo answer (`text`, as HTML) each time it is deleted, until
    WATCH_DURATION seconds after the command. Then deletes the answer.
    """
    deadline = time.monotonic() + WATCH_DURATION
    chat_id = answer.chat_id
    message_id = answer.message_id
    while time.monotonic() < deadline:
        await asyncio.sleep(WATCH_INTERVAL)
        try:
            exists = await message_exists(bot, chat_id, message_id)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after)
            continue
        except Forbidden as e:
            logger.warning(f"/codigo: stopped watching {chat_id}/{message_id}: {e}")
            return
        except TelegramError as e:
            logger.warning(f"/codigo: could not check {chat_id}/{message_id}: {e}")
            continue
        if exists:
            continue

        logger.info(f"/codigo: answer {chat_id}/{message_id} was deleted, resending")
        resent = await try_msg(
            bot,
            chat_id=chat_id,
            message_thread_id=command_message.message_thread_id,
            parse_mode="HTML",
            text=text,
            reply_to_message_id=command_message.message_id,
            allow_sending_without_reply=True,
        )
        if resent is None:
            return
        message_id = resent.message_id

    logger.info(f"/codigo: deleting answer {chat_id}/{message_id} after the watch window")
    await try_delete(bot, chat_id=chat_id, message_id=message_id)


@command(member_exclusive=True, group_exclusive=True)
async def codigo(update: Update, context: CallbackContext, cmd: Command) -> None:
    """
    Looks up a RUT in MUFASA and replies with its carreras' nombre and estado.
    Only works in the configured group. Answers that get deleted are resent.
    """

    async def reply(text: str, resend_if_deleted: bool = False) -> None:
        sent = await try_msg(
            context.bot,
            chat_id=update.message.chat_id,
            message_thread_id=update.message.message_thread_id,
            parse_mode="HTML",
            text=text,
            reply_to_message_id=update.message.message_id,
        )
        if sent is not None and resend_if_deleted:
            # Not application.create_task: the application waits for those
            # tasks when it stops, which would hold up a restart for hours.
            task = asyncio.create_task(
                watch_answer(context.bot, sent, text, update.message)
            )
            _watchers.add(task)
            task.add_done_callback(_watchers.discard)

    if not cmd.arg:
        await reply(USAGE)
        return

    rut_text = cmd.arg.strip()
    parsed = parse_rut(rut_text)
    if parsed is None:
        await reply(f"<code>{html.escape(rut_text)}</code> no es un RUT válido.\n{USAGE}")
        return

    body, dv = parsed
    expected_dv = compute_dv(body)
    if dv != expected_dv:
        await reply(
            f"El dígito verificador de <code>{html.escape(rut_text)}</code> "
            "no es válido."
        )
        return

    if not mufasa.base_url or not mufasa.token:
        logger.error("/codigo: MUFASA_BASE_URL or MUFASA_TOKEN is not set")
        await reply("MUFASA no está configurado en el bot.")
        return

    try:
        carreras = await fetch_carreras_of_rut(body)
    except httpx.HTTPStatusError as e:
        logger.error(f"/codigo: MUFASA responded HTTP {e.response.status_code}")
        await reply(f"MUFASA respondió con error HTTP {e.response.status_code}.")
        return
    except (httpx.HTTPError, ValueError) as e:
        logger.error(f"/codigo: MUFASA request failed: {type(e).__name__}: {e}")
        await reply("No se pudo consultar MUFASA.")
        return

    rut_display = f"{body}-{dv}"
    footer = f"\n\n<i>Consultado por {html.escape(asker_name(update.message))}</i>"
    if not carreras:
        await reply(
            f"No se encontraron carreras para <code>{rut_display}</code>.{footer}",
            resend_if_deleted=True,
        )
        return

    lines = [f"Carreras de <code>{rut_display}</code>:"]
    for nombre, estado in carreras:
        lines.append(f"• {html.escape(str(nombre))}: {html.escape(str(estado))}")
    await reply("\n".join(lines) + footer, resend_if_deleted=True)

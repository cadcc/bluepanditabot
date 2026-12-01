from telegram import Update
from telegram.ext import CallbackContext

import re

from commands.decorators import command, member_exclusive
from commands.base import Command
from config.logger import log_command
from utils import try_msg, guard_editable_bot_message, try_edit, try_delete, \
    guard_reply_to_message, guard_reply_to_bot_message, save_chat_data
from telegram import ForceReply, InlineKeyboardButton, InlineKeyboardMarkup, Message, Update
from telegram.ext import filters

tag_title = "\U0001F4A1 ATENCIÓN "

@command(member_exclusive=True)
async def new_group(update: Update, context: CallbackContext, cmd: Command) -> None:
    """
    Creates tag list
    """
    arg = cmd.get_arg_or_reply()
    if "%" in arg or ":" in arg:
        message = "Un grupo no puede llevar el caracter '%' o ':' en el nombre"
    elif arg:
        if "tag_groups" not in context.chat_data:
            context.chat_data["tag_groups"] = {}
        tag_groups = context.chat_data.get("tag_groups", {})
        if arg not in tag_groups:
            tag_groups[arg] = set()
            await save_chat_data(update, context)
            message = f"Grupo {arg} creado"
        else:
            message = f"Grupo {arg} ya existe"
    else:
        message = "No me mandaste un nombre de grupo..."

    await try_msg(context.bot,
                  chat_id=update.message.chat_id,
                  message_thread_id=update.message.message_thread_id,
                  parse_mode="HTML",
                  text=message)


@command(member_exclusive=True)
async def group_add(update: Update, context: CallbackContext, cmd: Command) -> None:
    """
    Adds a tag to a group
    """
    arg = cmd.get_arg_or_reply()
    arg = arg.split(" ")
    tag_groups = context.chat_data.get("tag_groups", {})
    if len(tag_groups) == 0:
        message = "Primero debes crear un grupo para poder agregar"
        await try_msg(context.bot,
                      chat_id=update.message.chat_id,
                      message_thread_id=update.message.message_thread_id,
                      parse_mode="HTML",
                      text=message)
    else:
        keyboard = []
        tags = "%".join(arg)
        tg = list(tag_groups.keys())
        for i in range(0, len(tg)-1, 2):
            keyboard.append(
                [
                    InlineKeyboardButton(
                        tg[i], callback_data="gadd:"+tg[i]+"%"+tags),
                    InlineKeyboardButton(
                        tg[i+1], callback_data="gadd:"+tg[i+1]+"%"+tags),
                ]
            )
        if len(tg) % 2:
            keyboard.append([InlineKeyboardButton(
                tg[-1], callback_data="gadd:"+tg[-1]+"%"+tags)])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "Seleccione el grupo al cual agregar a \n"+"\n".join(arg), reply_markup=reply_markup)


async def gadd(update: Update, context: CallbackContext) -> None:
    tag_groups = context.chat_data.get("tag_groups", dict())

    query = update.callback_query
    await query.answer()
    answer = query.data.split(":")[1]
    answer = answer.split("%")
    group = answer[0]
    nametags = answer[1:]
    added = []
    ignored = []
    for nametag in nametags:
        if nametag not in tag_groups[group]:
            tag_groups[group].add(nametag)
            added.append(nametag)
        else:
            ignored.append(nametag)
    if added:
        await save_chat_data(update, context)
    response = "En el grupo " + group + "...\n"
    if added:
        response += "\n\U0001F4A1 Taggeare a \n- "+"\n- ".join(added)
    if ignored:
        response += "\n\U0001F44D Ya se encontraban en el grupo: \n- " + \
            "\n- ".join(ignored)
    await query.edit_message_text(text=response, parse_mode="HTML")


@command(member_exclusive=True)
async def group_rm(update: Update, context: CallbackContext, cmd: Command) -> None:
    """
    Removes a tag from a group
    """
    arg = cmd.get_arg_or_reply()
    arg = arg.split(" ")
    tag_groups = context.chat_data.get("tag_groups", {})
    if len(tag_groups) == 0:
        message = "Primero debes crear un grupo para poder quitar"
        await try_msg(context.bot,
                      chat_id=update.message.chat_id,
                      message_thread_id=update.message.message_thread_id,
                      parse_mode="HTML",
                      text=message)
    else:
        keyboard = []
        tags = "%".join(arg)
        tg = list(tag_groups.keys())
        for i in range(0, len(tg)-1, 2):
            keyboard.append(
                [
                    InlineKeyboardButton(
                        tg[i], callback_data="grm:"+tg[i]+"%"+tags),
                    InlineKeyboardButton(
                        tg[i+1], callback_data="grm:"+tg[i+1]+"%"+tags),
                ]
            )
        if len(tg) % 2:
            keyboard.append([InlineKeyboardButton(
                tg[-1], callback_data="grm:"+tg[-1]+"%"+tags)])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "Seleccione el grupo del cual quitar a \n"+"\n".join(arg), reply_markup=reply_markup)


async def grm(update: Update, context: CallbackContext) -> None:
    tag_groups = context.chat_data.get("tag_groups", dict())

    query = update.callback_query
    await query.answer()
    answer = query.data.split(":")[1]
    answer = answer.split("%")
    group = answer[0]
    nametags = answer[1:]
    removed = []
    ignored = []
    for nametag in nametags:
        if nametag in tag_groups[group]:
            tag_groups[group].discard(nametag)
            removed.append(nametag)
        else:
            ignored.append(nametag)
    if removed:
        await save_chat_data(update, context)
    response = "En el grupo " + group + "...\n"
    if removed:
        response += "\n\U0001F44B Ya no taggeare a \n- "+"\n- ".join(removed)
    if ignored:
        response += "\n\U0001F937 No se encontraban en el grupo: \n- " + \
            "\n- ".join(ignored)
    await query.edit_message_text(text=response, parse_mode="HTML")


async def stag(update: Update, context: CallbackContext) -> None:
    tag_groups = context.chat_data.get("tag_groups", dict())

    query = update.callback_query
    await query.answer()
    arg = query.data.split(":")[1]

    response = tag_title + arg + "!!!\n" + " ".join(list(tag_groups[arg]))
    original_message = query.message.reply_to_message
    await try_delete(context.bot, chat_id=query.message.chat_id, message_id=query.message.message_id)
    await try_msg(context.bot,
                  chat_id=query.message.chat_id,
                  message_thread_id=query.message.message_thread_id,
                  parse_mode="HTML",
                  text=response,
                  reply_to_message_id=original_message.message_id if original_message else None)
    return


RENAME_PROMPT = "✏️ Nuevo nombre para el grupo "
RENAME_PROMPT_REGEX = re.compile(
    "^" + re.escape(RENAME_PROMPT) + r"«(?P<group>.+)»", re.DOTALL)


async def _rename(update: Update, context: CallbackContext, old: str, new: str) -> str:
    """
    Renames group `old` to `new` in this chat, keeping its members, and
    returns the message to show.
    """
    tag_groups = context.chat_data.get("tag_groups", dict())
    new = new.strip()
    if old not in tag_groups:
        return f"\U0001F44E No existe el grupo {old}"
    if not new:
        return "\U0001F44E Debes poner el nuevo nombre del grupo"
    if " " in new or "%" in new or ":" in new:
        return "\U0001F44E El nuevo nombre no puede llevar espacios, '%' ni ':'"
    if new == old:
        return f"El grupo ya se llama {old}"
    if new in tag_groups:
        return f"\U0001F44E Ya existe un grupo llamado {new}"

    tag_groups[new] = tag_groups.pop(old)
    await save_chat_data(update, context)
    return f"Grupo {old} renombrado a {new}"


async def rg(update: Update, context: CallbackContext) -> None:
    """
    Button of /rename_group: asks for the group's new name, as a forced reply
    that rename_group_reply handles.
    """
    tag_groups = context.chat_data.get("tag_groups", dict())

    query = update.callback_query
    await query.answer()
    group = query.data.split(":", 1)[1]

    if group not in tag_groups:
        await query.edit_message_text(text=f"\U0001F44E No existe el grupo {group}")
        return

    original_message = query.message.reply_to_message
    await try_delete(context.bot, chat_id=query.message.chat_id,
                     message_id=query.message.message_id)
    await try_msg(context.bot,
                  chat_id=query.message.chat_id,
                  message_thread_id=query.message.message_thread_id,
                  text=f"{RENAME_PROMPT}«{group}» (responde a este mensaje):",
                  reply_markup=ForceReply(selective=True,
                                          input_field_placeholder="Nuevo nombre"),
                  reply_to_message_id=original_message.message_id if original_message else None,
                  allow_sending_without_reply=True)


class _RenamePromptReply(filters.MessageFilter):
    """Text messages replying to a rename prompt sent by a bot."""

    def filter(self, message: Message) -> bool:
        reply = message.reply_to_message
        return bool(
            message.text
            and reply
            and reply.from_user
            and reply.from_user.is_bot
            and reply.text
            and reply.text.startswith(RENAME_PROMPT)
        )


rename_prompt_reply = _RenamePromptReply()


@member_exclusive
async def rename_group_reply(update: Update, context: CallbackContext) -> None:
    """
    Renames a group to the text of a reply to the prompt sent by rg
    """
    log_command(update)

    if guard_reply_to_bot_message(update, context):
        return
    match = RENAME_PROMPT_REGEX.match(update.message.reply_to_message.text)
    if not match:
        return

    response = await _rename(update, context, match.group("group"), update.message.text)
    await try_msg(context.bot,
                  chat_id=update.message.chat_id,
                  message_thread_id=update.message.message_thread_id,
                  text=response,
                  reply_to_message_id=update.message.message_id)


@command(member_exclusive=True)
async def rename_group(update: Update, context: CallbackContext, cmd: Command) -> None:
    """
    Renames a group. Without arguments, shows a button per group (handled by
    rg) and asks for the new name.
    """
    arg = cmd.get_arg_or_reply()
    tag_groups = context.chat_data.get("tag_groups", dict())

    if not arg:
        keyboard = []
        tg = list(tag_groups.keys())
        if not tg:
            await update.message.reply_text("No hay grupos creados")
            return
        for i in range(0, len(tg)-1, 2):
            keyboard.append(
                [
                    InlineKeyboardButton(tg[i], callback_data="rg:"+tg[i]),
                    InlineKeyboardButton(tg[i+1], callback_data="rg:"+tg[i+1]),
                ]
            )
        if len(tg) % 2:
            keyboard.append([InlineKeyboardButton(
                tg[-1], callback_data="rg:"+tg[-1])])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "Seleccione el grupo al cual renombrar:", reply_markup=reply_markup)
        return

    arg = arg.split()
    if len(arg) != 2:
        response = "\U0001F44E Uso: /rename_group nombre_actual nombre_nuevo"
    else:
        response = await _rename(update, context, arg[0], arg[1])
    await try_msg(context.bot,
                  chat_id=update.message.chat_id,
                  message_thread_id=update.message.message_thread_id,
                  text=response)


@command(member_exclusive=True)
async def tag(update: Update, context: CallbackContext, cmd: Command) -> None:
    """
    Tags a group
    """
    arg = cmd.get_arg_or_reply()
    tag_groups = context.chat_data.get("tag_groups", dict())

    if not arg:
        keyboard = []
        tg = list(tag_groups.keys())
        if not tg:
            await update.message.reply_text("No hay grupos creados")
            return
        for i in range(0, len(tg)-1, 2):
            keyboard.append(
                [
                    InlineKeyboardButton(tg[i], callback_data="stag:"+tg[i]),
                    InlineKeyboardButton(
                        tg[i+1], callback_data="stag:"+tg[i+1]),
                ]
            )
        if len(tg) % 2:
            keyboard.append([InlineKeyboardButton(
                tg[-1], callback_data="stag:"+tg[-1])])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "Seleccione el grupo al cual taggear:", reply_markup=reply_markup)
        return

    if arg not in tag_groups:
        response = "\U0001F44D No existe el grupo" + arg + "!!1!"
    else:
        response = tag_title + arg + "!!!\n" + " ".join(list(tag_groups[arg]))
    await try_msg(context.bot,
                  chat_id=update.message.chat_id,
                  parse_mode="HTML",
                  text=response,
                  reply_to_message_id=update.message.message_id)


@command(member_exclusive=True)
async def list_groups(update: Update, context: CallbackContext, cmd: Command) -> None:
    """
    Lists tag groups
    """
    if "tag_groups" not in context.chat_data:
        context.chat_data["tag_groups"] = {}
    tag_groups = context.chat_data.get("tag_groups", {})
    if len(tag_groups) == 0:
        message = "No hay grupos creados"
    else:
        message = "Grupos creados:"
        for g in tag_groups:
            message += "\n"+str(g)

    await try_msg(context.bot,
                  chat_id=update.message.chat_id,
                  message_thread_id=update.message.message_thread_id,
                  parse_mode="HTML",
                  text=message)


@command(member_exclusive=True)
async def untag(update: Update, context: CallbackContext) -> None:
    """
    Deletes the message being replied to if it was a bot tag
    """

    if guard_reply_to_message(update):
        return

    if guard_reply_to_bot_message(update, context):
        return

    if tag_title not in update.message.reply_to_message.text:
        return

    await try_delete(context.bot, chat_id=update.message.chat_id,
                     message_id=update.message.reply_to_message.message_id)

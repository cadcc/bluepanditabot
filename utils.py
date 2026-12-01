import random
import re
from string import ascii_lowercase, ascii_uppercase
from typing import Optional

from telegram import Message, Update, Bot, constants as tg_constants
from telegram.error import TelegramError
from telegram.ext import CallbackContext

import data
from config.logger import logger


async def _try_send(bot: Bot, attempts: int, function, error_message: str, **params):
    """
    Make multiple attempts to send a message.
    """
    chat_id = params["chat_id"]
    ret = None
    attempt = 1
    while attempt <= attempts:
        try:
            ret = await function(**params)
        except TelegramError as e:
            logger.error(
                (
                    f"[Attempt {attempt}/{attempts}] {error_message} {chat_id} "
                    f"raised following error: {type(e).__name__}: {e}"
                )
            )
        else:
            break
        attempt += 1

    if attempt > attempts:
        logger.error(
            (
                f"Max attempts reached for chat {str(chat_id)}."
                "Aborting message and raising exception."
            )
        )

    return ret


async def try_msg(bot: Bot, attempts: int = 2, **params) -> Optional[Message]:
    """
    Make multiple attempts to send a text message.
    Returns the sent message, or None if every attempt failed.
    """
    error_message = "Messaging chat"
    return await _try_send(bot, attempts, bot.send_message, error_message, **params)


async def try_edit(bot: Bot, attempts: int = 2, **params) -> None:
    """
    Make multiple attempts to edit a message.
    """
    error_message = f"Editing message {params['message_id']} in chat"
    await _try_send(bot, attempts, bot.edit_message_text, error_message, **params)


async def try_sticker(bot: Bot, attempts: int = 2, **params) -> None:
    """
    Make multiple attempts to send a sticker.
    """
    error_message = "Stickering chat"
    await _try_send(bot, attempts, bot.send_sticker, error_message, **params)


async def try_poll(bot: Bot, attempts: int = 2, **params) -> None:
    """
    Make multiple attempts to send a poll.
    """
    error_message = "Sending poll to chat"
    await _try_send(bot, attempts, bot.send_poll, error_message, **params)


async def save_chat_data(update: Update, context: CallbackContext) -> None:
    """
    Writes this chat's chat_data to the persistence file now.

    The application only saves chat_data every `update_interval` seconds, and
    only marks the current chat for saving after its handler returns, so mark
    it first. PicklePersistence.flush() alone would write the stale copy the
    persistence already holds.
    """
    context.application.mark_data_for_update_persistence(
        chat_ids=update.effective_chat.id)
    await context.application.update_persistence()


async def try_delete(bot: Bot, attempts: int = 2, **params) -> None:
    """
    Make multiple attempts to delete a message.
    """
    error_message = f"Deleting message {params['message_id']} in chat"
    await _try_send(bot, attempts, bot.delete_message, error_message, **params)


async def send_long_message(bot: Bot, **params) -> None:
    """
    Recursively breaks long texts into multiple messages,
    prioritizing newlines for slicing.
    """
    text = params.pop("text", "")

    params_copy = params.copy()
    maxl = params.pop("max_length", tg_constants.MessageLimit.MAX_TEXT_LENGTH)
    slice_str = params.pop("slice_str", "\n")
    if len(text) > maxl:
        slice_index = text.rfind(slice_str, 0, maxl)
        if slice_index <= 0:
            slice_index = maxl
        sliced_text = text[:slice_index]
        rest_text = text[slice_index + 1:]
        await try_msg(bot, text=sliced_text, **params)
        await send_long_message(bot, text=rest_text, **params_copy)
    else:
        await try_msg(bot, text=text, **params)


def get_arg(update: Update) -> str:
    """
    Returns the argument of a command.

    DEPRECATED: Use Command.arg instead.
    """
    try:
        arg = update.message.text[(update.message.text.index(" ") + 1):]
    except ValueError:
        arg = ""
    return arg


def get_arg_reply(update: Update) -> str:
    """
    Returns the argument of a command or the text of a reply.
    (Preference towards replies)

    DEPRECATED: Use Command.get_reply_or_arg() instead.
    """
    if update.message.reply_to_message is None:
        return get_arg(update)
    try:
        arg = update.message.reply_to_message.text
    except AttributeError:
        arg = ""
    return arg


def get_text_or_caption(msg: Message) -> str:
    """
    Returns the text of the message argument, or the caption if no text is available.
    This handles messages that have media and captions,
    which apparently don't have a valid text field.
    """
    if msg:
        return msg.text if msg.text else msg.caption
    else:
        return ""


def generate_acronym(string: str) -> str:
    """
    Generates a lowercase acronym of the input string.

    Examples:
        >>>generate_acronym("qué querís que te diga")
        qqqtd
        >>>generate_acronym("*se resbala y se cambia a movistar*")
        *sryscam*
        >>>generate_acronym(":j_____:")
        :j:
        >>>generate_acronym("(broma pero si quieres no es broma)")
        (bpsqneb)
    """

    parentheses = (["(", "[", "{"], [")", "]", "}"])
    bra, ket = "", ""

    if string[0] in parentheses[0]:
        bra = string[0]
        bra_index = parentheses[0].index(bra)
        ket = parentheses[1][bra_index]

    delimiters = list(filter(None, ["*", ":", bra, ket]))
    regex_pattern = rf"\s+|({'|'.join(map(re.escape, delimiters))})"

    string_list = list(filter(None, re.split(regex_pattern, string)))

    out = ""

    for word in string_list:
        out += word[0]
        if word.find("?") > 0:
            out += "?"

    return out.lower()


def reverse_acronym(string: str) -> str:
    """
    Makes a random phrase from an acronym
    """
    string_list = list(string)
    out = ""
    for initial in string_list:
        if initial in LETTER_DICTIONARY:
            out += random.choice(LETTER_DICTIONARY[initial])
        else:
            out += initial
        out += " "
    return out.lower().title()


def guard_reply_to_message(update: Update) -> bool:
    """
    Guard statement:
    Verifies if a message is a reply.
    To be used in conjunction with a return.
    False if the code should keep running.
    True if the code should stop running.
    """
    return not update.message.reply_to_message


def guard_reply_to_bot_message(update: Update, context: CallbackContext) -> bool:
    """
    Guard statement:
    Verifies if a reply is replying to a message from the actual bot.
    To be used in conjunction with a return.
    False if the code should keep running.
    True if the code should stop running.
    """
    return context.bot.id != update.message.reply_to_message.from_user.id


def guard_hashtag(content: str, match: str) -> bool:
    """
    Guard statement:
    Verifies if a reply is replying to a message from the actual bot.
    To be used in conjunction with a return.
    False if the code should keep running.
    True if the code should stop running.
    """
    return not content.startswith(match)


def guard_editable_bot_message(
    update: Update, context: CallbackContext, match: str
) -> bool:
    """
    Guard statement:
    Verifies if a reply is replying to a message from the actual bot that
    begins with a specific hashtag.
    To be used in conjunction with a return.
    False if the code should keep running.
    True if the code should stop running.
    """
    if guard_reply_to_message(update):
        return True

    if guard_reply_to_bot_message(update, context):
        return True

    if guard_hashtag(update.message.reply_to_message.text, match):
        return True

    return False


def get_names_in_message(message: str) -> list[str]:
    """
    Returns a list of usernames in a message.
    """
    return re.findall(r"(?:\B|\/\w+)@(\w{5,32}\b)", message)


def generate_aliases(names: list[str]) -> dict[str, str]:
    """
    Generates a dictionary associating usernames with aliases.
    """
    alias_dict = {}
    for name in names:
        if name not in alias_dict:
            alias_type = "Persona" if not name.lower().endswith("bot") else "Bot"
            alias = None
            while alias is None or alias in alias_dict.values():
                alias = f"{alias_type}{''.join([random.choice(ascii_uppercase) for _ in range(5)])}"
            alias_dict[name] = alias
    return alias_dict


def get_alias_dict_from_string(text: str) -> dict[str, str]:
    """
    Returns a dictionary associating usernames mentioned in a string with aliases.
    """
    return generate_aliases(get_names_in_message(text))


def get_alias_dict_from_messages_list(messages):
    """
    Returns a dictionary associating usernames from a list of messages with aliases.
    Considers message authors and mentions.
    """
    names = []
    for message in messages:
        names.append(message["username"])
        names += get_names_in_message(message["message"])
    return generate_aliases(names)


def anonymize(messages, alias_dict):
    """
    Anonymizes the usernames in a list of messages.
    """
    for message in messages:
        if isinstance(message, str):
            for username, alias in alias_dict.items():
                message = message.replace(username, alias)
        else:
            for username, alias in alias_dict.items():
                message["message"] = message["message"].replace(
                    username, alias)
            message["username"] = alias_dict[message["username"]]
    return messages


def deanonymize(generated_message, alias_dict):
    """
    Deanonymizes the usernames in a generated message
    """
    for username, alias in alias_dict.items():
        generated_message = generated_message.replace(alias, username)
    return generated_message


def strip_quotes(string: str) -> str:
    """
    Removes a single pair of matching quotation marks from the beginning and
    end of the string if they exist.

    Examples:
        "Hello" -> Hello    # Removed

        'This is a "test"' -> This is a "test"  # Removed

        Baloian said "Hello" -> Baloian said "Hello"    # Not removed
    """
    if (
        string.startswith('"')
        and string.endswith('"')
        or string.startswith("'")
        and string.endswith("'")
    ):
        return string[1:-1]
    return string


def parse_str(string: str):  # -> bool | int | float | str:
    """
    Parses a string into a boolean, integer, float or string.
    """
    if string.lower() == "true":
        return True
    if string.lower() == "false":
        return False
    try:
        return int(string)
    except ValueError:
        pass
    try:
        return float(string)
    except ValueError:
        pass
    return string

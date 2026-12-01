# Development

## How a command is wired

1. Write an `async` handler in a module under `commands/`.
2. Wrap it with `@command(...)` from `commands/decorators.py`.
3. Register it in `bot.py` with `application.add_handler(CommandHandler(...))`.
   A list of names registers aliases: `CommandHandler(["sumar", "incrementar"], sumar)`.
4. Add a line to `commands.txt` and paste the file into BotFather's
   `/setcommands`.
5. Document it in `docs/`.

```python
from telegram import Update
from telegram.ext import CallbackContext

from commands.base import Command
from commands.decorators import command
from utils import try_msg


@command(member_exclusive=True)
async def eco(update: Update, context: CallbackContext, cmd: Command) -> None:
    """Replies with its argument, or with the replied message's text."""
    text = cmd.get_arg_or_reply()
    if not text:
        return
    await try_msg(
        context.bot,
        chat_id=update.message.chat_id,
        message_thread_id=update.message.message_thread_id,  # stay in the topic
        text=text,
    )
```

## `@command`

`@command(member_exclusive=False, group_exclusive=False)`:

- logs the command to `bot.log`;
- parses the message into a `Command` and passes it as the third argument, but
  only if the handler declares a parameter annotated `Command`;
- on any exception, replies `Ocurrió un error uwu: …` and re-raises, so the
  traceback is logged;
- `member_exclusive=True`: the sender must belong to `group_id`;
- `group_exclusive=True`: the command must be sent *in* `group_id`.

Both checks are skipped when `debug = True`. The standalone
`@member_exclusive` and `@group_exclusive` decorators are deprecated. Older
handlers in `admin.py` and `response.py` still use them and call
`log_command` themselves.

Admin-only commands are restricted at registration, not in the decorator:

```python
CommandHandler("get_log", get_log, filters=filters.User(user_id=admin_ids))
```

## `Command` (`commands/base.py`)

Parses `/<command>[@bot][(<opts>)] [<arg>]`:

| Attribute / method | Value |
| --- | --- |
| `cmd.command` | `/name` |
| `cmd.target` | Bot username after `@`, if any |
| `cmd.arg` | Everything after the first space, newlines included |
| `cmd.opts` | Dict parsed from `(key=value, flag, ...)`. Values go through `parse_str` (bool/int/float/str). A bare key becomes `True`. Quotes protect `,` and `=`. |
| `get_arg_or_reply()` | Argument, else the replied message's text or caption |
| `get_reply_or_arg()` | Replied text, else the argument |
| `get_arg_and_reply()` | `(arg, replied_text)` |
| `use_default_opt(key)` | Turns `/cmd(Hello)` into `opts = {key: "Hello"}` |

No current command uses `opts`. The syntax is there for new ones.

## Helpers (`utils.py`)

- `try_msg`, `try_edit`, `try_sticker`, `try_poll`, `try_delete`: call the
  Bot API, retry once on `TelegramError`, and log failures instead of raising.
- Guards return `True` when the handler should stop:
  `guard_reply_to_message`, `guard_reply_to_bot_message`, and
  `guard_editable_bot_message(update, context, "#HASHTAG")`. The last one is
  what counters and lists use to accept only replies to their own messages.

## State

- **In the message.** Counters and lists keep their state in the text of the
  bot message they edit. They need no storage.
- **Persistent.** Use `context.chat_data`, `context.user_data` or
  `context.bot_data`. `PicklePersistence` stores them in `./db`. It is
  configured with `on_flush=False` and the default `update_interval`, so
  changes are saved every 60 seconds and on shutdown. To save a change to
  `chat_data` right away, so a crash cannot lose it, call
  `await save_chat_data(update, context)` from `utils.py`, as the tag
  commands do. Don't use `data.persistence.flush()`: it writes the
  persistence's own copy, which only picks up changes on the next periodic
  update.

## Configuration

- Telegram settings are in `config/auth.py` (template: `config/auth-sample.py`).
- Other secrets go in environment variables or `.env`; see
  `config/mufasa.py` for the loader.

# BluePanditaBot

A Telegram bot for a group chat. It provides editable counters and lists, tag
groups to mention many people at once, a weekly attendance poll, a few fun
replies, and `/codigo`, which looks up a student's carreras in MUFASA (the DCC
API) by RUT.

Built on [python-telegram-bot](https://python-telegram-bot.org/) v22 (async).
Bot-facing text is in Spanish.

## Commands at a glance

| Command | What it does | Docs |
| --- | --- | --- |
| `/contador`, `/sumar` (`/incrementar`), `/restar` (`/decrementar`) | Editable counter | [counter](docs/counter.md) |
| `/lista` (`/listar`), `/agregar`, `/quitar`, `/editar`, `/deslistar` (`/cerrar`) | Editable numbered list | [list](docs/list.md) |
| `/new_group`, `/group_add`, `/group_rm`, `/rename_group`, `/list_groups`, `/tag`, `/untag` | Tag groups (mention many people at once) | [tags](docs/tags.md) |
| `/codigo` | Look up a RUT's carreras in MUFASA | [codigo](docs/codigo.md) |
| `/start`, `/tup`, `/hello`, `/gracias` (`/garcias`), `/asistencia` | Fixed replies, sticker, attendance poll | [responses](docs/responses.md) |
| `/get_log`, `/prohibir` | Admin only: fetch the log, delete a bot message | [admin](docs/admin.md) |
| `/slashear`, `/uwuspeech`, `/repetir`, `/distancia` | Text toys (**not registered yet**) | [text](docs/text.md) |

Start with [docs/README.md](docs/README.md). It covers the conventions every
command shares: who may use them, replying vs. passing an argument, and error
messages.

## Setup

Requires Python 3.9+.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configuration

1. **Telegram settings.** Copy `config/auth-sample.py` to `config/auth.py` (it
   is git-ignored) and fill it in:

   | Field | Meaning |
   | --- | --- |
   | `token` | Bot token from [@BotFather](https://t.me/BotFather). |
   | `admin_ids` | Telegram user IDs allowed to run [admin commands](docs/admin.md). |
   | `group_id` | Chat ID of the group whose members may use the bot. |
   | `debug` | `True` skips the group membership check, so **anyone can use every command**. The sample sets it to `True`. Set it to `False` in production. |

2. **MUFASA (only for `/codigo`).** Copy `.env.example` to `.env` and set
   `MUFASA_BASE_URL` and `MUFASA_TOKEN`. Real environment variables take
   precedence over `.env`. Without them, every other command still works and
   `/codigo` replies that MUFASA is not configured.

3. **Command menu.** `commands.txt` is in the format BotFather expects for
   `/setcommands`. Paste it there to get autocomplete in Telegram.

### Run

Run from the repository root, since the log and database paths are relative
to the working directory:

```sh
python bot.py
```

The bot uses long polling and writes:

- `bot.log`: command log, rotated at 3 MB with 5 backups. Admins can fetch it
  with `/get_log`.
- `db`: pickle file holding tag groups and other per-chat data
  (`PicklePersistence`). Keep it between restarts. It is git-ignored.

## Project layout

```
bot.py              entry point: registers every handler
core.py             builds the Application (token + persistence)
commands/           one module per command family
  base.py           Command: parses "/cmd(opts) arg"
  decorators.py     @command: logging, error replies, access control
config/
  auth.py           token, admins, group, debug (not in git)
  mufasa.py         MUFASA settings from env / .env
  logger.py         logging setup
  persistence.py    pickle persistence in ./db
utils.py            send/edit/delete retry helpers and reply guards
commands.txt        command list for BotFather
```

To add a command, see [docs/development.md](docs/development.md).

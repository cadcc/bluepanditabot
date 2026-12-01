# Command documentation

- [Counter](counter.md): `/contador`, `/sumar`, `/restar`
- [List](list.md): `/lista`, `/agregar`, `/quitar`, `/editar`, `/deslistar`
- [Tags](tags.md): `/new_group`, `/group_add`, `/group_rm`, `/rename_group`, `/list_groups`, `/tag`, `/untag`
- [Códigos de carrera](codigo.md): `/codigo`
- [Responses](responses.md): `/start`, `/tup`, `/hello`, `/gracias`, `/asistencia`
- [Admin](admin.md): `/get_log`, `/prohibir`
- [Development](development.md): how commands are built and how to add one

## Conventions shared by every command

### Who can use the bot

- **Members only.** Every command checks that the sender is a member,
  administrator or creator of the group set as `group_id` in `config/auth.py`.
  The check works from any chat, including a DM with the bot, as long as the
  sender is in that group. Anyone else gets `403 FORBIDDEN`, and the attempt
  is logged.
- **Group only.** `/codigo` also has to be sent *in* that group. Anywhere
  else, including a DM, it replies `403 FORBIDDEN`.
- **Admins only.** `/get_log` and `/prohibir` also require the sender's user ID
  to be in `admin_ids`. Other users get no reply.
- **Debug mode.** With `debug = True` the membership and group checks are
  skipped. The admin ID filter still applies.

### Argument or reply

Many commands take their text either from the argument or from the message you
reply to:

```
/lista Compras          # argument
(reply to "Compras") /lista
```

When both are present, the argument wins. The docs for each command say which
form it accepts.

Commands that **edit** a bot message (counter and list) must be sent as a
reply to that message. If the replied message is not from the bot, or does not
start with the expected hashtag (`#CONTADOR`, `#LISTA`), the command does
nothing.

### Errors

If a command fails unexpectedly, the bot replies with:

```
Ocurrió un error uwu:
<ExceptionType>: <message>
```

The full traceback goes to the log. A typical cause is a non-numeric argument
to `/sumar` or `/quitar`.

### Topics

In forum groups, replies are posted in the same topic as the command.

### Limits from Telegram

- Bots can only delete messages less than 48 hours old, so `/prohibir` and
  `/untag` stop working on older messages.
- Inline button data is capped at 64 bytes. `/group_add` and `/group_rm` put
  the group name and every username in it, so adding many people in one call
  can fail. Split it into several calls.

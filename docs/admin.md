# Admin commands

Only users whose ID is in `admin_ids` (`config/auth.py`) can run these. For
everyone else the command is silently ignored. Admins must also pass the
usual group membership check. Source: `commands/admin.py`.

## `/get_log`

Sends the current `bot.log` to the admin **by private message**, as
`bluepanditabot_log_<date>.txt`. It works from any chat. The admin must have
started a private chat with the bot first, or Telegram refuses the message.

Only the active log file is sent, not the rotated backups (`bot.log.1` …
`bot.log.5`).

## `/prohibir`

**Reply to a bot message.** Deletes that message. Replies to other people's
messages are ignored. Telegram only lets bots delete messages less than
48 hours old.

Use it to remove a bot message that should not be there. To remove a tag
message, any member can use [`/untag`](tags.md#untag).

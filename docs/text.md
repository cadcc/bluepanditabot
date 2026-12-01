# Text commands

> **Not registered.** These handlers exist in `commands/text.py` and are
> imported in `bot.py`, but `main()` never calls `add_handler` for them, so
> the bot ignores them. They are still listed in `commands.txt`. To enable
> them, add to `bot.py`:
>
> ```python
> application.add_handler(CommandHandler("slashear", slashear))
> application.add_handler(CommandHandler("uwuspeech", uwuspeech))
> application.add_handler(CommandHandler("repetir", repetir))
> application.add_handler(CommandHandler("distancia", distancia))
> ```

This is how they behave once registered. Each takes its text from the
argument or, failing that, from the replied message.

## `/slashear <phrase>`

Turns a phrase into a camelCase "command":

```
/slashear me tinca el asado   →   /meTincaElAsado
```

## `/uwuspeech <phrase>`

Replaces `r`/`l` with `w`, `k` with `c` and `p` with `pw`, keeping case:

```
/uwuspeech hola perro   →   howa pwewwo
```

## `/repetir <text>`

Sends the text back as a bot message.

## `/distancia`

**Reply to a message.** Says how many messages separate it from yours, e.g.
`12 mensajes`. The count is the difference between message IDs, so it
includes messages from other topics in forum groups.

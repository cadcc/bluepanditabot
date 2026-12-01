# `/codigo`: códigos de carrera by RUT

Looks up a RUT in MUFASA, the DCC API, and replies with every carrera that
person is or was enrolled in, with its current state. Source:
`commands/codigo.py`.

## Usage

```
/codigo 12345678-5
/codigo 12.345.678-5
```

Reply:

```
Carreras de 12345678-5:
• Ingeniería Civil en Computación: Regular
• Plan Común: Egresado

Consultado por Ana Pérez
```

The last line names who ran the command: their Telegram name, or the group's
or channel's title when they post anonymously. It is plain text, not a
mention, so they are not notified. It is also on the "no se encontraron
carreras" answer, and stays on answers resent after a deletion, so you can
still tell who asked after the command itself is deleted.

## Input rules

- With or without thousands dots, with a hyphen before the check digit.
  `K` or `k` are both accepted.
- The check digit is validated (modulo 11) before any request is made. A wrong
  one gets `El dígito verificador de … no es válido.`
- Anything that is not RUT-shaped gets the usage message.

## How it works

1. `GET {MUFASA_BASE_URL}/carreras_alumnos?rut=<body>`: the RUT goes without
   its check digit. This returns the person's `id_carrera` and `estado_texto`
   entries.
2. If a carrera appears more than once, only its last entry is kept.
3. `GET {MUFASA_BASE_URL}/carreras?id_carrera[]=…` resolves each id to its
   `nombre`. Ids that MUFASA does not return show as
   `Carrera desconocida (id …)`.

Both requests send `Authorization: Bearer {MUFASA_TOKEN}` and time out after
30 s.

## Configuration

Set `MUFASA_BASE_URL` and `MUFASA_TOKEN` in the environment or in `.env` at
the repository root (see `.env.example`). Environment variables take
precedence.

## Deleted answers are resent

Telegram does not tell bots when a message is deleted, so for 24 hours after
each lookup the bot checks every 30 seconds whether its answer (the carreras
list, or "no se encontraron carreras") is still there. If it was deleted, the
bot sends it again as a reply to the original command, or as a plain message
if the command was deleted too. The resent answer is watched in the same way,
until the same 24 hours are up. When they are, the bot deletes the answer.

To check, the bot asks Telegram to remove the answer's reply markup, which it
does not have. Telegram answers "not modified" if the message exists and "not
found" if it was deleted, and nothing visible changes. `WATCH_INTERVAL` and
`WATCH_DURATION` in `commands/codigo.py` set the timing.

The watchers live in memory: answers sent before a restart are no longer
watched after it, and are not deleted after 24 hours either. Usage and error replies are not watched.

## Replies on failure

| Situation | Reply |
| --- | --- |
| No argument or a malformed RUT | Usage message |
| Wrong check digit | `El dígito verificador … no es válido.` |
| `MUFASA_BASE_URL` / `MUFASA_TOKEN` missing | `MUFASA no está configurado en el bot.` |
| MUFASA returns an HTTP error | `MUFASA respondió con error HTTP <code>.` |
| Network error or invalid JSON | `No se pudo consultar MUFASA.` |
| No carreras found | `No se encontraron carreras para …` |

Details of each failure go to the log, without the token.

## Privacy

The reply exposes a person's academic record, so `/codigo` only works inside
the configured group (`group_id`), and only for its members. Anywhere else,
including private chats with the bot, it replies `403 FORBIDDEN`. Both checks
only apply while `debug` is `False`. In debug mode anyone who finds the bot
can use it anywhere.

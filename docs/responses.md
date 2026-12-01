# Responses

Commands that reply with fixed content. Source: `commands/response.py`.

| Command | Reply |
| --- | --- |
| `/start` | `ola ceamos hamigos` |
| `/tup` | `tup` |
| `/hello` | `hello there`, as a reply to your message |
| `/gracias` (alias `/garcias`) | A "you're welcome" sticker |
| `/asistencia` | The weekly attendance poll (below) |

## `/asistencia`

Sends a non-anonymous, multiple-choice poll:

> **Esta semana voy a la U los días**
> Lunes · Martes · Miércoles · Jueves · Viernes · Sábado · Domingo · No voy / Ver respuestas

The last option lets people who are not going see the results, since Telegram
only shows a poll's results to people who have voted.

# Counter

An editable counter: the bot posts a message and updates it in place each time
someone adds to or subtracts from it. Source: `commands/counter.py`.

## `/contador [title]`

Posts a new counter starting at 0. The title comes from the argument or from
the replied message. Line breaks in the title become spaces.

```
/contador Cafés tomados
```

```
#CONTADOR Cafés tomados:
0
```

## `/sumar [n]` (alias `/incrementar`)

**Reply to a counter.** Adds `n` to it, or 1 if `n` is omitted. `n` must be an
integer and may be negative.

```
(reply to the counter) /sumar
(reply to the counter) /sumar 5
```

## `/restar [n]` (alias `/decrementar`)

**Reply to a counter.** Subtracts `n`, or 1 if omitted.

## Notes

- Counters are not stored anywhere: the number lives only in the message text.
  Editing the message is the only state, so a counter keeps working after a
  restart.
- A reply to anything other than a bot message starting with `#CONTADOR` is
  ignored.
- A non-integer `n` makes the bot reply with an error (`ValueError`).

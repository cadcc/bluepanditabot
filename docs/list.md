# List

An editable numbered list kept in a single bot message. Source:
`commands/list.py`.

## `/lista [title]` (alias `/listar`)

Posts a new, empty list. The title comes from the argument or from the replied
message.

```
/lista Asado sábado
```

```
#LISTA Asado sábado:
```

## `/agregar <item>`

**Reply to a list.** Appends an item with the next number. Line breaks in the
item become spaces. Without an argument it does nothing.

```
(reply to the list) /agregar Carbón
```

```
#LISTA Asado sábado:
1- Carbón
```

## `/quitar <n>`

**Reply to a list.** Removes item `n` and renumbers the items after it.

## `/editar <n> <text>`

**Reply to a list.** Replaces item `n` with `text`. `n = 0` changes the title.
A number outside the list does nothing.

```
(reply to the list) /editar 1 Carbón y leña
(reply to the list) /editar 0 Asado domingo
```

## `/deslistar` (alias `/cerrar`)

**Reply to a list.** Closes the list by removing the leading `#`, so it reads
`LISTA ...:`. A closed list no longer matches `#LISTA`, so `/agregar`,
`/quitar` and `/editar` ignore it. There is no command to reopen it.

## Notes

- Like counters, lists are stored only in the message text.
- A reply to anything other than a bot message starting with `#LISTA` is
  ignored.

# Tag groups

Named groups of people that the bot can mention all at once, like a
`@everyone` for a subset of the chat. Source: `commands/tag.py`.

Groups belong to the chat they were created in (`chat_data["tag_groups"]`)
and are saved in the `db` pickle file, so they survive restarts. Each group is
a set of strings. Usually those are `@usernames`, but the bot does not check
them: whatever you add is pasted into the tag message as is.

## `/new_group <name>`

Creates an empty group. The name may come from the replied message. Names
cannot contain `%` or `:`, because both separate fields in the inline button
data.

```
/new_group cocina
```

Prefer single-word names: `/tag` and `/rename_group` read the rest of the
message as the name, and renamed groups cannot contain spaces.

## `/group_add <people...>`

Adds people to a group. Pass them space-separated, or reply to a message that
lists them. The bot answers with a button per group; tap the target group.

```
/group_add @ana @beto @carla
```

The result lists who was added and who was already in the group.

## `/group_rm <people...>`

Removes people from a group, with the same flow as `/group_add`. The result
lists who was removed and who was not in the group.

## `/list_groups`

Lists the names of every group in this chat.

## `/tag [group]`

Mentions everyone in a group:

```
💡 ATENCIÓN cocina!!!
@ana @beto @carla
```

- With a group name, the bot posts the tag as a reply to your command.
- With no argument, the bot shows a button per group. Tapping one deletes the
  buttons and posts the tag.
- With no argument, as a reply to a message, the replied text is used as the
  group name.

## `/untag`

**Reply to a tag message.** Deletes it. Replies to anything other than a bot
message containing `💡 ATENCIÓN` are ignored. Subject to Telegram's 48-hour
deletion limit.

## `/rename_group [<old> <new>]`

Renames a group, keeping its members.

- **With two arguments**, renames `old` to `new` right away:

  ```
  /rename_group cocina patio
  ```

- **With no argument**, the bot shows a button per group. Tapping one replaces
  the buttons with a prompt, `✏️ Nuevo nombre para el grupo «cocina»`. Reply
  to the prompt with the new name. This is the only way to rename a group
  whose current name has spaces.

The new name cannot contain spaces, `%` or `:`, and cannot be the name of
another group. In those cases the bot explains why and changes nothing.
Only members can answer the prompt.

## Notes

- Inline button data is limited to 64 bytes. It holds the group name plus
  every person passed to `/group_add` or `/group_rm`. For long names or many
  people, split the call.
- No command deletes a group.

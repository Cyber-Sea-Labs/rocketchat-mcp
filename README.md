# rocketchat-mcp

MCP server for Rocket.Chat. Uses [rocketchat_API](https://github.com/jadolg/rocketchat_API) under the hood.

## Setup

```bash
pip install -e .
```

## Usage

Password auth:
```bash
rocketchat-mcp --server-url https://chat.example.com --username bot --password secret
```

Token auth:
```bash
rocketchat-mcp --server-url https://chat.example.com --user-id XXX --auth-token YYY
```

Self-signed certs: add `--no-ssl-verify`.

### Claude Code config

```json
{
  "mcpServers": {
    "rocketchat": {
      "command": "rocketchat-mcp",
      "args": [
        "--server-url", "https://chat.example.com",
        "--user-id", "XXX",
        "--auth-token", "YYY"
      ]
    }
  }
}
```

## Tools (58)

**Messages** — `send_message`, `send_message_to_room`, `get_room_messages`, `update_message`, `delete_message`, `react_to_message`, `get_message_reactions`, `pin_message`, `unpin_message`, `star_message`, `search_messages`, `get_pinned_messages`, `get_starred_messages`

**Threads** — `get_thread_messages`, `get_threads_list` (send_message, send_message_to_room, and send_dm accept `thread_id` for replies)

**Channels** — `list_channels`, `get_channel_info`, `get_channel_messages`, `create_channel`, `delete_channel`, `archive_channel`, `unarchive_channel`, `set_channel_topic`, `set_channel_description`, `set_channel_announcement`, `get_channel_members`, `invite_to_channel`, `kick_from_channel`, `rename_channel`, `set_channel_read_only`

**Groups** — `list_groups`, `create_group`, `delete_group`, `get_group_messages`, `get_group_members`, `invite_to_group`, `kick_from_group`

**DMs** — `list_dms`, `open_dm`, `send_dm`, `get_dm_messages`

**Users** — `list_users`, `get_user_info`, `get_my_info`, `set_user_status`

**Teams** — `list_teams`, `create_team`, `get_team_members`

**Rooms** — `list_rooms`, `get_room_info`, `mark_room_read`

**Mentions** — `get_mentions_in_room`, `get_unread_mentions`

**Polling** — `ask_in_channel`, `ask_user_dm`, `check_for_replies`

**Misc** — `search_spotlight`, `get_server_statistics`

`get_room_messages` and `check_for_replies` auto-detect room type (channel, group, or DM) and use the correct API endpoint. List tools accept a `count` parameter to limit results.

## Asking questions and waiting for replies

`ask_in_channel` and `ask_user_dm` post a message and return immediately with a `thread_id`. `check_for_replies` checks that thread for new text replies *and* emoji reactions — it also returns immediately, never blocks. `get_message_reactions` reads reactions on any message.

There is no push/callback mechanism (REST-only API, stdio transport). The caller must poll.

### Suggested prompt language

If you're building an agent that asks humans questions via Rocket.Chat, add something like this to your system prompt or CLAUDE.md. Replace the placeholders with your actual channel/user:

```
## Rocket.Chat

When you need human input, use the rocketchat MCP server.

- Ask questions in #your-channel using ask_in_channel, or DM a specific
  user with ask_user_dm. If you don't know which channel or user to
  contact, ask the operator before sending anything.
- These tools return immediately. Do NOT wait idle for a response.
  Continue working on any tasks that are not blocked by the answer.
- If the question involves choosing between approaches, explore each
  option independently while you wait. In a git repo, prototype on
  separate branches; otherwise, sketch alternatives in parallel however
  is appropriate. Re-evaluate when the answer arrives — you may already
  have a working solution.
- Check back with check_for_replies periodically between other tasks.
- When a reply arrives, incorporate it and discard any exploratory work
  that is no longer needed.
- When presenting a choice, offer emoji reactions as selectable options
  so the user can respond with a single click. For example:

    React to choose:
    :one: — Refactor the existing module
    :two: — Write a new implementation
    :three: — Skip this for now

  Then poll with check_for_replies, which returns both text replies and
  emoji reactions. If a user reacts with :two:, that is their answer.
  You may also invite the user to reply in the thread with additional
  context if they want to elaborate.
```

You **must** tell the agent where to send messages. Without a channel or username in the prompt, the agent has no way to know and should ask the operator rather than guess. Example:

```
Ask questions in #eng-team or DM @tyler when you need human input.
```

## Permissions

Claude Code controls which tools the agent can call using `mcp__<server>__<tool>` rules in `.claude/settings.json` (or `settings.local.json` for personal overrides). Deny rules take precedence over allow rules. Anything not matched prompts interactively.

Read-only bot:
```json
{
  "permissions": {
    "allow": [
      "mcp__rocketchat__list_*",
      "mcp__rocketchat__get_*",
      "mcp__rocketchat__search_*",
      "mcp__rocketchat__check_for_replies"
    ],
    "deny": [
      "mcp__rocketchat__delete_*",
      "mcp__rocketchat__kick_*",
      "mcp__rocketchat__archive_*"
    ]
  }
}
```

Allow everything:
```json
{
  "permissions": {
    "allow": ["mcp__rocketchat__*"]
  }
}
```

Chat-only (can read and send messages, nothing else auto-approved):
```json
{
  "permissions": {
    "allow": [
      "mcp__rocketchat__send_message",
      "mcp__rocketchat__send_dm",
      "mcp__rocketchat__ask_in_channel",
      "mcp__rocketchat__ask_user_dm",
      "mcp__rocketchat__check_for_replies",
      "mcp__rocketchat__get_*",
      "mcp__rocketchat__list_*"
    ],
    "deny": [
      "mcp__rocketchat__delete_*",
      "mcp__rocketchat__kick_*",
      "mcp__rocketchat__create_*",
      "mcp__rocketchat__set_*",
      "mcp__rocketchat__archive_*",
      "mcp__rocketchat__invite_*",
      "mcp__rocketchat__rename_*"
    ]
  }
}
```

These are Claude Code permissions — they control whether the agent is allowed to call the tool at all. The Rocket.Chat server enforces its own role-based permissions separately; if the bot account lacks a required RC role, the API returns an error regardless of what Claude Code allows.

## License

MIT License. See [LICENSE](LICENSE) for details.

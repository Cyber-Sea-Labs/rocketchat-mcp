"""MCP server exposing Rocket.Chat operations as tools."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP
from rocketchat_API.rocketchat import RocketChat

logger = logging.getLogger("rocketchat_mcp")

mcp = FastMCP("rocketchat")

_rc: RocketChat | None = None
_my_user_id: str | None = None


def rc() -> RocketChat:
    if _rc is None:
        raise RuntimeError("Rocket.Chat client not initialized")
    return _rc


def my_user_id() -> str:
    """Return the authenticated user's ID, cached at startup."""
    global _my_user_id
    if _my_user_id is None:
        _my_user_id = rc().me().get("_id", "")
    return _my_user_id


def _fmt(data: Any) -> str:
    """Format API response data (dict, list, generator, or str) as JSON for MCP output."""
    if isinstance(data, str):
        return data
    if hasattr(data, "__next__"):
        data = list(data)
    return json.dumps(data, indent=2, default=str)


def _error(message: str, detail: Any = None) -> str:
    """Return a structured error response."""
    resp: dict[str, Any] = {"error": message}
    if detail is not None:
        resp["detail"] = detail
    return _fmt(resp)


def _room_history(room_id: str, count: int = 20) -> list[dict[str, Any]]:
    """Fetch message history for any room type (channel, group, or DM)."""
    info = rc().rooms_info(room_id=room_id)
    room = info.get("room", {})
    room_type = room.get("t", "c")

    if room_type == "d":
        return list(rc().dm_history(room_id=room_id, count=count))
    elif room_type == "p":
        return list(rc().groups_history(room_id=room_id, count=count))
    else:
        return list(rc().channels_history(room_id=room_id, count=count))


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------


@mcp.tool()
def list_users(count: int = 50) -> str:
    """List users with username, email, name, and status. Default 50, max 200."""
    count = min(count, 200)
    users = []
    for i, u in enumerate(rc().users_list()):
        if i >= count:
            break
        emails = u.get("emails")
        email = ""
        if isinstance(emails, list) and emails:
            email = emails[0].get("address", "")
        users.append(
            {
                "username": u.get("username", ""),
                "name": u.get("name", ""),
                "email": email,
                "status": u.get("status", ""),
            }
        )
    return _fmt(users)


@mcp.tool()
def get_user_info(username: str) -> str:
    """Get detailed information about a user by username."""
    return _fmt(rc().users_info(username=username))


@mcp.tool()
def get_my_info() -> str:
    """Get information about the authenticated user."""
    return _fmt(rc().me())


@mcp.tool()
def set_user_status(message: str, status: str = "") -> str:
    """Set the user's status message and optional status (online/away/busy/offline)."""
    return _fmt(rc().users_set_status(message=message, status=status or None))


# ---------------------------------------------------------------------------
# Channels (public)
# ---------------------------------------------------------------------------


@mcp.tool()
def list_channels(count: int = 100) -> str:
    """List public channels. Default 100, max 500."""
    count = min(count, 500)
    channels = []
    for i, c in enumerate(rc().channels_list()):
        if i >= count:
            break
        channels.append({"_id": c["_id"], "name": c.get("name", ""), "topic": c.get("topic", "")})
    return _fmt(channels)


@mcp.tool()
def get_channel_info(channel: str) -> str:
    """Get info about a channel by name."""
    return _fmt(rc().channels_info(channel=channel))


@mcp.tool()
def get_channel_messages(room_id: str, count: int = 20) -> str:
    """Get recent messages from a channel. Max 100."""
    return _fmt(rc().channels_history(room_id=room_id, count=min(count, 100)))


@mcp.tool()
def create_channel(name: str, members: list[str] | None = None, read_only: bool = False) -> str:
    """Create a new public channel."""
    return _fmt(rc().channels_create(name, members=members or [], readOnly=read_only))


@mcp.tool()
def delete_channel(room_id: str) -> str:
    """Delete a channel by room ID."""
    return _fmt(rc().channels_delete(room_id=room_id))


@mcp.tool()
def archive_channel(room_id: str) -> str:
    """Archive a channel."""
    return _fmt(rc().channels_archive(room_id=room_id))


@mcp.tool()
def unarchive_channel(room_id: str) -> str:
    """Unarchive a channel."""
    return _fmt(rc().channels_unarchive(room_id=room_id))


@mcp.tool()
def set_channel_topic(room_id: str, topic: str) -> str:
    """Set the topic for a channel."""
    return _fmt(rc().channels_set_topic(room_id=room_id, topic=topic))


@mcp.tool()
def set_channel_description(room_id: str, description: str) -> str:
    """Set the description for a channel."""
    return _fmt(rc().channels_set_description(room_id=room_id, description=description))


@mcp.tool()
def set_channel_announcement(room_id: str, announcement: str) -> str:
    """Set the announcement for a channel."""
    return _fmt(rc().channels_set_announcement(room_id=room_id, announcement=announcement))


@mcp.tool()
def get_channel_members(room_id: str) -> str:
    """List members of a channel."""
    members = []
    for m in rc().channels_members(room_id=room_id):
        members.append(
            {
                "_id": m["_id"],
                "username": m.get("username", ""),
                "name": m.get("name", ""),
            }
        )
    return _fmt(members)


@mcp.tool()
def invite_to_channel(room_id: str, user_id: str) -> str:
    """Invite a user to a channel."""
    return _fmt(rc().channels_invite(room_id=room_id, user_id=user_id))


@mcp.tool()
def kick_from_channel(room_id: str, user_id: str) -> str:
    """Remove a user from a channel."""
    return _fmt(rc().channels_kick(room_id=room_id, user_id=user_id))


@mcp.tool()
def rename_channel(room_id: str, name: str) -> str:
    """Rename a channel."""
    return _fmt(rc().channels_rename(room_id=room_id, name=name))


@mcp.tool()
def set_channel_read_only(room_id: str, read_only: bool) -> str:
    """Set a channel to read-only or read-write."""
    return _fmt(rc().channels_set_read_only(room_id=room_id, read_only=read_only))


# ---------------------------------------------------------------------------
# Groups (private)
# ---------------------------------------------------------------------------


@mcp.tool()
def list_groups(count: int = 100) -> str:
    """List private groups the authenticated user belongs to. Default 100, max 500."""
    count = min(count, 500)
    groups = []
    for i, g in enumerate(rc().groups_list()):
        if i >= count:
            break
        groups.append({"_id": g["_id"], "name": g.get("name", ""), "topic": g.get("topic", "")})
    return _fmt(groups)


@mcp.tool()
def create_group(name: str, members: list[str] | None = None) -> str:
    """Create a new private group."""
    return _fmt(rc().groups_create(name, members=members or []))


@mcp.tool()
def delete_group(room_id: str) -> str:
    """Delete a private group."""
    return _fmt(rc().groups_delete(room_id=room_id))


@mcp.tool()
def get_group_messages(room_id: str, count: int = 20) -> str:
    """Get recent messages from a private group. Max 100."""
    return _fmt(rc().groups_history(room_id=room_id, count=min(count, 100)))


@mcp.tool()
def get_group_members(room_id: str) -> str:
    """List members of a private group."""
    members = []
    for m in rc().groups_members(room_id=room_id):
        members.append(
            {
                "_id": m["_id"],
                "username": m.get("username", ""),
                "name": m.get("name", ""),
            }
        )
    return _fmt(members)


@mcp.tool()
def invite_to_group(room_id: str, user_id: str) -> str:
    """Invite a user to a private group."""
    return _fmt(rc().groups_invite(room_id=room_id, user_id=user_id))


@mcp.tool()
def kick_from_group(room_id: str, user_id: str) -> str:
    """Remove a user from a private group."""
    return _fmt(rc().groups_kick(room_id=room_id, user_id=user_id))


# ---------------------------------------------------------------------------
# Chat / Messages
# ---------------------------------------------------------------------------


@mcp.tool()
def send_message(channel: str, text: str, alias: str = "", thread_id: str = "") -> str:
    """Send a message to a channel or group by name. Set thread_id to reply in a thread.

    When parsing a natural-language request like "message #general hello everyone",
    the #channel or channel name is the target — only the remainder is the text.
    Use send_dm instead if the target is a @user (person), not a #channel."""
    kwargs: dict[str, Any] = {}
    if alias:
        kwargs["alias"] = alias
    if thread_id:
        kwargs["tmid"] = thread_id
    return _fmt(rc().chat_post_message(text, channel=channel, **kwargs))


@mcp.tool()
def send_message_to_room(room_id: str, text: str, thread_id: str = "") -> str:
    """Send a message to any room by ID. Works for channels, groups, and DMs.
    Set thread_id to reply in a thread."""
    kwargs: dict[str, Any] = {}
    if thread_id:
        kwargs["tmid"] = thread_id
    return _fmt(rc().chat_post_message(text, room_id=room_id, **kwargs))


@mcp.tool()
def get_room_messages(room_id: str, count: int = 20) -> str:
    """Get recent messages from any room (channel, group, or DM) by ID. Max 100."""
    return _fmt(_room_history(room_id, count=min(count, 100)))


@mcp.tool()
def update_message(room_id: str, msg_id: str, text: str) -> str:
    """Edit an existing message."""
    return _fmt(rc().chat_update(room_id=room_id, msg_id=msg_id, text=text))


@mcp.tool()
def delete_message(room_id: str, msg_id: str) -> str:
    """Delete a message."""
    return _fmt(rc().chat_delete(room_id=room_id, msg_id=msg_id))


@mcp.tool()
def react_to_message(msg_id: str, emoji: str) -> str:
    """Add a reaction emoji to a message (e.g. ':thumbsup:')."""
    return _fmt(rc().chat_react(msg_id=msg_id, emoji=emoji))


@mcp.tool()
def pin_message(msg_id: str) -> str:
    """Pin a message."""
    return _fmt(rc().chat_pin_message(msg_id=msg_id))


@mcp.tool()
def unpin_message(msg_id: str) -> str:
    """Unpin a message."""
    return _fmt(rc().chat_unpin_message(msg_id=msg_id))


@mcp.tool()
def star_message(msg_id: str) -> str:
    """Star a message."""
    return _fmt(rc().chat_star_message(msg_id=msg_id))


@mcp.tool()
def search_messages(room_id: str, search_text: str, count: int = 20) -> str:
    """Search messages in a room."""
    return _fmt(rc().chat_search(room_id=room_id, search_text=search_text, count=min(count, 100)))


@mcp.tool()
def get_pinned_messages(room_id: str) -> str:
    """Get pinned messages in a room."""
    return _fmt(rc().chat_get_pinned_messages(room_id=room_id))


@mcp.tool()
def get_starred_messages(room_id: str) -> str:
    """Get starred messages in a room."""
    return _fmt(rc().chat_get_starred_messages(room_id=room_id))


@mcp.tool()
def get_message_reactions(msg_id: str) -> str:
    """Get reactions on a message. Returns each emoji and who reacted.

    Useful for reading emoji-based responses (e.g. :one:/:two: polls,
    :thumbsup:/:thumbsdown: approvals).
    """
    data = rc().chat_get_message(msg_id=msg_id)
    msg = data.get("message", data)
    reactions = msg.get("reactions", {})
    return _fmt({emoji: info.get("usernames", []) for emoji, info in reactions.items()})


@mcp.tool()
def get_thread_messages(thread_msg_id: str) -> str:
    """Get messages in a thread by the parent message ID."""
    return _fmt(rc().chat_get_thread_messages(thread_msg_id=thread_msg_id))


@mcp.tool()
def get_threads_list(room_id: str) -> str:
    """List all threads in a room."""
    return _fmt(rc().chat_get_threads_list(rid=room_id))


# ---------------------------------------------------------------------------
# Direct Messages
# ---------------------------------------------------------------------------


@mcp.tool()
def list_dms(count: int = 100) -> str:
    """List direct message conversations. Default 100, max 500."""
    count = min(count, 500)
    dms = []
    for i, d in enumerate(rc().dm_list()):
        if i >= count:
            break
        dms.append({"_id": d["_id"], "usernames": d.get("usernames", [])})
    return _fmt(dms)


@mcp.tool()
def open_dm(username: str) -> str:
    """Open or create a direct message conversation with a user."""
    return _fmt(rc().dm_create(username=username))


@mcp.tool()
def get_dm_messages(room_id: str, count: int = 20) -> str:
    """Get messages from a direct message conversation. Max 100."""
    return _fmt(rc().dm_history(room_id=room_id, count=min(count, 100)))


@mcp.tool()
def send_dm(username: str, text: str, thread_id: str = "") -> str:
    """Send a direct message to a user by username. Set thread_id to reply in a thread.

    When the operator says something like "message @tyler hello world", parse
    the @mention as the username and only the remainder as the text.  The
    username should never appear inside the message body unless the operator
    explicitly included it there."""
    data = rc().dm_create(username=username)
    room_id = data.get("room", {}).get("_id") or data.get("room", {}).get("rid")
    if not room_id:
        return _error("Could not open DM", detail=data)
    kwargs: dict[str, Any] = {}
    if thread_id:
        kwargs["tmid"] = thread_id
    return _fmt(rc().chat_post_message(text, room_id=room_id, **kwargs))


# ---------------------------------------------------------------------------
# Teams
# ---------------------------------------------------------------------------


@mcp.tool()
def list_teams() -> str:
    """List all teams."""
    return _fmt(rc().teams_list_all())


@mcp.tool()
def create_team(name: str, team_type: int = 0) -> str:
    """Create a new team (type 0=public, 1=private)."""
    return _fmt(rc().teams_create(name=name, type=team_type))


@mcp.tool()
def get_team_members(team_id: str) -> str:
    """List members of a team."""
    return _fmt(rc().teams_members(team_id=team_id))


# ---------------------------------------------------------------------------
# Rooms (generic)
# ---------------------------------------------------------------------------


@mcp.tool()
def list_rooms() -> str:
    """List all rooms (channels, groups, DMs) the user belongs to."""
    data = rc().rooms_get()
    updates = data.get("update", [])
    return _fmt(
        [
            {
                "_id": r["_id"],
                "name": r.get("name", r.get("fname", "")),
                "type": r.get("t", ""),
            }
            for r in updates
        ]
    )


@mcp.tool()
def get_room_info(room_id: str) -> str:
    """Get detailed info about a room by ID."""
    return _fmt(rc().rooms_info(room_id=room_id))


@mcp.tool()
def mark_room_read(room_id: str) -> str:
    """Mark all messages in a room as read."""
    return _fmt(rc().subscriptions_read(rid=room_id))


# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------


@mcp.tool()
def search_spotlight(query: str) -> str:
    """Search for users and rooms matching a query."""
    return _fmt(rc().spotlight(query=query))


@mcp.tool()
def get_server_statistics() -> str:
    """Get server statistics (admin only)."""
    return _fmt(rc().statistics())


@mcp.tool()
def get_unread_mentions(room_id: str) -> str:
    """Get unread mention count and message count for a room."""
    return _fmt(rc().subscriptions_get_one(room_id=room_id))


@mcp.tool()
def get_mentions_in_room(room_id: str) -> str:
    """Get messages that @mention the authenticated user in a room."""
    return _fmt(rc().chat_get_mentioned_messages(room_id=room_id))


# ---------------------------------------------------------------------------
# Polling — non-blocking "check for new messages" tools
# ---------------------------------------------------------------------------


@mcp.tool()
def ask_in_channel(channel: str, text: str, thread_id: str = "") -> str:
    """Post a question in a channel and return the message ID and timestamp.

    This does NOT wait for a reply. Use check_for_replies with the returned
    room_id and thread_id to poll for responses. Returns immediately.

    If you don't know which channel to use, ask the operator first.

    IMPORTANT — while waiting for a human reply:
    - Do NOT block or loop. Continue with independent work.
    - If the question is about choosing between approaches, explore each
      option independently while you wait. Re-evaluate when the answer arrives.
    - Check back with check_for_replies periodically between other tasks.
    """
    kwargs: dict[str, Any] = {}
    if thread_id:
        kwargs["tmid"] = thread_id
    result = rc().chat_post_message(text, channel=channel, **kwargs)
    msg = result.get("message", result)
    return _fmt(
        {
            "msg_id": msg.get("_id"),
            "room_id": msg.get("rid"),
            "thread_id": thread_id or msg.get("_id"),
            "ts": msg.get("ts"),
            "status": "sent",
            "hint": "Use check_for_replies with room_id and thread_id to poll for responses.",
        }
    )


@mcp.tool()
def ask_user_dm(username: str, text: str) -> str:
    """Send a DM question to a user and return IDs for polling.

    This does NOT wait for a reply. Use check_for_replies with the returned
    room_id and thread_id to poll for responses. Returns immediately.

    If you don't know which user to DM, ask the operator first.

    IMPORTANT — while waiting for a human reply:
    - Do NOT block or loop. Continue with independent work.
    - If the question is about choosing between approaches, explore each
      option independently while you wait. Re-evaluate when the answer arrives.
    - Check back with check_for_replies periodically between other tasks.
    """
    dm = rc().dm_create(username=username)
    room_id = dm.get("room", {}).get("_id") or dm.get("room", {}).get("rid")
    if not room_id:
        return _error("Could not open DM", detail=dm)
    result = rc().chat_post_message(text, room_id=room_id)
    msg = result.get("message", result)
    return _fmt(
        {
            "msg_id": msg.get("_id"),
            "room_id": room_id,
            "thread_id": msg.get("_id"),
            "ts": msg.get("ts"),
            "status": "sent",
            "hint": "Use check_for_replies with room_id and thread_id to poll for responses.",
        }
    )


@mcp.tool()
def check_for_replies(room_id: str, thread_id: str = "", since: str = "") -> str:
    """Check for new replies and reactions. Returns immediately — never blocks.

    If thread_id is provided, returns new thread messages AND emoji
    reactions on the parent message (useful for emoji-based polls).
    Otherwise returns recent messages in the room (works for channels,
    groups, and DMs), optionally filtered to those after the ISO
    timestamp in `since`.

    Returns messages, reactions, and a `has_response` boolean.
    Call this between other tasks — do not loop on it.
    """
    if thread_id:
        msgs = list(rc().chat_get_thread_messages(thread_msg_id=thread_id))
    else:
        msgs = _room_history(room_id, count=20)

    if since:
        msgs = [m for m in msgs if m.get("ts", "") > since]

    # Exclude messages from the authenticated user (we want replies from others)
    uid = my_user_id()
    replies = [m for m in msgs if m.get("u", {}).get("_id") != uid]

    # Check reactions on the parent message if polling a thread
    reactions: dict[str, list[str]] = {}
    if thread_id:
        parent = rc().chat_get_message(msg_id=thread_id)
        parent_msg = parent.get("message", parent)
        my_username = parent_msg.get("u", {}).get("username", "")
        for emoji, info in parent_msg.get("reactions", {}).items():
            others = [u for u in info.get("usernames", []) if u != my_username]
            if others:
                reactions[emoji] = others

    has_response = len(replies) > 0 or len(reactions) > 0

    return _fmt(
        {
            "has_response": has_response,
            "reply_count": len(replies),
            "replies": [
                {
                    "msg_id": m.get("_id"),
                    "from": m.get("u", {}).get("username"),
                    "text": m.get("msg"),
                    "ts": m.get("ts"),
                }
                for m in replies
            ],
            "reactions": reactions,
        }
    )


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Rocket.Chat MCP Server")
    parser.add_argument("--server-url", required=True, help="Rocket.Chat server URL")
    parser.add_argument("--username", default=None, help="Login username or email")
    parser.add_argument("--password", default=None, help="Login password")
    parser.add_argument("--user-id", default=None, help="User ID (token auth)")
    parser.add_argument("--auth-token", default=None, help="Auth token (token auth)")
    parser.add_argument("--no-ssl-verify", action="store_true", help="Disable SSL verification")
    parser.add_argument("--log-file", default=None, help="Log file path")
    args = parser.parse_args()

    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stderr)]
    if args.log_file:
        handlers.append(logging.FileHandler(args.log_file))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
        handlers=handlers,
    )

    ssl_verify = not args.no_ssl_verify
    global _rc, _my_user_id

    if args.auth_token and args.user_id:
        _rc = RocketChat(
            user_id=args.user_id,
            auth_token=args.auth_token,
            server_url=args.server_url,
            ssl_verify=ssl_verify,
        )
        _my_user_id = args.user_id
    elif args.username and args.password:
        _rc = RocketChat(
            args.username,
            args.password,
            server_url=args.server_url,
            ssl_verify=ssl_verify,
        )
    else:
        parser.error("Provide --username/--password or --user-id/--auth-token")

    logger.info("Connected to %s", args.server_url)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

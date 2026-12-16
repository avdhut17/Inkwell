"""Markdown export functionality."""
import html
from datetime import datetime, timezone
from itertools import groupby
from app.models import Message


def _local(dt: datetime) -> datetime:
    """Normalize a stored datetime (UTC, possibly naive) to local time."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone()


def format_date_group(dt: datetime) -> str:
    """Format datetime for day grouping display.

    Dates are stored as timezone-aware UTC. Compare in local time so the
    printed day matches the clock the user reads; a UTC comparison would
    label an entry "Yesterday" for most of the evening.
    """
    today = datetime.now().date()
    msg_date = dt.astimezone().date() if dt.tzinfo else dt.date()
    diff = (today - msg_date).days

    if diff == 0:
        return "Today"
    elif diff == 1:
        return "Yesterday"
    else:
        return msg_date.strftime("%B %d, %Y")


def export_to_markdown(messages: list[Message]) -> str:
    """
    Export messages to Markdown format.

    Groups by day, shows user entries with AI replies indented.
    HTML content is escaped to prevent XSS when viewed in HTML-capable viewers.
    """
    if not messages:
        return "# InkWell Journal\n\n_No entries yet._\n"

    # Convert everything to local time up front: grouping, headers and clock
    # times must all agree with the wall clock the user is reading, not UTC.
    entries = sorted(((_local(m.created_at), m) for m in messages), key=lambda e: e[0])

    replies_by_parent: dict[int, list[tuple[datetime, Message]]] = {}
    for local_dt, msg in entries:
        if msg.reply_to_id is not None:
            replies_by_parent.setdefault(msg.reply_to_id, []).append((local_dt, msg))

    lines = ["# InkWell Journal", ""]
    lines.append(f"_Exported {datetime.now().strftime('%B %d, %Y at %I:%M %p')}_")
    lines.append("")

    # Group by local date
    for date_key, group in groupby(entries, key=lambda e: e[0].date()):
        day_entries = list(group)
        lines.append(f"## {format_date_group(day_entries[0][0])}")
        lines.append("")

        for local_dt, msg in day_entries:
            time_str = local_dt.strftime("%I:%M %p").lstrip("0")
            # Escape HTML to prevent XSS in markdown viewers that render HTML
            safe_content = html.escape(msg.content)
            if msg.role == "user":
                lines.append(f"> **{time_str}** — {safe_content}")
                for reply_dt, reply in replies_by_parent.get(msg.id, []):
                    reply_time = reply_dt.strftime("%I:%M %p").lstrip("0")
                    safe_reply = html.escape(reply.content)
                    lines.append(f"> > *{reply_time}* — {safe_reply}")
                lines.append("")
            # Assistant messages without reply_to are handled above

    lines.append("---")
    lines.append("*Exported from InkWell — your private journaling companion*")

    return "\n".join(lines)

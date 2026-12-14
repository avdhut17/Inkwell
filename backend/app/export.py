"""Markdown export functionality."""
from datetime import datetime
from itertools import groupby
from app.models import Message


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
    """
    if not messages:
        return "# InkWell Journal\n\n_No entries yet._\n"

    # Sort by created_at ascending
    sorted_msgs = sorted(messages, key=lambda m: m.created_at)

    lines = ["# InkWell Journal", ""]
    lines.append(f"_Exported {datetime.now().strftime('%B %d, %Y at %I:%M %p')}_")
    lines.append("")

    # Group by date
    for date_key, group in groupby(sorted_msgs, key=lambda m: m.created_at.date()):
        day_messages = list(group)
        lines.append(f"## {format_date_group(day_messages[0].created_at)}")
        lines.append("")

        for msg in day_messages:
            time_str = msg.created_at.strftime("%I:%M %p").lstrip("0")
            if msg.role == "user":
                lines.append(f"> **{time_str}** — {msg.content}")
                # Check for replies
                replies = [m for m in sorted_msgs if m.reply_to_id == msg.id]
                for reply in replies:
                    reply_time = reply.created_at.strftime("%I:%M %p").lstrip("0")
                    lines.append(f"> > *{reply_time}* — {reply.content}")
                lines.append("")
            # Assistant messages without reply_to are handled above

    lines.append("---")
    lines.append("*Exported from InkWell — your private journaling companion*")

    return "\n".join(lines)

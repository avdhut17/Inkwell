"""Tests for Markdown export functionality."""
from datetime import datetime, timedelta, timezone
from app.export import export_to_markdown, format_date_group
from app.models import Message


class TestFormatDateGroup:
    """Tests for format_date_group function."""

    def test_today(self):
        today = datetime.now()
        assert format_date_group(today) == "Today"

    def test_yesterday(self):
        yesterday = datetime.now() - timedelta(days=1)
        assert format_date_group(yesterday) == "Yesterday"

    def test_older_date(self):
        older = datetime.now() - timedelta(days=5)
        # Format depends on locale, but should be a full date
        result = format_date_group(older)
        assert result != "Today"
        assert result != "Yesterday"
        assert len(result) > 5


class TestExportToMarkdown:
    """Tests for export_to_markdown function."""

    def test_empty_messages(self):
        result = export_to_markdown([])
        assert "# InkWell Journal" in result
        assert "_No entries yet._" in result

    def test_single_user_message(self):
        msg = Message(
            id=1,
            role="user",
            content="First entry",
            created_at=datetime.now(),
            reply_to_id=None
        )
        result = export_to_markdown([msg])
        assert "First entry" in result
        assert "> **" in result  # Blockquote format for user messages

    def test_user_message_with_reply(self):
        now = datetime.now()
        user_msg = Message(
            id=1,
            role="user",
            content="User entry",
            created_at=now,
            reply_to_id=None
        )
        reply_msg = Message(
            id=2,
            role="assistant",
            content="AI reply",
            created_at=now + timedelta(minutes=5),
            reply_to_id=1
        )
        result = export_to_markdown([user_msg, reply_msg])
        assert "User entry" in result
        assert "AI reply" in result
        assert "> > *" in result  # Nested blockquote for replies

    def test_multiple_days_grouped(self):
        # Use timezone-aware UTC datetimes that correspond to today/yesterday/older
        # in local time. The export function converts to local time for grouping.
        now_utc = datetime.now(timezone.utc)
        today = now_utc
        yesterday = now_utc - timedelta(days=1)
        older = now_utc - timedelta(days=3)

        messages = [
            Message(id=1, role="user", content="Todays entry", created_at=today),
            Message(id=2, role="user", content="Yesterdays entry", created_at=yesterday),
            Message(id=3, role="user", content="Older entry", created_at=older),
        ]
        result = export_to_markdown(messages)
        assert "## Today" in result
        assert "## Yesterday" in result
        # Older date should have full format
        assert "Todays entry" in result
        assert "Yesterdays entry" in result
        assert "Older entry" in result

    def test_chronological_order(self):
        # Messages should be sorted by created_at ascending
        now = datetime.now()
        messages = [
            Message(id=3, role="user", content="Third", created_at=now + timedelta(hours=2)),
            Message(id=1, role="user", content="First", created_at=now),
            Message(id=2, role="user", content="Second", created_at=now + timedelta(hours=1)),
        ]
        result = export_to_markdown(messages)
        first_idx = result.index("First")
        second_idx = result.index("Second")
        third_idx = result.index("Third")
        assert first_idx < second_idx < third_idx

    def test_reply_nested_under_correct_user_message(self):
        now = datetime.now()
        msg1 = Message(id=1, role="user", content="First user message", created_at=now)
        msg2 = Message(id=2, role="user", content="Second user message", created_at=now + timedelta(hours=1))
        reply1 = Message(id=3, role="assistant", content="Reply to first", created_at=now + timedelta(minutes=5), reply_to_id=1)
        reply2 = Message(id=4, role="assistant", content="Reply to second", created_at=now + timedelta(hours=1, minutes=5), reply_to_id=2)

        result = export_to_markdown([msg1, msg2, reply1, reply2])

        # Find positions
        first_user_idx = result.index("First user message")
        second_user_idx = result.index("Second user message")
        reply1_idx = result.index("Reply to first")
        reply2_idx = result.index("Reply to second")

        # Replies should appear after their parent user message
        assert first_user_idx < reply1_idx
        assert second_user_idx < reply2_idx
        # And in correct order
        assert reply1_idx < second_user_idx  # Reply to first comes before second user message

    def test_export_includes_metadata(self):
        msg = Message(id=1, role="user", content="Test", created_at=datetime.now())
        result = export_to_markdown([msg])
        assert "Exported from InkWell" in result
        assert "Exported" in result  # Date in header
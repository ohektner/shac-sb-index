"""The leans email: subject date in Arizona time, plain text, sent to itself, safe when unset."""

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "databricks" / "scripts" / "email_leans.py"
spec = importlib.util.spec_from_file_location("email_leans_script", SCRIPT)
email_leans = importlib.util.module_from_spec(spec)
spec.loader.exec_module(email_leans)


def test_subject_uses_arizona_date():
    # 03:00 UTC on Dec 31 is still Dec 30 in Arizona.
    late = datetime(2026, 12, 31, 3, 0, tzinfo=UTC)
    morning = datetime(2026, 12, 30, 14, 30, tzinfo=UTC)
    assert email_leans.subject(late) == "Shac leans 2026-12-30"
    assert email_leans.subject(morning) == "Shac leans 2026-12-30"


def test_message_is_plain_text_to_itself():
    msg = email_leans.build_message(
        "# Leans\n\nmade-up line\n", "me@example.com", datetime(2026, 12, 30, 14, 30, tzinfo=UTC)
    )
    assert msg["From"] == msg["To"] == "me@example.com"
    assert msg.get_content_type() == "text/plain"
    assert "made-up line" in msg.get_content()


def test_missing_secrets_skip_without_failing(monkeypatch, tmp_path, capsys):
    brief = tmp_path / "latest.md"
    brief.write_text("secret lines\n", encoding="utf-8")
    monkeypatch.delenv("MAIL_USER", raising=False)
    monkeypatch.delenv("MAIL_APP_PASSWORD", raising=False)
    monkeypatch.setattr("sys.argv", ["email_leans.py", str(brief)])
    assert email_leans.main() == 0
    out = capsys.readouterr().out
    assert "no email sent" in out
    assert "secret lines" not in out

"""Email the daily leans brief to Owen (docs/LEANS.md, "How it runs").

Run by the `leans-export` workflow right after it writes leans/latest.md into the PRIVATE
data repo. It sends that file as a plain-text email from Owen's Gmail to the same address,
so his Claude Duet routine can read it there and post the brief at noon. The address and an
app password come from repo secrets; neither is written here, because this repo is public.

    python databricks/scripts/email_leans.py <data repo>/leans/latest.md

If the secrets aren't set yet, it says so and exits without failing the workflow. It never
prints the brief: the lines in it are licensed for Owen's private use, and workflow logs in
a public repo are public. Standard library only.
"""

from __future__ import annotations

import os
import smtplib
import sys
from datetime import UTC, datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

ARIZONA = timezone(timedelta(hours=-7))  # no daylight saving time
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465  # SSL


def subject(now: datetime) -> str:
    """'Shac leans YYYY-MM-DD', with the Arizona date (the routine searches for this)."""
    return f"Shac leans {now.astimezone(ARIZONA):%Y-%m-%d}"


def build_message(body: str, address: str, now: datetime) -> EmailMessage:
    """A plain-text email from the address to itself."""
    msg = EmailMessage()
    msg["From"] = address
    msg["To"] = address
    msg["Subject"] = subject(now)
    msg.set_content(body)
    return msg


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: email_leans.py <path to latest.md>")
        return 2
    address = os.environ.get("MAIL_USER", "").strip()
    password = os.environ.get("MAIL_APP_PASSWORD", "").strip()
    if not address or not password:
        print("::notice::SHAC_MAIL_USER or SHAC_MAIL_APP_PASSWORD isn't set; no email sent.")
        return 0
    body = Path(sys.argv[1]).read_text(encoding="utf-8")
    msg = build_message(body, address, datetime.now(UTC))
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as smtp:
        smtp.login(address, password)
        smtp.send_message(msg)
    print(f"Sent '{msg['Subject']}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

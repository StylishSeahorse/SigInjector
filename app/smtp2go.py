"""
SMTP2GO Send Integration

Sends emails through SMTP2GO with automatic signature injection.
Uses the /email/send REST API (not raw SMTP) for reliability.

Setup:
  1. Get your API key from SMTP2GO dashboard → Sending → API Keys
  2. Set SMTP2GO_API_KEY environment variable
  3. Verify your sender domain in SMTP2GO dashboard
"""

import os
import json
import logging
from typing import Optional
from datetime import datetime

import aiosmtplib
import httpx
from sqlalchemy.orm import Session

from app.models import SendLog, SendStatus
from app.rule_engine import resolve_signature, get_user_data
from app.template_engine import render_signature

logger = logging.getLogger("sigforge.send")

# SMTP2GO API configuration
SMTP2GO_API_KEY = os.environ.get("SMTP2GO_API_KEY", "")
SMTP2GO_API_URL = os.environ.get(
    "SMTP2GO_API_URL",
    "https://api.smtp2go.com/v3/email/send"  # global endpoint; use region-specific in prod
)

# Default sender (override per-request or via env)
DEFAULT_FROM_EMAIL = os.environ.get("SIGFORGE_DEFAULT_FROM", "")


async def send_with_signature(
    db: Session,
    from_email: str,
    to_emails: list[str],
    subject: str,
    html_body: str,
    cc: Optional[list[str]] = None,
    bcc: Optional[list[str]] = None,
) -> dict:
    """
    Send an email through SMTP2GO with automatic signature injection.

    Steps:
      1. Resolve which signature template applies (via rule engine)
      2. Render the signature HTML with user data
      3. Append signature to the email body
      4. Send via SMTP2GO API
      5. Log the result

    Args:
        db: SQLAlchemy session
        from_email: Sender email address
        to_emails: List of recipient emails
        subject: Email subject line
        html_body: The email body HTML (signature will be appended)
        cc: CC recipients (optional)
        bcc: BCC recipients (optional)

    Returns:
        {"success": bool, "message_id": str, "error": str}
    """
    # --- Step 1: Resolve signature ---
    template, rule = resolve_signature(db, from_email)
    user_data = get_user_data(
        db.query(__import__("app.models", fromlist=["User"]).User)
          .filter(__import__("app.models", fromlist=["User"]).User.email == from_email.lower())
          .first(),
        from_email
    )

    # --- Step 2: Render signature ---
    if template:
        signature_html = render_signature(template.html_content, user_data)
        signed_body = f"{html_body}\n<br>\n{signature_html}"
        logger.info(f"Signature applied: template={template.name} (id={template.id})")
    else:
        signed_body = html_body
        logger.warning(f"No signature rule matched for {from_email}")

    # --- Step 3: Build SMTP2GO payload ---
    payload = {
        "api_key": SMTP2GO_API_KEY,
        "sender": from_email or DEFAULT_FROM_EMAIL,
        "to": to_emails,
        "subject": subject,
        "html_body": signed_body,
    }
    if cc:
        payload["cc"] = cc
    if bcc:
        payload["bcc"] = bcc

    # --- Step 4: Send via SMTP2GO API ---
    log_entry = SendLog(
        from_email=from_email,
        to_emails=json.dumps(to_emails),
        subject=subject,
        template_id=template.id if template else None,
        rule_id=rule.id if rule else None,
        status=SendStatus.PENDING,
    )
    db.add(log_entry)
    db.commit()

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(SMTP2GO_API_URL, json=payload)
            response_data = response.json()

        if response.status_code == 200 and response_data.get("data", {}).get("message_id"):
            message_id = response_data["data"]["message_id"]
            log_entry.status = SendStatus.SENT
            log_entry.smtp2go_message_id = str(message_id)
            db.commit()

            logger.info(f"Email sent: message_id={message_id}")
            return {
                "success": True,
                "message_id": str(message_id),
                "signature_applied": template.name if template else None,
            }
        else:
            error_msg = response_data.get("data", [{}])[0].get("error_message", "Unknown API error")
            log_entry.status = SendStatus.FAILED
            log_entry.error_message = str(error_msg)
            db.commit()

            logger.error(f"SMTP2GO API error: {error_msg}")
            return {"success": False, "error": str(error_msg)}

    except Exception as e:
        log_entry.status = SendStatus.FAILED
        log_entry.error_message = str(e)
        db.commit()

        logger.exception("Send failed with exception")
        return {"success": False, "error": str(e)}


def send_via_smtp(
    from_email: str,
    to_emails: list[str],
    subject: str,
    html_body: str,
    cc: Optional[list[str]] = None,
    bcc: Optional[list[str]] = None,
):
    """
    Alternative: send via raw SMTP (mail.smtp2go.com:587).
    Use this if you prefer SMTP over the REST API.

    Requires: SMTP2GO_SMTP_USER, SMTP2GO_SMTP_PASS env vars.
    """
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    smtp_user = os.environ.get("SMTP2GO_SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP2GO_SMTP_PASS", "")

    msg = MIMEMultipart("alternative")
    msg["From"] = from_email
    msg["To"] = ", ".join(to_emails)
    msg["Subject"] = subject
    if cc:
        msg["Cc"] = ", ".join(cc)

    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP("mail.smtp2go.com", 587) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)

        all_recipients = to_emails + (cc or []) + (bcc or [])
        server.sendmail(from_email, all_recipients, msg.as_string())

    return {"success": True, "method": "smtp"}
"""
API Router: Send (trigger email sending with signature injection)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional
from app.database import get_db
from app.smtp2go import send_with_signature

router = APIRouter()


class SendRequest(BaseModel):
    from_email: str
    to_emails: list[str]
    subject: str
    html_body: str
    cc: Optional[list[str]] = None
    bcc: Optional[list[str]] = None


@router.post("/")
async def send_email(data: SendRequest, db: Session = Depends(get_db)):
    """
    Send an email through SMTP2GO with automatic signature injection.

    The signature is resolved automatically based on the from_email address
    using the rule engine (individual → department → domain → default).
    """
    if not data.to_emails:
        raise HTTPException(status_code=400, detail="At least one recipient required")

    result = await send_with_signature(
        db=db,
        from_email=data.from_email,
        to_emails=data.to_emails,
        subject=data.subject,
        html_body=data.html_body,
        cc=data.cc,
        bcc=data.bcc,
    )

    if not result["success"]:
        raise HTTPException(status_code=502, detail=result.get("error", "Send failed"))

    return result


@router.get("/logs")
def get_send_logs(limit: int = 50, db: Session = Depends(get_db)):
    """View recent send logs."""
    from app.models import SendLog

    logs = db.query(SendLog).order_by(SendLog.created_at.desc()).limit(limit).all()

    return [
        {
            "id": log.id,
            "from_email": log.from_email,
            "to_emails": log.to_emails,
            "subject": log.subject,
            "status": log.status.value if hasattr(log.status, 'value') else str(log.status),
            "template_id": log.template_id,
            "rule_id": log.rule_id,
            "smtp2go_message_id": log.smtp2go_message_id,
            "error_message": log.error_message,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
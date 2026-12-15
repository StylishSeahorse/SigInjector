"""
API Router: Rules (assign templates to users/domains/departments)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.models import Rule, User, SignatureTemplate, RuleType

router = APIRouter()


# --- Pydantic schemas ---

class RuleCreate(BaseModel):
    rule_type: str  # "domain", "department", "individual", "default"
    match_value: str = ""
    user_id: Optional[int] = None
    template_id: int
    priority: int = 100


class RuleUpdate(BaseModel):
    rule_type: Optional[str] = None
    match_value: Optional[str] = None
    user_id: Optional[int] = None
    template_id: Optional[int] = None
    priority: Optional[int] = None
    is_active: Optional[bool] = None


class RuleResponse(BaseModel):
    id: int
    rule_type: str
    match_value: str
    user_id: Optional[int]
    template_id: int
    priority: int
    is_active: bool

    model_config = {"from_attributes": True}


# --- Endpoints ---

@router.get("/", response_model=list[RuleResponse])
def list_rules(db: Session = Depends(get_db)):
    """List all rules, ordered by priority."""
    rules = db.query(Rule).order_by(Rule.priority.asc()).all()
    return [
        RuleResponse(
            id=r.id,
            rule_type=r.rule_type.value if hasattr(r.rule_type, 'value') else str(r.rule_type),
            match_value=r.match_value,
            user_id=r.user_id,
            template_id=r.template_id,
            priority=r.priority,
            is_active=r.is_active,
        )
        for r in rules
    ]


@router.post("/", response_model=RuleResponse)
def create_rule(data: RuleCreate, db: Session = Depends(get_db)):
    """Create a new assignment rule."""
    # Validate template exists
    tmpl = db.query(SignatureTemplate).filter(SignatureTemplate.id == data.template_id).first()
    if not tmpl:
        raise HTTPException(status_code=404, detail="Template not found")

    # Validate user exists if user_id provided
    if data.user_id:
        user = db.query(User).filter(User.id == data.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

    # Map string to enum
    try:
        rule_type_enum = RuleType(data.rule_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid rule_type: {data.rule_type}")

    rule = Rule(
        rule_type=rule_type_enum,
        match_value=data.match_value,
        user_id=data.user_id,
        template_id=data.template_id,
        priority=data.priority,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)

    return RuleResponse(
        id=rule.id,
        rule_type=rule.rule_type.value if hasattr(rule.rule_type, 'value') else str(rule.rule_type),
        match_value=rule.match_value,
        user_id=rule.user_id,
        template_id=rule.template_id,
        priority=rule.priority,
        is_active=rule.is_active,
    )


@router.put("/{rule_id}", response_model=RuleResponse)
def update_rule(rule_id: int, data: RuleUpdate, db: Session = Depends(get_db)):
    """Update an existing rule."""
    rule = db.query(Rule).filter(Rule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")

    if data.rule_type is not None:
        try:
            rule.rule_type = RuleType(data.rule_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid rule_type: {data.rule_type}")
    if data.match_value is not None:
        rule.match_value = data.match_value
    if data.user_id is not None:
        rule.user_id = data.user_id
    if data.template_id is not None:
        tmpl = db.query(SignatureTemplate).filter(SignatureTemplate.id == data.template_id).first()
        if not tmpl:
            raise HTTPException(status_code=404, detail="Template not found")
        rule.template_id = data.template_id
    if data.priority is not None:
        rule.priority = data.priority
    if data.is_active is not None:
        rule.is_active = data.is_active

    db.commit()
    db.refresh(rule)

    return RuleResponse(
        id=rule.id,
        rule_type=rule.rule_type.value if hasattr(rule.rule_type, 'value') else str(rule.rule_type),
        match_value=rule.match_value,
        user_id=rule.user_id,
        template_id=rule.template_id,
        priority=rule.priority,
        is_active=rule.is_active,
    )


@router.delete("/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    """Delete a rule."""
    rule = db.query(Rule).filter(Rule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")

    db.delete(rule)
    db.commit()
    return {"success": True, "message": "Rule deleted"}


@router.get("/test")
def test_rule(sender_email: str, db: Session = Depends(get_db)):
    """Test which signature would be applied to a given sender."""
    from app.rule_engine import resolve_signature, get_user_data
    from app.template_engine import render_signature

    template, rule = resolve_signature(db, sender_email)

    if not template:
        return {
            "sender": sender_email,
            "matched": False,
            "message": "No rule matched — email will be sent without signature",
        }

    # Get user data
    user = db.query(User).filter(User.email == sender_email.lower()).first()
    user_data = get_user_data(user, sender_email)

    rendered_html = render_signature(template.html_content, user_data)

    return {
        "sender": sender_email,
        "matched": True,
        "template_name": template.name,
        "template_id": template.id,
        "rule_id": rule.id if rule else None,
        "rule_type": rule.rule_type.value if rule and hasattr(rule.rule_type, 'value') else str(rule.rule_type) if rule else None,
        "rendered_html": rendered_html,
    }
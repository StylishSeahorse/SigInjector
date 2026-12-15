"""
API Router: Signatures (CRUD for templates)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.models import SignatureTemplate
from app.template_engine import validate_template, STANDARD_FIELDS

router = APIRouter()


# --- Pydantic schemas ---

class TemplateCreate(BaseModel):
    name: str
    html_content: str
    is_active: bool = True


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    html_content: Optional[str] = None
    is_active: Optional[bool] = None


class TemplateResponse(BaseModel):
    id: int
    name: str
    html_content: str
    is_active: bool
    version: int

    model_config = {"from_attributes": True}


# --- Endpoints ---

@router.get("/", response_model=list[TemplateResponse])
def list_templates(db: Session = Depends(get_db)):
    """List all signature templates."""
    return db.query(SignatureTemplate).order_by(SignatureTemplate.name).all()


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(template_id: int, db: Session = Depends(get_db)):
    """Get a single template by ID."""
    tmpl = db.query(SignatureTemplate).filter(SignatureTemplate.id == template_id).first()
    if not tmpl:
        raise HTTPException(status_code=404, detail="Template not found")
    return tmpl


@router.post("/", response_model=TemplateResponse)
def create_template(data: TemplateCreate, db: Session = Depends(get_db)):
    """Create a new signature template."""
    # Validate merge tags
    validation = validate_template(data.html_content, STANDARD_FIELDS)
    if not validation["valid"]:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown merge tags: {validation['unknown_tags']}"
        )

    tmpl = SignatureTemplate(
        name=data.name,
        html_content=data.html_content,
        is_active=data.is_active,
        version=1,
    )
    db.add(tmpl)
    db.commit()
    db.refresh(tmpl)
    return tmpl


@router.put("/{template_id}", response_model=TemplateResponse)
def update_template(template_id: int, data: TemplateUpdate, db: Session = Depends(get_db)):
    """Update an existing template (bumps version)."""
    tmpl = db.query(SignatureTemplate).filter(SignatureTemplate.id == template_id).first()
    if not tmpl:
        raise HTTPException(status_code=404, detail="Template not found")

    if data.name is not None:
        tmpl.name = data.name
    if data.html_content is not None:
        # Re-validate
        validation = validate_template(data.html_content, STANDARD_FIELDS)
        if not validation["valid"]:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown merge tags: {validation['unknown_tags']}"
            )
        tmpl.html_content = data.html_content
    if data.is_active is not None:
        tmpl.is_active = data.is_active

    tmpl.version += 1
    db.commit()
    db.refresh(tmpl)
    return tmpl


@router.delete("/{template_id}")
def delete_template(template_id: int, db: Session = Depends(get_db)):
    """Delete a template (only if no rules reference it)."""
    from app.models import Rule

    tmpl = db.query(SignatureTemplate).filter(SignatureTemplate.id == template_id).first()
    if not tmpl:
        raise HTTPException(status_code=404, detail="Template not found")

    # Check if any rules use this template
    rule_count = db.query(Rule).filter(Rule.template_id == template_id).count()
    if rule_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete: {rule_count} rule(s) still reference this template"
        )

    db.delete(tmpl)
    db.commit()
    return {"success": True, "message": "Template deleted"}


@router.post("/{template_id}/preview")
def preview_template(template_id: int, test_data: dict, db: Session = Depends(get_db)):
    """Preview a template with sample or custom data."""
    from app.template_engine import render_signature

    tmpl = db.query(SignatureTemplate).filter(SignatureTemplate.id == template_id).first()
    if not tmpl:
        raise HTTPException(status_code=404, detail="Template not found")

    # Merge test data with defaults
    default_data = {
        "full_name": "Jane Smith",
        "title": "Senior Product Manager",
        "company": "Acme Corp",
        "email": "jane@acmecorp.com",
        "phone": "+1 (555) 123-4567",
        "mobile": "+1 (555) 987-6543",
        "website": "https://acmecorp.com",
        "linkedin": "https://linkedin.com/in/janesmith",
        "twitter": "https://x.com/janesmith",
        "address": "123 Main St, San Francisco, CA 94105",
        "avatar_url": "",
        "department": "Product",
        "extra_fields": {},
    }
    default_data.update(test_data)

    rendered_html = render_signature(tmpl.html_content, default_data)
    return {"html": rendered_html, "template_name": tmpl.name}
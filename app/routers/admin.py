"""
API Router: Admin (user management + directory sync)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database import get_db
from app.models import User

router = APIRouter()


class UserCreate(BaseModel):
    email: str
    full_name: str = ""
    department: str = ""
    title: str = ""
    company: str = ""
    phone: str = ""
    mobile: str = ""
    website: str = ""
    linkedin: str = ""
    twitter: str = ""
    address: str = ""
    avatar_url: str = ""
    extra_fields: dict = {}


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    department: Optional[str] = None
    title: Optional[str] = None
    company: Optional[str] = None
    phone: Optional[str] = None
    mobile: Optional[str] = None
    website: Optional[str] = None
    linkedin: Optional[str] = None
    twitter: Optional[str] = None
    address: Optional[str] = None
    avatar_url: Optional[str] = None
    extra_fields: Optional[dict] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    department: str
    title: str
    company: str

    model_config = {"from_attributes": True}


@router.get("/users", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db)):
    """List all users."""
    return db.query(User).order_by(User.full_name).all()


@router.post("/users", response_model=UserResponse)
def create_user(data: UserCreate, db: Session = Depends(get_db)):
    """Add a user manually."""
    # Check for duplicate email
    existing = db.query(User).filter(User.email == data.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    user = User(
        email=data.email.lower(),
        full_name=data.full_name,
        department=data.department,
        title=data.title,
        company=data.company,
        phone=data.phone,
        mobile=data.mobile,
        website=data.website,
        linkedin=data.linkedin,
        twitter=data.twitter,
        address=data.address,
        avatar_url=data.avatar_url,
        extra_fields=data.extra_fields,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: int, data: UserUpdate, db: Session = Depends(get_db)):
    """Update a user's profile."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)
    return user


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    """Delete a user (and their individual rules)."""
    from app.models import Rule

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Delete associated rules
    db.query(Rule).filter(Rule.user_id == user_id).delete()
    db.delete(user)
    db.commit()
    return {"success": True, "message": "User deleted"}


@router.post("/sync/google-workspace")
async def sync_google_workspace(db: Session = Depends(get_db)):
    """
    Sync users from Google Workspace Admin Directory API.

    Requires: GOOGLE_WORKSPACE_CREDENTIALS (path to service account JSON)
    and GOOGLE_WORKSPACE_DOMAIN env var.

    This is a placeholder — implement based on your Workspace setup.
    """
    # TODO: Implement Google Workspace sync
    # 1. Authenticate with service account
    # 2. Fetch all users from Admin SDK Directory API
    # 3. Upsert into local User table
    return {"message": "Google Workspace sync not yet implemented", "status": "placeholder"}


@router.post("/sync/azure-ad")
async def sync_azure_ad(db: Session = Depends(get_db)):
    """
    Sync users from Azure AD (Microsoft Graph API).

    Requires: AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_TENANT_ID env vars.

    This is a placeholder — implement based on your Azure setup.
    """
    # TODO: Implement Azure AD sync
    return {"message": "Azure AD sync not yet implemented", "status": "placeholder"}
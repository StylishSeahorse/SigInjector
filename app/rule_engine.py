"""
Rule Engine — assigns the correct signature template to an outgoing email.

Priority order (lowest number wins):
  1. INDIVIDUAL rule matching exact sender email     (priority 1–49)
  2. DEPARTMENT rule matching user's department      (priority 50–99)
  3. DOMAIN rule matching sender email domain        (priority 100–199)
  4. DEFAULT fallback                                (priority 999)

If multiple rules match at the same priority, the most specific type wins:
  individual > department > domain > default
"""

from typing import Optional
from sqlalchemy.orm import Session, joinedload
from app.models import User, Rule, SignatureTemplate, RuleType


def resolve_signature(db: Session, sender_email: str) -> tuple[Optional[SignatureTemplate], Optional[Rule]]:
    """
    Find the best-matching signature template for a sender.

    Args:
        db: SQLAlchemy session
        sender_email: The From address of the outgoing email

    Returns:
        (template, rule) — both may be None if no match found
    """
    # Extract domain from email
    domain = sender_email.split("@")[-1].lower().strip() if "@" in sender_email else ""

    # Load user if exists (for department matching)
    user = db.query(User).filter(User.email == sender_email.lower()).first()

    # Get all active rules, ordered by priority then specificity
    rules = (
        db.query(Rule)
        .options(joinedload(Rule.template))
        .filter(Rule.is_active == True)
        .order_by(Rule.priority.asc())
        .all()
    )

    best_match: Optional[Rule] = None
    best_score = 9999  # lower is better

    for rule in rules:
        score = _score_rule(rule, sender_email, domain, user)
        if score < best_score:
            best_score = score
            best_match = rule

    if best_match and best_match.template:
        return best_match.template, best_match

    # Fallback: look for a DEFAULT rule
    for rule in rules:
        if rule.rule_type == RuleType.DEFAULT and rule.template:
            return rule.template, rule

    return None, None


def _score_rule(rule: Rule, sender_email: str, domain: str, user: Optional[User]) -> int:
    """
    Score how well a rule matches. Lower = better match.
    Returns 9999 if no match.
    """
    email_lower = sender_email.lower().strip()

    if rule.rule_type == RuleType.INDIVIDUAL:
        # Exact email match — highest specificity
        if rule.match_value.lower() == email_lower:
            return rule.priority  # e.g. 1–49
        # Also check user_id link
        if user and rule.user_id == user.id:
            return rule.priority

    elif rule.rule_type == RuleType.DEPARTMENT:
        if user and user.department:
            if rule.match_value.lower() == user.department.lower():
                return 50 + rule.priority  # department rules get a small offset

    elif rule.rule_type == RuleType.DOMAIN:
        if domain and rule.match_value.lower() == domain:
            return 100 + rule.priority  # domain rules get more offset

    elif rule.rule_type == RuleType.DEFAULT:
        return 9000 + rule.priority  # fallback, only used if nothing else matches

    return 9999  # no match


def get_user_data(user: Optional[User], sender_email: str) -> dict:
    """Build the merge-tag data dict from a User record or raw email."""
    if user:
        data = {
            "full_name": user.full_name or "",
            "title": user.title or "",
            "company": user.company or "",
            "email": user.email,
            "phone": user.phone or "",
            "mobile": user.mobile or "",
            "website": user.website or "",
            "linkedin": user.linkedin or "",
            "twitter": user.twitter or "",
            "address": user.address or "",
            "avatar_url": user.avatar_url or "",
            "department": user.department or "",
            "extra_fields": user.extra_fields or {},
        }
        return data
    else:
        # Minimal data from email address alone
        name_part = sender_email.split("@")[0] if "@" in sender_email else sender_email
        domain = sender_email.split("@")[-1] if "@" in sender_email else ""
        return {
            "full_name": name_part.replace(".", " ").title(),
            "email": sender_email,
            "company": domain,
            "title": "",
            "phone": "",
            "mobile": "",
            "website": "",
            "linkedin": "",
            "twitter": "",
            "address": "",
            "avatar_url": "",
            "department": "",
            "extra_fields": {},
        }
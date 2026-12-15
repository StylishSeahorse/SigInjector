"""
Signature Template Engine

Renders HTML signatures by replacing {{merge_tags}} with user data.
Supports:
  - Standard fields: {{full_name}}, {{title}}, {{company}}, {{email}}, {{phone}}, etc.
  - Custom fields from User.extra_fields JSON
  - Conditional blocks: {{#if department}}...{{/if}}
  - Fallback syntax: {{field || default value}}
"""

import re
from typing import Optional


# Regex patterns
MERGE_TAG = re.compile(r"\{\{([^}]+)\}\}")
IF_BLOCK = re.compile(r"\{\{#if\s+(\w+)\s*\}\}(.*?)\{\{/if\}\}", re.DOTALL)
FALLBACK_SEP = "||"


def _resolve_field(user_data: dict, field_expr: str) -> str:
    """Resolve a single merge tag expression, handling fallback syntax."""
    parts = [p.strip() for p in field_expr.split(FALLBACK_SEP)]
    field_name = parts[0]

    # Try standard attribute first
    value = user_data.get(field_name, "")
    if value:
        return str(value)

    # Try extra_fields
    extra = user_data.get("extra_fields", {})
    if isinstance(extra, dict) and field_name in extra:
        val = extra[field_name]
        if val:
            return str(val)

    # Fallback
    if len(parts) > 1:
        return parts[1]

    return ""


def render_signature(html_template: str, user_data: dict) -> str:
    """
    Render an HTML signature template with user data.

    Args:
        html_template: Raw HTML string containing {{merge_tags}}
        user_data: Dict of user attributes (from User model or API payload)

    Returns:
        Rendered HTML string with all merge tags replaced
    """
    result = html_template

    # 1. Process {{#if field}}...{{/if}} conditional blocks
    def replace_if_block(match):
        field_name = match.group(1)
        block_content = match.group(2)
        # Check if field has a truthy value
        val = user_data.get(field_name, "")
        if not val:
            extra = user_data.get("extra_fields", {})
            if isinstance(extra, dict):
                val = extra.get(field_name, "")
        if val:
            return block_content  # Keep the block, it will be processed further
        else:
            return ""  # Remove the entire block

    result = IF_BLOCK.sub(replace_if_block, result)

    # 2. Replace all {{merge_tag}} expressions
    def replace_merge_tag(match):
        expr = match.group(1).strip()
        return _resolve_field(user_data, expr)

    result = MERGE_TAG.sub(replace_merge_tag, result)

    # 3. Clean up any leftover empty conditional artifacts
    result = re.sub(r"\{\{#if\s+\w+\s*\}\}", "", result)
    result = re.sub(r"\{\{/if\}\}", "", result)

    return result


def extract_merge_tags(html_template: str) -> list[str]:
    """Extract all merge tag names from a template (for validation / UI hints)."""
    tags = set()
    for match in MERGE_TAG.finditer(html_template):
        expr = match.group(1).strip()
        # Handle fallback syntax — take the primary field name
        field_name = expr.split(FALLBACK_SEP)[0].strip()
        if field_name:
            tags.add(field_name)
    return sorted(tags)


def validate_template(html_template: str, available_fields: list[str]) -> dict:
    """
    Validate a template against available fields.

    Returns:
        {"valid": bool, "unknown_tags": [...], "missing_required": [...]}
    """
    used_tags = extract_merge_tags(html_template)
    unknown = [t for t in used_tags if t not in available_fields]

    # Check required fields are present
    required = ["full_name", "company"]
    missing = [r for r in required if r not in used_tags]

    return {
        "valid": len(unknown) == 0,
        "unknown_tags": unknown,
        "missing_required": missing,
        "used_tags": used_tags,
    }


# Standard merge fields available to all templates
STANDARD_FIELDS = [
    "full_name", "title", "company", "email", "phone", "mobile",
    "website", "linkedin", "twitter", "address", "avatar_url",
    "department",
]
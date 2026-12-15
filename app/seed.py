"""
Seed default signature templates and a sample rule.
Runs on first startup if the DB is empty.
"""

from app.database import SessionLocal
from app.models import SignatureTemplate, Rule, RuleType


DEFAULT_TEMPLATES = [
    {
        "name": "Corporate — Verbose",
        "html_content": """
<table cellpadding="0" cellspacing="0" border="0" style="font-family: Arial, Helvetica, sans-serif; font-size: 14px; color: #333333; line-height: 1.5;">
  <tr>
    <td style="padding-right: 20px; vertical-align: top;">
      {{#if avatar_url}}<img src="{{avatar_url}}" alt="{{full_name}}" width="80" height="80" style="border-radius: 50%; border: 0;" /><br>{{/if}}
    </td>
    <td style="vertical-align: top;">
      <strong style="font-size: 16px; color: #1a1a1a;">{{full_name}}</strong><br>
      <span style="color: #666666;">{{title || Team Member}}</span><br>
      <span style="color: #0066cc; font-weight: bold;">{{company}}</span><br>
      {{#if department}}<span style="color: #888888; font-size: 12px;">{{department}}</span><br>{{/if}}
      <br>
      <table cellpadding="0" cellspacing="0" border="0" style="font-size: 13px;">
        {{#if phone}}<tr><td style="padding: 2px 0;"><strong>E:</strong> <a href="mailto:{{email}}" style="color: #0066cc; text-decoration: none;">{{email}}</a></td></tr>{{/if}}
        {{#if mobile}}<tr><td style="padding: 2px 0;"><strong>M:</strong> {{mobile}}</td></tr>{{/if}}
        {{#if website}}<tr><td style="padding: 2px 0;"><strong>W:</strong> <a href="{{website}}" style="color: #0066cc; text-decoration: none;">{{website}}</a></td></tr>{{/if}}
      </table>
      {{#if linkedin}}<br><a href="{{linkedin}}" style="display: inline-block; margin-right: 8px;"><img src="https://cdn.jsdelivr.net/npm/simple-icons@v9/icons/linkedin.svg" alt="LinkedIn" width="20" height="20" style="vertical-align: middle;" /></a>{{/if}}
      {{#if twitter}}<a href="{{twitter}}" style="display: inline-block; margin-right: 8px;"><img src="https://cdn.jsdelivr.net/npm/simple-icons@v9/icons/x.svg" alt="X/Twitter" width="20" height="20" style="vertical-align: middle;" /></a>{{/if}}
    </td>
  </tr>
</table>
""",
    },
    {
        "name": "Minimal — Replies Only",
        "html_content": """
<table cellpadding="0" cellspacing="0" border="0" style="font-family: Arial, sans-serif; font-size: 13px; color: #555555;">
  <tr>
    <td>
      -- <br>
      <strong>{{full_name}}</strong> | {{title || Team Member}}<br>
      <a href="{{website}}" style="color: #0066cc;">{{company}}</a> | {{email}}
      {{#if phone}} | {{phone}}{{/if}}
    </td>
  </tr>
</table>
""",
    },
    {
        "name": "Sales — With CTA Banner",
        "html_content": """
<table cellpadding="0" cellspacing="0" border="0" style="font-family: Arial, Helvetica, sans-serif; font-size: 14px; color: #333333; max-width: 600px;">
  <tr>
    <td style="padding-bottom: 12px;">
      {{#if banner}}<a href="{{banner_url}}"><img src="{{banner}}" alt="Banner" width="400" style="max-width: 100%; border-radius: 4px;" /></a>{{/if}}
    </td>
  </tr>
  <tr>
    <td style="border-top: 2px solid #0066cc; padding-top: 12px;">
      <strong style="font-size: 15px;">{{full_name}}</strong><br>
      <span style="color: #666;">{{title || Sales Executive}}</span><br>
      <span style="color: #0066cc; font-weight: bold;">{{company}}</span><br>
      <br>
      📧 <a href="mailto:{{email}}" style="color: #0066cc;">{{email}}</a><br>
      {{#if phone}}📞 {{phone}}<br>{{/if}}
      {{#if website}}🌐 <a href="{{website}}" style="color: #0066cc;">{{website}}</a><br>{{/if}}
      {{#if calendly}}<br><a href="{{calendly}}" style="display: inline-block; background: #0066cc; color: white; padding: 8px 16px; text-decoration: none; border-radius: 4px; font-size: 13px;">📅 Book a Meeting</a>{{/if}}
    </td>
  </tr>
</table>
""",
    },
]


def seed_defaults():
    """Insert default templates and a sample rule if DB is empty."""
    db = SessionLocal()
    try:
        # Check if already seeded
        if db.query(SignatureTemplate).count() > 0:
            return

        # Create templates
        templates = []
        for tmpl_data in DEFAULT_TEMPLATES:
            tmpl = SignatureTemplate(
                name=tmpl_data["name"],
                html_content=tmpl_data["html_content"].strip(),
            )
            db.add(tmpl)
            templates.append(tmpl)

        db.commit()

        # Create a default rule (applies to everyone if nothing else matches)
        default_rule = Rule(
            rule_type=RuleType.DEFAULT,
            match_value="",
            template_id=templates[0].id,  # Corporate — Verbose
            priority=999,
        )
        db.add(default_rule)
        db.commit()

        print(f"✅ Seeded {len(templates)} templates + 1 default rule")

    finally:
        db.close()
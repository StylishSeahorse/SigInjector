# SigForge — Email Signature Platform

A self-hosted email signature management platform (like INKY / Crosswehere) built for **Gmail + SMTP2GO** setups. Automatically injects HTML signatures into outgoing emails based on rules (domain, department, or individual user).

## Features

- ✅ **HTML Signature Templates** — Create rich signatures with merge tags like `{{full_name}}`, `{{company}}`, `{{phone}}`
- ✅ **Rule-Based Assignment** — Auto-assign templates by domain, department, or individual email
- ✅ **Dynamic Merge Tags** — Pull user data from your directory (Google Workspace / Azure AD) or manual profiles
- ✅ **SMTP2GO Integration** — Send via REST API or raw SMTP with automatic signature injection
- ✅ **Admin Dashboard** — Web UI for managing templates, rules, and users
- ✅ **Preview & Testing** — Test signatures before sending
- ✅ **Send Logs** — Audit trail of every outbound message

## Architecture

```
sigforge/
├── main.py                 # FastAPI app entry point
├── requirements.txt        # Python dependencies
├── app/
│   ├── database.py         # SQLAlchemy setup (SQLite for dev, swap for Postgres)
│   ├── models.py           # Data models: User, SignatureTemplate, Rule, SendLog
│   ├── template_engine.py  # Merge tag rendering with conditionals & fallbacks
│   ├── rule_engine.py      # Priority-based rule matching
│   ├── smtp2go.py          # SMTP2GO API integration
│   ├── seed.py             # Default templates on first run
│   ├── routers/
│   │   ├── signatures.py   # CRUD for templates
│   │   ├── rules.py        # CRUD for assignment rules + test endpoint
│   │   ├── send.py         # Trigger email sending
│   │   └── admin.py        # User management + directory sync (placeholder)
│   ├── templates/
│   │   └── dashboard.html  # Admin web UI
│   └── static/             # CSS, JS assets
└── tests/
    └── test_sigforge.py    # End-to-end tests
```

## Quick Start

### 1. Install Dependencies

```bash
cd sigforge
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
# Required for sending emails via SMTP2GO
export SMTP2GO_API_KEY="your-api-key-here"

# Optional: use region-specific API endpoint (recommended for production)
export SMTP2GO_API_URL="https://us-api.smtp2go.com/v3/email/send"

# Optional: default sender if not specified per-request
export SIGFORGE_DEFAULT_FROM="noreply@yourcompany.com"
```

Get your SMTP2GO API key from: **Dashboard → Sending → API Keys**

### 3. Run the Server

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Visit: **http://localhost:8000**

### 4. Create Your First Signature

1. Click **+ New Template** in the dashboard
2. Use merge tags like `{{full_name}}`, `{{company}}`, `{{phone}}`
3. Use conditionals: `{{#if linkedin}}...{{/if}}` to show social links only if present
4. Use fallbacks: `{{title || Team Member}}` to show default text if field is empty

### 5. Assign Templates with Rules

Create rules to automatically assign templates:

- **Domain rule**: All emails from `@yourcompany.com` → "Corporate Template"
- **Department rule**: Users in "Sales" → "Sales — With CTA Banner"
- **Individual rule**: `ceo@yourcompany.com` → "Executive Signature"

Rules are evaluated by priority (lower number = higher priority).

### 6. Send Test Email

Use the **Send Test Email** form in the dashboard, or call the API:

```bash
curl -X POST http://localhost:8000/api/send/ \
  -H "Content-Type: application/json" \
  -d '{
    "from_email": "john@yourcompany.com",
    "to_emails": ["jane@example.com"],
    "subject": "Test from SigForge",
    "html_body": "<p>Hi Jane,</p><p>This is a test.</p>"
  }'
```

The signature will be automatically injected based on your rules!

## API Endpoints

### Signatures (Templates)

- `GET /api/signatures/` — List all templates
- `POST /api/signatures/` — Create template
- `GET /api/signatures/{id}` — Get template
- `PUT /api/signatures/{id}` — Update template
- `DELETE /api/signatures/{id}` — Delete template
- `POST /api/signatures/{id}/preview` — Preview with sample data

### Rules

- `GET /api/rules/` — List all rules
- `POST /api/rules/` — Create rule
- `PUT /api/rules/{id}` — Update rule
- `DELETE /api/rules/{id}` — Delete rule
- `GET /api/rules/test?sender_email=...` — Test which signature applies

### Send

- `POST /api/send/` — Send email with signature injection
- `GET /api/send/logs` — View send history

### Admin

- `GET /api/admin/users` — List users
- `POST /api/admin/users` — Add user
- `PUT /api/admin/users/{id}` — Update user
- `DELETE /api/admin/users/{id}` — Delete user
- `POST /api/admin/sync/google-workspace` — Sync from Google Workspace (placeholder)
- `POST /api/admin/sync/azure-ad` — Sync from Azure AD (placeholder)

## Merge Tags Reference

### Standard Fields

- `{{full_name}}` — User's full name
- `{{title}}` — Job title
- `{{company}}` — Company name
- `{{email}}` — Email address
- `{{phone}}` — Office phone
- `{{mobile}}` — Mobile phone
- `{{website}}` — Company website
- `{{linkedin}}` — LinkedIn profile URL
- `{{twitter}}` — X/Twitter profile URL
- `{{address}}` — Physical address
- `{{avatar_url}}` — Profile picture URL
- `{{department}}` — Department name

### Custom Fields

Add custom fields via the `extra_fields` JSON column on User models:

```python
user.extra_fields = {
    "calendly": "https://calendly.com/yourname",
    "banner_url": "https://yoursite.com/promo"
}
```

Then use in templates: `{{calendly}}`, `{{banner_url}}`

### Conditional Blocks

Only show content if a field exists:

```html
{{#if linkedin}}
  <a href="{{linkedin}}">LinkedIn</a>
{{/if}}
```

### Fallback Syntax

Show default text if field is empty:

```html
{{title || Team Member}}
```

## Rule Priority System

Rules are evaluated in this order (lowest priority number wins):

1. **Individual rules** (priority 1–49) — Exact email match
2. **Department rules** (priority 50–99) — Match user's department
3. **Domain rules** (priority 100–199) — Match sender email domain
4. **Default rule** (priority 999) — Fallback when nothing else matches

Example:

```json
[
  {"rule_type": "individual", "match_value": "ceo@company.com", "priority": 1},
  {"rule_type": "department", "match_value": "Sales", "priority": 50},
  {"rule_type": "domain", "match_value": "company.com", "priority": 100},
  {"rule_type": "default", "match_value": "", "priority": 999}
]
```

## Gmail + SMTP2GO Setup

### Option 1: REST API (Recommended)

1. Get your API key from SMTP2GO dashboard
2. Set `SMTP2GO_API_KEY` environment variable
3. Use the `/api/send/` endpoint — signatures are injected automatically

### Option 2: Raw SMTP

If you prefer raw SMTP over the REST API:

1. Set `SMTP2GO_SMTP_USER` and `SMTP2GO_SMTP_PASS` env vars
2. Use the `send_via_smtp()` function in `app/smtp2go.py`
3. Connect to `mail.smtp2go.com:587` with TLS

### Gmail Forwarding Setup

To forward emails from Gmail through SMTP2GO:

1. In Gmail Settings → **See all settings** → **Accounts and Import**
2. Under "Send mail as", click **Add another email address**
3. Use your SMTP2GO credentials:
   - SMTP Server: `mail.smtp2go.com`
   - Port: `587` (TLS) or `25`
   - Username: Your SMTP2GO username
   - Password: Your SMTP2GO password
4. Gmail will now send through SMTP2GO instead of Gmail's servers

**Note**: SigForge intercepts outgoing emails at the API level, so you can also use it as a standalone sending service without Gmail forwarding.

## Production Deployment

### Switch to PostgreSQL

Edit `app/database.py`:

```python
DATABASE_URL = "postgresql://user:password@localhost/sigforge"
```

Install psycopg2:

```bash
pip install psycopg2-binary
```

### Run with Gunicorn + Uvicorn Workers

```bash
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Set Up Reverse Proxy (Nginx)

```nginx
server {
    listen 80;
    server_name sigforge.yourcompany.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Directory Sync (Google Workspace / Azure AD)

The admin router includes placeholder endpoints for syncing users from your directory:

- `POST /api/admin/sync/google-workspace` — Implement using Google Admin SDK Directory API
- `POST /api/admin/sync/azure-ad` — Implement using Microsoft Graph API

See the TODO comments in `app/routers/admin.py` for implementation details.

## Testing

Run the test suite:

```bash
pytest tests/test_sigforge.py -v
```

Tests cover:
- Health check
- Template CRUD operations
- Rule creation and matching
- Template preview with merge tags
- User management
- Merge tag validation

## Comparison: SigForge vs INKY / Crosswehere

| Feature | SigForge | INKY | Crosswehere |
|---------|----------|------|-------------|
| **Deployment** | Self-hosted | Cloud SaaS | Cloud SaaS |
| **Cost** | Free (your infra) | $5–15/user/mo | $3–8/user/mo |
| **Email Platform** | Gmail + SMTP2GO | M365, Google Workspace | M365, Google Workspace, Exchange |
| **Merge Tags** | ✅ Custom fields | ✅ Directory sync | ✅ Directory sync |
| **Rule Engine** | ✅ Domain/dept/individual | ✅ Advanced rules | ✅ C# formula rules |
| **Directory Sync** | 🔜 Placeholder | ✅ Azure AD, LDAP | ✅ Entra ID, HRIS |
| **API Access** | ✅ Full REST API | ❌ Limited | ❌ Limited |
| **Customization** | ✅ Full control | ❌ Template-based | ❌ Template-based |

**When to use SigForge:**
- You want full control over signature logic
- You're comfortable with self-hosting
- You need custom merge fields beyond standard directory attributes
- You want to avoid per-user SaaS fees

**When to use INKY/Crosswehere:**
- You want zero-maintenance cloud hosting
- You need deep M365/Exchange integration
- You want built-in directory sync without coding
- You prefer vendor support over self-managed infrastructure

## License

MIT License — free to use, modify, and distribute.

## Contributing

Pull requests welcome! Please add tests for new features.

## Support

For issues or questions:
- Open a GitHub issue
- Check the API docs at `/docs` (FastAPI auto-generated Swagger UI)

---

**Built with ❤️ for teams that want control over their email signatures.**
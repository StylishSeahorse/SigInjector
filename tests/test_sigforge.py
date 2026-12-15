"""
End-to-end tests for SigForge.

Run with: pytest tests/test_sigforge.py -v
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from main import app

# Use in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_sigforge.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    """Create tables before each test, drop after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_health_check():
    """Test that the health endpoint works."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_template():
    """Test creating a signature template."""
    template_data = {
        "name": "Test Template",
        "html_content": "<div>{{full_name}} | {{company}}</div>",
        "is_active": True,
    }
    response = client.post("/api/signatures/", json=template_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Template"
    assert data["version"] == 1


def test_list_templates():
    """Test listing templates."""
    # Create a template first
    client.post("/api/signatures/", json={
        "name": "Template 1",
        "html_content": "<div>{{full_name}}</div>",
    })
    
    response = client.get("/api/signatures/")
    assert response.status_code == 200
    templates = response.json()
    assert len(templates) >= 1


def test_preview_template():
    """Test template preview with sample data."""
    # Create template
    create_response = client.post("/api/signatures/", json={
        "name": "Preview Test",
        "html_content": "<div>{{full_name}} from {{company}}</div>",
    })
    template_id = create_response.json()["id"]
    
    # Preview it
    response = client.post(f"/api/signatures/{template_id}/preview", json={
        "full_name": "John Doe",
        "company": "Test Corp"
    })
    assert response.status_code == 200
    data = response.json()
    assert "John Doe" in data["html"]
    assert "Test Corp" in data["html"]


def test_create_user():
    """Test creating a user."""
    user_data = {
        "email": "test@example.com",
        "full_name": "Test User",
        "department": "Engineering",
        "title": "Software Engineer",
    }
    response = client.post("/api/admin/users", json=user_data)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["full_name"] == "Test User"


def test_create_rule():
    """Test creating an assignment rule."""
    # Create template first
    tmpl_response = client.post("/api/signatures/", json={
        "name": "Rule Test Template",
        "html_content": "<div>{{company}}</div>",
    })
    template_id = tmpl_response.json()["id"]
    
    # Create rule
    rule_data = {
        "rule_type": "domain",
        "match_value": "example.com",
        "template_id": template_id,
        "priority": 100,
    }
    response = client.post("/api/rules/", json=rule_data)
    assert response.status_code == 200
    data = response.json()
    assert data["rule_type"] == "domain"
    assert data["match_value"] == "example.com"


def test_test_rule_endpoint():
    """Test the rule testing endpoint."""
    # Create template and rule
    tmpl_response = client.post("/api/signatures/", json={
        "name": "Domain Match Test",
        "html_content": "<div>{{full_name}} @ {{company}}</div>",
    })
    template_id = tmpl_response.json()["id"]
    
    client.post("/api/rules/", json={
        "rule_type": "domain",
        "match_value": "testcorp.com",
        "template_id": template_id,
        "priority": 100,
    })
    
    # Test the rule
    response = client.get("/api/rules/test?sender_email=john@testcorp.com")
    assert response.status_code == 200
    data = response.json()
    assert data["matched"] == True
    assert data["template_name"] == "Domain Match Test"


def test_template_validation():
    """Test that invalid merge tags are rejected."""
    response = client.post("/api/signatures/", json={
        "name": "Invalid Template",
        "html_content": "<div>{{unknown_field}}</div>",
    })
    # Should fail validation (unknown_field not in STANDARD_FIELDS)
    assert response.status_code == 400
    assert "Unknown merge tags" in response.json()["detail"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
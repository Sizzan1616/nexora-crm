import pytest
from app import create_app
from app.extensions import db
from app.models.user import User


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_user_registration(client, app):
    """Test standard business client registration."""
    res = client.post("/auth/register", data={
        "full_name": "Rohan Gupta",
        "business_name": "Gupta Hardware & Tools",
        "email": "rohan@guptahardware.in",
        "phone": "+91 98765 12345",
        "password": "Password123",
        "confirm_password": "Password123"
    }, follow_redirects=True)

    assert res.status_code == 200
    with app.app_context():
        user = User.query.filter_by(email="rohan@guptahardware.in").first()
        assert user is not None
        assert user.role == "client"
        assert user.check_password("Password123")


def test_login_success_and_invalid(client, app):
    """Test valid and invalid login flows."""
    with app.app_context():
        user = User(
            full_name="Meera Sen",
            business_name="Sen Enterprises",
            email="meera@sen.in",
            role="client",
            is_active=True
        )
        user.set_password("SecurePass1")
        db.session.add(user)
        db.session.commit()

    # Invalid login first
    res_invalid = client.post("/auth/login", data={
        "email": "meera@sen.in",
        "password": "WrongPassword"
    }, follow_redirects=True)
    assert res_invalid.status_code == 200
    assert b"Invalid email or password" in res_invalid.data

    # Valid login
    res_valid = client.post("/auth/login", data={
        "email": "meera@sen.in",
        "password": "SecurePass1"
    }, follow_redirects=True)
    assert res_valid.status_code == 200
    assert b"Welcome back" in res_valid.data


def test_protected_dashboard_redirects_unauthenticated(client):
    """Test unauthenticated request to /client/dashboard is redirected."""
    res = client.get("/client/dashboard", follow_redirects=False)
    assert res.status_code == 302
    assert "/auth/login" in res.headers["Location"]


def test_logout(client, app):
    """Test user logout."""
    with app.app_context():
        user = User(
            full_name="Test User",
            business_name="Test Co",
            email="test@user.in",
            role="client",
            is_active=True
        )
        user.set_password("Pass1234")
        db.session.add(user)
        db.session.commit()

    client.post("/auth/login", data={"email": "test@user.in", "password": "Pass1234"})
    res_logout = client.get("/auth/logout", follow_redirects=True)
    assert res_logout.status_code == 200
    assert b"signed out successfully" in res_logout.data

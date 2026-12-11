import pytest
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.support_ticket import SupportTicket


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


def login_user(client, email, password):
    return client.post("/auth/login", data={"email": email, "password": password}, follow_redirects=True)


def test_client_cannot_access_admin_portal(client, app):
    """Ensure standard clients are blocked with 403 Forbidden on admin routes."""
    with app.app_context():
        client_user = User(
            full_name="Standard Client",
            business_name="Standard Biz",
            email="client@standard.in",
            role="client",
            is_active=True
        )
        client_user.set_password("Pass1234")
        db.session.add(client_user)
        db.session.commit()

    login_user(client, "client@standard.in", "Pass1234")

    # Attempt to access admin routes directly via URL
    res_dash = client.get("/admin/dashboard")
    assert res_dash.status_code == 403

    res_users = client.get("/admin/users")
    assert res_users.status_code == 403

    res_settings = client.get("/admin/settings")
    assert res_settings.status_code == 403


def test_admin_portal_access_and_user_suspension(client, app):
    """Ensure admins can access admin panel and manage tenant account status."""
    with app.app_context():
        admin = User(
            full_name="Platform Admin",
            business_name="Platform HQ",
            email="admin@platform.in",
            role="admin",
            is_active=True
        )
        admin.set_password("AdminPass123")

        tenant = User(
            full_name="Tenant User",
            business_name="Tenant Corp",
            email="tenant@corp.in",
            role="client",
            is_active=True
        )
        tenant.set_password("TenantPass123")

        db.session.add_all([admin, tenant])
        db.session.commit()
        tenant_id = tenant.id

    login_user(client, "admin@platform.in", "AdminPass123")

    # Access Admin Dashboard
    res_dash = client.get("/admin/dashboard")
    assert res_dash.status_code == 200
    assert b"Platform Administration" in res_dash.data

    # Suspend tenant account
    res_toggle = client.post(f"/admin/users/{tenant_id}/toggle-status", follow_redirects=True)
    assert res_toggle.status_code == 200

    with app.app_context():
        suspended_tenant = db.session.get(User, tenant_id)
        assert suspended_tenant.is_active is False

    # Logout admin and verify suspended tenant cannot log in
    client.get("/auth/logout")
    res_suspended_login = client.post("/auth/login", data={
        "email": "tenant@corp.in",
        "password": "TenantPass123"
    }, follow_redirects=True)
    assert b"suspended" in res_suspended_login.data.lower()


def test_admin_respond_to_support_ticket(client, app):
    """Ensure admin can update and respond to support tickets."""
    with app.app_context():
        admin = User(full_name="Admin", business_name="HQ", email="adm@hq.in", role="admin", is_active=True)
        admin.set_password("AdminPass123")

        client_user = User(full_name="Client", business_name="Client Biz", email="cl@biz.in", role="client", is_active=True)
        client_user.set_password("Pass1234")
        db.session.add_all([admin, client_user])
        db.session.commit()

        ticket = SupportTicket(
            business_id=client_user.id,
            created_by=client_user.id,
            subject="Bug in tax report",
            category="Technical",
            priority="Medium",
            description="Numbers do not match my spreadsheet.",
            status="Open"
        )
        db.session.add(ticket)
        db.session.commit()
        ticket_id = ticket.id

    login_user(client, "adm@hq.in", "AdminPass123")

    # Respond to ticket
    res_respond = client.post(f"/admin/support-tickets/{ticket_id}/respond", data={
        "status": "Resolved",
        "priority": "High",
        "admin_response": "We verified your tax rounding formula and applied the update."
    }, follow_redirects=True)
    assert res_respond.status_code == 200

    with app.app_context():
        updated_ticket = db.session.get(SupportTicket, ticket_id)
        assert updated_ticket.status == "Resolved"
        assert updated_ticket.priority == "High"
        assert "tax rounding formula" in updated_ticket.admin_response

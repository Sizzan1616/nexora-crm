import pytest
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.customer import Customer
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


def test_customer_crud_and_validation(client, app):
    """Test customer creation, reading, updating and deleting."""
    with app.app_context():
        user = User(
            full_name="Aarav Sharma",
            business_name="Sharma Tech Solutions",
            email="aarav@sharmatech.in",
            role="client",
            is_active=True
        )
        user.set_password("Pass1234")
        db.session.add(user)
        db.session.commit()

    login_user(client, "aarav@sharmatech.in", "Pass1234")

    # 1. Create Customer
    res_create = client.post("/client/customers/new", data={
        "name": "Kiran Rao",
        "company": "Rao Logistics Ltd",
        "email": "kiran@raologistics.in",
        "phone": "+91 98111 22334",
        "status": "Active",
        "address": "Transport Nagar, Indore, MP",
        "notes": "Fast growing warehouse partner"
    }, follow_redirects=True)
    assert res_create.status_code == 200

    with app.app_context():
        cust = Customer.query.filter_by(name="Kiran Rao").first()
        assert cust is not None
        assert cust.company == "Rao Logistics Ltd"
        cust_id = cust.id

    # 2. View Customer Details
    res_detail = client.get(f"/client/customers/{cust_id}")
    assert res_detail.status_code == 200
    assert b"Kiran Rao" in res_detail.data

    # 3. Edit Customer
    res_edit = client.post(f"/client/customers/{cust_id}/edit", data={
        "name": "Kiran Rao Updated",
        "company": "Rao Logistics & Express",
        "email": "kiran@raologistics.in",
        "phone": "+91 98111 22334",
        "status": "Active",
        "address": "Indore, MP",
        "notes": "Updated note"
    }, follow_redirects=True)
    assert res_edit.status_code == 200

    with app.app_context():
        cust = db.session.get(Customer, cust_id)
        assert cust.name == "Kiran Rao Updated"
        assert cust.company == "Rao Logistics & Express"

    # 4. Delete Customer
    res_del = client.post(f"/client/customers/{cust_id}/delete", follow_redirects=True)
    assert res_del.status_code == 200
    with app.app_context():
        assert db.session.get(Customer, cust_id) is None


def test_tenant_data_isolation(client, app):
    """Ensure User A cannot view, edit or delete User B's customer data."""
    with app.app_context():
        user_a = User(full_name="User A", business_name="Biz A", email="a@biz.in", role="client", is_active=True)
        user_a.set_password("Pass1234")
        user_b = User(full_name="User B", business_name="Biz B", email="b@biz.in", role="client", is_active=True)
        user_b.set_password("Pass1234")
        db.session.add_all([user_a, user_b])
        db.session.commit()

        # Customer belonging to Business B
        cust_b = Customer(
            business_id=user_b.id,
            name="Confidential Client of B",
            email="confidential@clientb.com",
            status="Active"
        )
        db.session.add(cust_b)
        db.session.commit()
        cust_b_id = cust_b.id

    # Log in as User A
    login_user(client, "a@biz.in", "Pass1234")

    # User A tries to view User B's customer -> Must be 404
    res_view = client.get(f"/client/customers/{cust_b_id}")
    assert res_view.status_code == 404

    # User A tries to delete User B's customer -> Must be 404
    res_delete = client.post(f"/client/customers/{cust_b_id}/delete")
    assert res_delete.status_code == 404

    # Verify customer still exists in database
    with app.app_context():
        assert db.session.get(Customer, cust_b_id) is not None


def test_support_ticket_creation(client, app):
    """Test customer creating a support ticket."""
    with app.app_context():
        user = User(full_name="User Support", business_name="Support Co", email="sup@co.in", role="client", is_active=True)
        user.set_password("Pass1234")
        db.session.add(user)
        db.session.commit()

    login_user(client, "sup@co.in", "Pass1234")
    res = client.post("/client/support", data={
        "subject": "Need help with GST invoices",
        "category": "Billing",
        "priority": "High",
        "description": "How do we print HSN codes on invoices?"
    }, follow_redirects=True)
    assert res.status_code == 200

    with app.app_context():
        ticket = SupportTicket.query.filter_by(subject="Need help with GST invoices").first()
        assert ticket is not None
        assert ticket.status == "Open"
        assert ticket.priority == "High"


def test_ai_email_generator(client, app):
    """Test AI Email and WhatsApp generation endpoint."""
    with app.app_context():
        user = User(full_name="Vikram Sales", business_name="Apex Tech", email="sales@apex.in", role="client", is_active=True)
        user.set_password("Pass1234")
        db.session.add(user)
        db.session.commit()

        cust = Customer(business_id=user.id, name="Suresh K", company="K Enterprises", email="suresh@k.in", phone="+91 98990 12345")
        db.session.add(cust)
        db.session.commit()
        cust_id = cust.id

    login_user(client, "sales@apex.in", "Pass1234")

    # GET generator page
    res_get = client.get("/client/email-generator")
    assert res_get.status_code == 200
    assert b"AI Commercial Outreach Engine" in res_get.data

    # POST generate email
    res_post = client.post("/client/email-generator", json={
        "email_type": "payment_reminder",
        "customer_id": cust_id,
        "tone": "urgent",
        "invoice_number": "INV-2026-99",
        "invoice_amount": "45,000.00",
        "due_date": "Yesterday"
    })
    assert res_post.status_code == 200
    data = res_post.get_json()
    assert "subject" in data
    assert "body" in data
    assert "whatsapp_text" in data
    assert "INV-2026-99" in data["subject"]
    assert "suresh@k.in" in data["recipient_email"]
    assert "+91 98990 12345" in data["recipient_phone"]


def test_subscription_plans_and_upgrade(client, app):
    """Test client viewing and upgrading their SaaS subscription tier."""
    with app.app_context():
        user = User(full_name="Sub User", business_name="Sub Business", email="sub@biz.in", role="client", is_active=True, plan="starter")
        user.set_password("Pass1234")
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    login_user(client, "sub@biz.in", "Pass1234")

    # 1. View subscription page
    res_sub = client.get("/client/subscription")
    assert res_sub.status_code == 200
    assert b"Starter MSME" in res_sub.data
    assert b"Growth Pro" in res_sub.data

    # 2. Upgrade plan to Growth Pro
    res_upgrade = client.post("/client/subscription/change-plan", data={"plan": "growth", "cycle": "monthly"}, follow_redirects=True)
    assert res_upgrade.status_code == 200
    assert b"Growth Pro" in res_upgrade.data

    with app.app_context():
        updated_user = db.session.get(User, user_id)
        assert updated_user.plan == "growth"
        assert updated_user.max_customers == 500

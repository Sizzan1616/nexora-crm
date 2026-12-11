from datetime import datetime, timedelta
from app.models.user import User
from app.models.customer import Customer
from app.models.email_campaign import EmailCampaign, EmailLog
from app.models.subscription_payment import SubscriptionPayment
from app.extensions import db


def login_user(client, email, password):
    return client.post("/auth/login", data={"email": email, "password": password}, follow_redirects=True)


def test_bulk_email_campaign_flow(client, app):
    """Test bulk campaign creation, recipient queueing, and dispatch logging."""
    with app.app_context():
        user = User(full_name="Email Tester", business_name="Email Biz", email="email@biz.in", role="client", is_active=True, plan="growth")
        user.set_password("Pass1234")
        db.session.add(user)
        db.session.commit()
        user_id = user.id

        # Add 3 customers (2 valid, 1 unsubscribed)
        c1 = Customer(business_id=user_id, name="Cust 1", email="c1@biz.in", status="Active")
        c2 = Customer(business_id=user_id, name="Cust 2", email="c2@biz.in", status="Active")
        c3 = Customer(business_id=user_id, name="Cust 3", email="c3@biz.in", status="Active", is_unsubscribed=True)
        db.session.add_all([c1, c2, c3])
        db.session.commit()

    login_user(client, "email@biz.in", "Pass1234")

    # 1. View Email Campaigns Dashboard
    res = client.get("/client/email-marketing/")
    assert res.status_code == 200
    assert b"Bulk Email Marketing" in res.data

    # 2. Launch New Campaign
    res_post = client.post("/client/email-marketing/new", data={
        "title": "Automated Test Campaign",
        "subject": "Hello {{name}} from {{business_name}}",
        "template_type": "promotional",
        "body_html": "<p>Hi {{name}}, here is your offer.</p>",
        "recipient_mode": "all"
    }, follow_redirects=True)
    assert res_post.status_code == 200
    assert b"Automated Test Campaign" in res_post.data

    with app.app_context():
        camp = EmailCampaign.query.filter_by(title="Automated Test Campaign").first()
        assert camp is not None
        assert camp.total_recipients == 2  # c3 was excluded because is_unsubscribed=True
        # Check logs queued
        logs = EmailLog.query.filter_by(campaign_id=camp.id).all()
        assert len(logs) == 2


def test_razorpay_order_and_payment_verification(client, app):
    """Test Razorpay order creation endpoint and HMAC payment activation."""
    with app.app_context():
        user = User(full_name="Payment Tester", business_name="Payment Biz", email="pay@biz.in", role="client", is_active=True, plan="starter")
        user.set_password("Pass1234")
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    login_user(client, "pay@biz.in", "Pass1234")

    # 1. Create Razorpay order (mock mode in test environment)
    res_order = client.post("/client/subscription/create-order", data={
        "plan": "growth",
        "billing_cycle": "monthly"
    })
    assert res_order.status_code == 200
    data = res_order.get_json()
    assert data["success"] is True
    assert "order" in data
    order_id = data["order"]["id"]

    # 2. Verify payment on server
    res_verify = client.post("/client/subscription/verify-payment", json={
        "razorpay_order_id": order_id,
        "razorpay_payment_id": "pay_test_captured_12345",
        "razorpay_signature": "sig_test_12345",
        "plan": "growth",
        "billing_cycle": "monthly"
    })
    assert res_verify.status_code == 200
    vdata = res_verify.get_json()
    assert vdata["success"] is True

    # 3. Check User has been upgraded and Payment recorded
    with app.app_context():
        u = db.session.get(User, user_id)
        assert u.plan == "growth"
        assert u.subscription_status == "active"
        assert u.subscription_end_date is not None

        py = SubscriptionPayment.query.filter_by(razorpay_order_id=order_id).first()
        assert py is not None
        assert py.status == "captured"
        assert py.amount == 2499


def test_superadmin_extended_features(client, app):
    """Test Super Admin dashboard, subscriptions console, and campaigns monitoring."""
    with app.app_context():
        admin = User(full_name="Super Admin", business_name="HQ", email="superadmin@biz.in", role="admin", is_active=True)
        admin.set_password("SuperPass123")
        db.session.add(admin)
        db.session.commit()

    login_user(client, "superadmin@biz.in", "SuperPass123")

    # Subscriptions console
    res_sub = client.get("/admin/subscriptions")
    assert res_sub.status_code == 200
    assert b"Subscription Ledger" in res_sub.data

    # Global Campaigns overview
    res_camp = client.get("/admin/campaigns")
    assert res_camp.status_code == 200
    assert b"Global Email Broadcasts" in res_camp.data

    # Activity Logs
    res_act = client.get("/admin/activity-logs")
    assert res_act.status_code == 200
    assert b"Platform Audit Trail" in res_act.data

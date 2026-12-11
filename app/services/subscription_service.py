import os
import hmac
import hashlib
from datetime import datetime, timedelta
from decimal import Decimal
import razorpay
from flask import current_app
from app.extensions import db
from app.models.subscription_payment import SubscriptionPayment, Notification, ActivityLog
from app.models.user import User

# Pricing Matrix
PLANS = {
    "free": {
        "id": "free",
        "name": "Free Starter",
        "badge": "badge-neutral",
        "monthly_price": 0,
        "yearly_price": 0,
        "customer_limit": 25,
        "invoice_limit": 10,
        "email_limit": 100,
        "description": "Essential CRM tools for solo founders & micro-enterprises starting out.",
        "features": [
            "Up to 25 Customer Profiles",
            "10 GST Invoices per month",
            "100 Marketing Emails/mo",
            "Kanban Sales Pipeline",
            "Standard Business Analytics"
        ]
    },
    "starter": {
        "id": "starter",
        "name": "Starter MSME",
        "badge": "badge-info",
        "monthly_price": 999,
        "yearly_price": 9990,  # 2 months free
        "customer_limit": 100,
        "invoice_limit": 50,
        "email_limit": 500,
        "description": "Ideal for small Indian retailers, traders, and consultancies.",
        "features": [
            "Up to 100 Customer Profiles",
            "50 GST Invoices per month",
            "500 Bulk Emails per month",
            "AI Assistant (Basic Copilot)",
            "Payment Reminders & WhatsApp Links",
            "Email & Chat Support"
        ]
    },
    "growth": {
        "id": "growth",
        "name": "Growth Pro",
        "badge": "badge-primary",
        "monthly_price": 2499,
        "yearly_price": 24990,  # 2 months free
        "customer_limit": 500,
        "invoice_limit": 250,
        "email_limit": 5000,
        "description": "For scaling distributors, manufacturers, and multi-employee teams.",
        "features": [
            "Up to 500 Customers",
            "250 Invoices per month",
            "5,000 Bulk Emails with Batch Engine",
            "AI Outreach & Email Generator",
            "Inventory & Low-stock Alerts",
            "Advanced Profit & Pipeline Reports",
            "Priority Support"
        ]
    },
    "business": {
        "id": "business",
        "name": "Business Scale",
        "badge": "badge-success",
        "monthly_price": 4999,
        "yearly_price": 49990,
        "customer_limit": 999999,
        "invoice_limit": 999999,
        "email_limit": 100000,
        "description": "Unrestricted enterprise capabilities for thriving corporations.",
        "features": [
            "Unlimited Customers",
            "Unlimited GST Invoices",
            "High-Volume Email Campaigns (10k+/day)",
            "Dedicated AI Business Advisor",
            "Custom SMTP & API Integration",
            "Dedicated Account Manager",
            "24/7 SLA Backed Support"
        ]
    }
}


class SubscriptionService:
    @staticmethod
    def get_razorpay_client():
        key_id = os.getenv("RAZORPAY_KEY_ID", "rzp_test_mock_crm_key")
        key_secret = os.getenv("RAZORPAY_KEY_SECRET", "mock_crm_secret_key_12345")
        return razorpay.Client(auth=(key_id, key_secret))

    @staticmethod
    def calculate_price(plan_key: str, billing_cycle: str) -> int:
        plan = PLANS.get(plan_key.lower(), PLANS["starter"])
        if billing_cycle == "yearly":
            return plan["yearly_price"]
        return plan["monthly_price"]

    @classmethod
    def create_razorpay_order(cls, user_id: int, plan_key: str, billing_cycle: str = "monthly"):
        """Create a Razorpay order or simulated test order."""
        price_inr = cls.calculate_price(plan_key, billing_cycle)
        if price_inr == 0:
            return None, "Free plan does not require checkout order"

        amount_paise = price_inr * 100
        key_id = os.getenv("RAZORPAY_KEY_ID", "")
        key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")

        # Create record in DB first
        payment = SubscriptionPayment(
            user_id=user_id,
            plan=plan_key,
            billing_cycle=billing_cycle,
            amount=Decimal(str(price_inr)),
            currency="INR",
            status="created"
        )
        db.session.add(payment)
        db.session.commit()

        if not key_id or not key_secret or key_id.startswith("rzp_test_mock") or current_app.config.get("TESTING"):
            # Mock Razorpay order for development/demo when live keys are absent or during automated test suites
            order_id = f"order_mock_{payment.id}_{int(datetime.utcnow().timestamp())}"
            payment.razorpay_order_id = order_id
            db.session.commit()
            return {
                "id": order_id,
                "amount": amount_paise,
                "currency": "INR",
                "key_id": key_id or "rzp_test_mock_crm_key",
                "is_mock": True,
                "payment_record_id": payment.id
            }, None

        try:
            client = cls.get_razorpay_client()
            razorpay_order = client.order.create({
                "amount": amount_paise,
                "currency": "INR",
                "receipt": f"rcpt_sub_{payment.id}",
                "notes": {
                    "user_id": str(user_id),
                    "plan": plan_key,
                    "cycle": billing_cycle
                }
            })
            payment.razorpay_order_id = razorpay_order["id"]
            db.session.commit()
            return {
                "id": razorpay_order["id"],
                "amount": razorpay_order["amount"],
                "currency": razorpay_order["currency"],
                "key_id": key_id,
                "is_mock": False,
                "payment_record_id": payment.id
            }, None
        except Exception as ex:
            return None, str(ex)

    @classmethod
    def verify_and_activate(cls, user_id: int, razorpay_order_id: str, razorpay_payment_id: str, razorpay_signature: str, plan_key: str, billing_cycle: str):
        """Verifies HMAC signature, upgrades the tenant, sends WhatsApp/SMS receipt."""
        key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")
        is_mock = razorpay_order_id.startswith("order_mock_")

        if not is_mock and key_secret:
            # Genuine cryptographic signature verification
            expected_sig = hmac.new(
                key_secret.encode(),
                f"{razorpay_order_id}|{razorpay_payment_id}".encode(),
                hashlib.sha256
            ).hexdigest()
            if not hmac.compare_digest(expected_sig, razorpay_signature):
                return False, "Razorpay payment signature mismatch. Verification failed."

        # Find or create payment record
        payment = SubscriptionPayment.query.filter_by(razorpay_order_id=razorpay_order_id).first()
        if not payment:
            price_inr = cls.calculate_price(plan_key, billing_cycle)
            payment = SubscriptionPayment(
                user_id=user_id,
                plan=plan_key,
                billing_cycle=billing_cycle,
                amount=Decimal(str(price_inr)),
                currency="INR",
                razorpay_order_id=razorpay_order_id
            )
            db.session.add(payment)

        payment.razorpay_payment_id = razorpay_payment_id
        payment.razorpay_signature = razorpay_signature
        payment.status = "captured"
        payment.payment_method = "mock_test" if is_mock else "razorpay_online"
        payment.notes = f"Verified subscription to {plan_key.upper()} ({billing_cycle})"

        # Activate user subscription
        user = db.session.get(User, user_id)
        plan_cfg = PLANS.get(plan_key, PLANS["starter"])

        if user:
            user.plan = plan_key
            user.plan_billing_cycle = billing_cycle
            user.subscription_status = "active"

            # Duration: monthly=30 days, yearly=365 days
            days = 365 if billing_cycle == "yearly" else 30
            # If active, extend from current end date, else start today
            now = datetime.utcnow()
            if user.subscription_end_date and user.subscription_end_date > now:
                user.subscription_end_date = user.subscription_end_date + timedelta(days=days)
            else:
                user.subscription_end_date = now + timedelta(days=days)

            # Update tenant quota limits
            user.max_customers = plan_cfg["customer_limit"]
            user.max_invoices = plan_cfg["invoice_limit"]

            # In-app notification
            invoice_no = f"NXR-SUB-{now.strftime('%Y%m')}-{payment.id:04d}"
            notif = Notification(
                user_id=user.id,
                title=f"Subscription Activated — {plan_cfg['name']} 🎉",
                message=(
                    f"Payment of ₹{int(payment.amount):,} received. "
                    f"Your {plan_cfg['name']} plan is active through {user.subscription_end_date.strftime('%d %b %Y')}. "
                    f"Invoice: {invoice_no}. "
                    f"A WhatsApp/SMS receipt has been sent to your registered number."
                ),
                notification_type="payment_success",
                link="/client/subscription"
            )
            db.session.add(notif)

            # Activity log
            act = ActivityLog(
                user_id=user.id,
                business_name=user.business_name,
                action="subscription_activated",
                description=f"Subscribed to {plan_cfg['name']} ({billing_cycle}). Payment ID: {razorpay_payment_id}. Invoice: {invoice_no}"
            )
            db.session.add(act)

        db.session.commit()

        # WhatsApp/SMS receipt — non-blocking
        if user:
            try:
                from app.services.notification_service import send_payment_receipt_notification
                send_payment_receipt_notification(user, payment, plan_cfg, billing_cycle)
            except Exception:
                pass

        return True, "Subscription successfully activated!"

    @classmethod
    def check_and_generate_alerts(cls, app):
        """
        Scans all client accounts and generates:
        - In-app expiry notifications (7d, 3d, 1d, expired)
        - WhatsApp/SMS reminders at 7d and 1d
        Call this on user login (non-admin) and optionally via a background scheduler.
        """
        with app.app_context():
            now = datetime.utcnow()
            clients = User.query.filter_by(role="client").all()

            for client in clients:
                if client.plan == "free" or not client.subscription_end_date:
                    continue

                remaining_days = (client.subscription_end_date - now).days

                # Prevent duplicate notification within last 20 hours for same type
                recent_notifs = Notification.query.filter(
                    Notification.user_id == client.id,
                    Notification.created_at >= (now - timedelta(hours=20))
                ).all()
                existing_types = {n.notification_type for n in recent_notifs}

                new_notif = None
                send_wa = False

                if remaining_days == 7 and "expiry_warning_7" not in existing_types:
                    new_notif = Notification(
                        user_id=client.id,
                        title="Subscription Renewal Notice — 7 Days Left 🔔",
                        message=(
                            f"Your {client.plan_details['name']} plan expires on "
                            f"{client.subscription_end_date.strftime('%d %b %Y')}. "
                            f"Renew now to avoid pipeline interruption."
                        ),
                        notification_type="expiry_warning_7",
                        link="/client/subscription"
                    )
                    send_wa = True

                elif 3 <= remaining_days <= 5 and "expiry_warning_3" not in existing_types:
                    new_notif = Notification(
                        user_id=client.id,
                        title=f"Urgent: {remaining_days} Days Until Subscription Expiry ⚠️",
                        message=(
                            f"Your {client.plan_details['name']} plan expires on "
                            f"{client.subscription_end_date.strftime('%d %b %Y')}. "
                            f"Renew to keep invoices and email campaigns running without interruption."
                        ),
                        notification_type="expiry_warning_3",
                        link="/client/subscription"
                    )

                elif remaining_days == 1 and "expiry_warning_1" not in existing_types:
                    new_notif = Notification(
                        user_id=client.id,
                        title="⚠️ Final Notice: Subscription Expires Tomorrow!",
                        message=(
                            f"This is your last active day on the {client.plan_details['name']} plan. "
                            f"Renew immediately to maintain uninterrupted CRM access."
                        ),
                        notification_type="expiry_warning_1",
                        link="/client/subscription"
                    )
                    send_wa = True

                elif remaining_days <= 0 and client.subscription_status != "expired":
                    client.subscription_status = "expired"
                    new_notif = Notification(
                        user_id=client.id,
                        title="Subscription Expired — Action Required",
                        message=(
                            f"Your {client.plan_details['name']} CRM plan has expired. "
                            f"Upgrade or renew to restore invoice generation, email campaigns, and AI features."
                        ),
                        notification_type="expired",
                        link="/client/subscription"
                    )
                    send_wa = True

                if new_notif:
                    db.session.add(new_notif)

                    # WhatsApp/SMS reminder for critical milestones
                    if send_wa:
                        try:
                            from app.services.notification_service import send_expiry_reminder_notification
                            send_expiry_reminder_notification(client, remaining_days)
                        except Exception:
                            pass

            db.session.commit()

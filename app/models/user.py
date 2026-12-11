from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    business_name = db.Column(db.String(160), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="client")  # 'client' or 'admin'
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    phone = db.Column(db.String(25), nullable=True)
    gst_number = db.Column(db.String(30), nullable=True)
    business_address = db.Column(db.Text, nullable=True)
    
    # Subscription & SaaS Tier Management
    plan = db.Column(db.String(30), default="growth", nullable=False)  # 'starter', 'growth', 'enterprise'
    plan_billing_cycle = db.Column(db.String(20), default="monthly", nullable=False)  # 'monthly', 'yearly'
    subscription_status = db.Column(db.String(30), default="active", nullable=False)  # 'trial', 'active', 'expired'
    subscription_end_date = db.Column(db.DateTime, nullable=True)
    max_customers = db.Column(db.Integer, default=500, nullable=False)
    max_invoices = db.Column(db.Integer, default=200, nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    customers = db.relationship("Customer", backref="business", lazy="dynamic", cascade="all, delete-orphan")
    leads = db.relationship("Lead", backref="business", lazy="dynamic", cascade="all, delete-orphan")
    followups = db.relationship("FollowUp", backref="business", lazy="dynamic", cascade="all, delete-orphan")
    products = db.relationship("Product", backref="business", lazy="dynamic", cascade="all, delete-orphan")
    orders = db.relationship("Order", backref="business", lazy="dynamic", cascade="all, delete-orphan")
    invoices = db.relationship("Invoice", backref="business", lazy="dynamic", cascade="all, delete-orphan")
    tickets = db.relationship("SupportTicket", backref="business", foreign_keys="SupportTicket.business_id", lazy="dynamic", cascade="all, delete-orphan")
    email_campaigns = db.relationship("EmailCampaign", backref="business", lazy="dynamic", cascade="all, delete-orphan")
    subscription_payments = db.relationship("SubscriptionPayment", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    notifications = db.relationship("Notification", backref="user", lazy="dynamic", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role in ["admin", "superadmin"]

    @property
    def is_superadmin(self):
        return self.role == "superadmin"

    @property
    def plan_details(self):
        plans = {
            "free": {
                "name": "Free Starter",
                "price": "₹0",
                "price_num": 0,
                "customer_limit": 25,
                "invoice_limit": 10,
                "email_limit": 100,
                "ai_limit": "Basic",
                "badge": "badge-neutral"
            },
            "starter": {
                "name": "Starter MSME",
                "price": "₹999",
                "price_num": 999,
                "customer_limit": 100,
                "invoice_limit": 50,
                "email_limit": 500,
                "ai_limit": "Standard",
                "badge": "badge-info"
            },
            "growth": {
                "name": "Growth Pro",
                "price": "₹2,499",
                "price_num": 2499,
                "customer_limit": 500,
                "invoice_limit": 250,
                "email_limit": 5000,
                "ai_limit": "Advanced Copilot",
                "badge": "badge-primary"
            },
            "business": {
                "name": "Business Scale",
                "price": "₹4,999",
                "price_num": 4999,
                "customer_limit": "Unlimited",
                "invoice_limit": "Unlimited",
                "email_limit": "Unlimited (10k/day)",
                "ai_limit": "Full Dedicated AI",
                "badge": "badge-success"
            },
            # Backward compatibility for existing enterprise key
            "enterprise": {
                "name": "Business Scale",
                "price": "₹4,999",
                "price_num": 4999,
                "customer_limit": "Unlimited",
                "invoice_limit": "Unlimited",
                "email_limit": "Unlimited (10k/day)",
                "ai_limit": "Full Dedicated AI",
                "badge": "badge-success"
            }
        }
        return plans.get(self.plan.lower(), plans["growth"])

    @property
    def days_until_expiry(self):
        if not self.subscription_end_date:
            return None
        delta = self.subscription_end_date - datetime.utcnow()
        return max(0, delta.days)

    @property
    def unread_notifications_count(self):
        return self.notifications.filter_by(is_read=False).count()

    @property
    def is_subscription_active(self):
        if not self.is_active:
            return False
        if self.plan == "free":
            return True
        if self.subscription_status in ["trial", "active"]:
            if self.subscription_end_date and self.subscription_end_date < datetime.utcnow():
                return False
            return True
        return False

    def get_id(self):
        return str(self.id)

    def __repr__(self):
        return f"<User {self.email} ({self.role} - Plan: {self.plan})>"

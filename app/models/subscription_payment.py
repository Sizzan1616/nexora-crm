from datetime import datetime
from decimal import Decimal
from app.extensions import db


class SubscriptionPayment(db.Model):
    __tablename__ = "subscription_payments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    plan = db.Column(db.String(40), nullable=False)  # free, starter, growth, business
    billing_cycle = db.Column(db.String(20), default="monthly", nullable=False)  # monthly, yearly
    amount = db.Column(db.Numeric(10, 2), nullable=False)  # In INR
    currency = db.Column(db.String(10), default="INR", nullable=False)
    
    # Razorpay Details
    razorpay_order_id = db.Column(db.String(120), nullable=True, index=True)
    razorpay_payment_id = db.Column(db.String(120), nullable=True, index=True)
    razorpay_signature = db.Column(db.String(255), nullable=True)
    
    status = db.Column(db.String(30), default="created", nullable=False)  # created, captured, failed, refunded
    payment_method = db.Column(db.String(50), nullable=True)  # card, upi, netbanking, wallet, mock_test
    notes = db.Column(db.Text, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<SubscriptionPayment #{self.id} User#{self.user_id} - ₹{self.amount} ({self.status})>"


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), default="info", nullable=False)  # renewal_reminder, payment_success, payment_failed, expiry_warning, campaign_complete, system
    link = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Notification #{self.id} for User#{self.user_id} - {self.notification_type}>"


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    business_name = db.Column(db.String(180), nullable=True)
    action = db.Column(db.String(100), nullable=False)  # customer_created, campaign_launched, subscription_upgraded, etc.
    description = db.Column(db.Text, nullable=False)
    ip_address = db.Column(db.String(60), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<ActivityLog #{self.id} '{self.action}'>"

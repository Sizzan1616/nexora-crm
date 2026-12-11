from datetime import datetime
from app.extensions import db


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    email = db.Column(db.String(180), nullable=True, index=True)
    phone = db.Column(db.String(30), nullable=True)
    company = db.Column(db.String(150), nullable=True)
    address = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default="Active", nullable=False)  # Active, Inactive, Lead
    is_unsubscribed = db.Column(db.Boolean, default=False, nullable=False)
    is_email_valid = db.Column(db.Boolean, default=True, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    leads = db.relationship("Lead", backref="customer", lazy="dynamic", cascade="all, delete-orphan")
    followups = db.relationship("FollowUp", backref="customer", lazy="dynamic", cascade="all, delete-orphan")
    orders = db.relationship("Order", backref="customer", lazy="dynamic")
    invoices = db.relationship("Invoice", backref="customer", lazy="dynamic")

    def __repr__(self):
        return f"<Customer {self.name} - Biz #{self.business_id}>"

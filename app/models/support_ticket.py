from datetime import datetime
from app.extensions import db


class SupportTicket(db.Model):
    __tablename__ = "support_tickets"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), default="General", nullable=False)  # Technical, Billing, Feature, General
    priority = db.Column(db.String(20), default="Medium", nullable=False)   # Low, Medium, High, Urgent
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="Open", nullable=False, index=True)  # Open, In Progress, Resolved, Closed
    admin_response = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    author = db.relationship("User", foreign_keys=[created_by], backref="authored_tickets")

    def __repr__(self):
        return f"<SupportTicket #{self.id} - {self.subject} ({self.status})>"

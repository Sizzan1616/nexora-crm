from datetime import datetime
from app.extensions import db


class EmailCampaign(db.Model):
    __tablename__ = "email_campaigns"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(255), nullable=False)
    body_html = db.Column(db.Text, nullable=False)
    template_type = db.Column(db.String(50), default="custom", nullable=False)  # announcement, promotional, reminder, update, custom
    status = db.Column(db.String(30), default="draft", nullable=False)  # draft, queued, sending, completed, failed
    provider = db.Column(db.String(50), default="demo", nullable=False)  # demo, brevo, sendgrid, ses, smtp
    
    total_recipients = db.Column(db.Integer, default=0, nullable=False)
    sent_count = db.Column(db.Integer, default=0, nullable=False)
    failed_count = db.Column(db.Integer, default=0, nullable=False)
    opened_count = db.Column(db.Integer, default=0, nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    sent_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    logs = db.relationship("EmailLog", backref="campaign", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<EmailCampaign #{self.id} '{self.title}' ({self.status})>"


class EmailLog(db.Model):
    __tablename__ = "email_logs"

    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("email_campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    recipient_email = db.Column(db.String(180), nullable=False, index=True)
    recipient_name = db.Column(db.String(150), nullable=True)
    status = db.Column(db.String(30), default="queued", nullable=False)  # queued, sent, delivered, failed, skipped
    error_message = db.Column(db.Text, nullable=True)
    message_id = db.Column(db.String(150), nullable=True)
    sent_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationship to customer
    customer = db.relationship("Customer", backref=db.backref("email_logs", lazy="dynamic"))

    def __repr__(self):
        return f"<EmailLog #{self.id} {self.recipient_email} - {self.status}>"

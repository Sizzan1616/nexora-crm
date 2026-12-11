from datetime import datetime
from app.extensions import db


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    name = db.Column(db.String(150), nullable=False)
    company = db.Column(db.String(150), nullable=True)
    email = db.Column(db.String(180), nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    source = db.Column(db.String(50), default="Website", nullable=False)  # WhatsApp, Website, Referral, Cold Call, Exhibition, Other
    stage = db.Column(db.String(50), default="New", nullable=False, index=True)  # New, Contacted, Qualified, Proposal, Won, Lost
    deal_value = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)
    priority = db.Column(db.String(20), default="Medium", nullable=False)  # Low, Medium, High
    expected_close_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    followups = db.relationship("FollowUp", backref="lead", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Lead {self.name} - Stage: {self.stage}>"

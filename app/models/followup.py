from datetime import datetime
from app.extensions import db


class FollowUp(db.Model):
    __tablename__ = "followups"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id", ondelete="CASCADE"), nullable=True, index=True)
    lead_id = db.Column(db.Integer, db.ForeignKey("leads.id", ondelete="CASCADE"), nullable=True, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    due_at = db.Column(db.DateTime, nullable=False, index=True)
    priority = db.Column(db.String(20), default="Medium", nullable=False)  # Low, Medium, High
    status = db.Column(db.String(30), default="Pending", nullable=False)   # Pending, Completed, Cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    @property
    def is_overdue(self):
        return self.status == "Pending" and self.due_at < datetime.utcnow()

    def __repr__(self):
        return f"<FollowUp {self.title} - Due: {self.due_at}>"

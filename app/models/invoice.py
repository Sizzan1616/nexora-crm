from datetime import datetime, date
from app.extensions import db


class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    invoice_number = db.Column(db.String(50), nullable=False, index=True)
    issue_date = db.Column(db.Date, default=date.today, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    subtotal = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)
    tax_rate = db.Column(db.Numeric(5, 2), default=18.00, nullable=False)  # Configurable per business / invoice (e.g. 18% GST)
    tax_amount = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)
    total_amount = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)
    status = db.Column(db.String(30), default="Pending", nullable=False)  # Draft, Pending, Paid, Overdue, Cancelled
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    items = db.relationship("InvoiceItem", backref="invoice", cascade="all, delete-orphan", lazy="joined")

    @property
    def is_overdue(self):
        return self.status == "Pending" and self.due_date < date.today()

    def __repr__(self):
        return f"<Invoice #{self.invoice_number} - Total: {self.total_amount}>"


class InvoiceItem(db.Model):
    __tablename__ = "invoice_items"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    description = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Integer, default=1, nullable=False)
    unit_price = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)
    total = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)

    # Optional product relationship
    product = db.relationship("Product", foreign_keys=[product_id])

    def __repr__(self):
        return f"<InvoiceItem {self.description} x {self.quantity}>"

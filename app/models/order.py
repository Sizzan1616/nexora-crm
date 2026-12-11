from datetime import datetime
from app.extensions import db


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    business_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    order_number = db.Column(db.String(50), nullable=False, index=True)
    order_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    total_amount = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)
    payment_status = db.Column(db.String(30), default="Pending", nullable=False)  # Pending, Partially Paid, Paid
    order_status = db.Column(db.String(30), default="Processing", nullable=False) # Processing, Completed, Cancelled
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan", lazy="joined")

    def __repr__(self):
        return f"<Order #{self.order_number} - Total: {self.total_amount}>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    product_name = db.Column(db.String(180), nullable=False)
    quantity = db.Column(db.Integer, default=1, nullable=False)
    unit_price = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)
    subtotal = db.Column(db.Numeric(12, 2), default=0.00, nullable=False)

    # Optional product relationship
    product = db.relationship("Product", foreign_keys=[product_id])

    def __repr__(self):
        return f"<OrderItem {self.product_name} x {self.quantity}>"

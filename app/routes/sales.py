import uuid
from decimal import Decimal
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import db
from app.routes import client_required
from app.models.order import Order, OrderItem
from app.models.customer import Customer
from app.models.product import Product

sales_bp = Blueprint("sales", __name__, url_prefix="/client/sales")


@sales_bp.route("")
@client_required
def list_sales():
    status = request.args.get("order_status", "").strip()
    payment = request.args.get("payment_status", "").strip()
    search = request.args.get("search", "").strip()

    query = Order.query.filter_by(business_id=current_user.id)

    if status:
        query = query.filter_by(order_status=status)
    if payment:
        query = query.filter_by(payment_status=payment)
    if search:
        search_fmt = f"%{search}%"
        query = query.join(Customer).filter(
            db.or_(
                Order.order_number.ilike(search_fmt),
                Customer.name.ilike(search_fmt),
                Customer.company.ilike(search_fmt)
            )
        )

    orders = query.order_by(Order.order_date.desc()).all()
    customers = Customer.query.filter_by(business_id=current_user.id).order_by(Customer.name.asc()).all()
    products = Product.query.filter_by(business_id=current_user.id).order_by(Product.name.asc()).all()

    total_sales_val = sum([o.total_amount for o in orders] or [Decimal("0.00")])
    paid_sales_val = sum([o.total_amount for o in orders if o.payment_status == "Paid"] or [Decimal("0.00")])

    return render_template(
        "client/sales.html",
        orders=orders,
        customers=customers,
        products=products,
        status=status,
        payment=payment,
        search=search,
        total_sales_val=total_sales_val,
        paid_sales_val=paid_sales_val
    )


@sales_bp.route("/new", methods=["POST"])
@client_required
def create_order():
    customer_id = request.form.get("customer_id")
    order_date_str = request.form.get("order_date")
    payment_status = request.form.get("payment_status", "Pending")
    order_status = request.form.get("order_status", "Processing")
    notes = request.form.get("notes", "").strip()

    # Form arrays for line items
    product_ids = request.form.getlist("product_id[]")
    quantities = request.form.getlist("quantity[]")
    custom_names = request.form.getlist("custom_name[]")
    unit_prices = request.form.getlist("unit_price[]")

    if not customer_id:
        flash("Please select a customer for this order.", "danger")
        return redirect(url_for("sales.list_sales"))

    customer = Customer.query.filter_by(id=int(customer_id), business_id=current_user.id).first()
    if not customer:
        flash("Invalid customer specified.", "danger")
        return redirect(url_for("sales.list_sales"))

    order_date = datetime.utcnow()
    if order_date_str:
        try:
            order_date = datetime.strptime(order_date_str, "%Y-%m-%d")
        except ValueError:
            pass

    order_number = f"ORD-{datetime.utcnow().strftime('%y%m%d')}-{uuid.uuid4().hex[:4].upper()}"

    order = Order(
        business_id=current_user.id,
        customer_id=customer.id,
        order_number=order_number,
        order_date=order_date,
        total_amount=Decimal("0.00"),
        payment_status=payment_status,
        order_status=order_status,
        notes=notes if notes else None
    )
    db.session.add(order)
    db.session.flush()

    total_amount = Decimal("0.00")

    for i in range(len(product_ids)):
        p_id = int(product_ids[i]) if (i < len(product_ids) and product_ids[i].isdigit()) else None
        qty = int(quantities[i]) if (i < len(quantities) and quantities[i].isdigit() and int(quantities[i]) > 0) else 1
        
        prod_name = "Custom Item"
        price = Decimal("0.00")

        if p_id:
            prod = Product.query.filter_by(id=p_id, business_id=current_user.id).first()
            if prod:
                prod_name = prod.name
                price = prod.price
                # Adjust inventory
                if prod.stock_quantity >= qty:
                    prod.stock_quantity -= qty
        elif i < len(custom_names) and custom_names[i].strip():
            prod_name = custom_names[i].strip()

        if i < len(unit_prices) and unit_prices[i].strip():
            try:
                price = Decimal(unit_prices[i].strip())
            except Exception:
                pass

        subtotal = price * Decimal(qty)
        total_amount += subtotal

        item = OrderItem(
            order_id=order.id,
            product_id=p_id,
            product_name=prod_name,
            quantity=qty,
            unit_price=price,
            subtotal=subtotal
        )
        db.session.add(item)

    order.total_amount = total_amount
    db.session.commit()

    flash(f"Order #{order.order_number} created successfully for ₹{order.total_amount:,.2f}.", "success")
    return redirect(url_for("sales.list_sales"))


@sales_bp.route("/<int:id>/status", methods=["POST"])
@client_required
def update_status(id):
    order = Order.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    order_status = request.form.get("order_status")
    payment_status = request.form.get("payment_status")

    if order_status in ["Processing", "Completed", "Cancelled"]:
        order.order_status = order_status
    if payment_status in ["Pending", "Partially Paid", "Paid"]:
        order.payment_status = payment_status

    db.session.commit()
    flash(f"Order #{order.order_number} status updated.", "success")
    return redirect(url_for("sales.list_sales"))


@sales_bp.route("/<int:id>/delete", methods=["POST"])
@client_required
def delete_order(id):
    order = Order.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    num = order.order_number
    db.session.delete(order)
    db.session.commit()
    flash(f"Order #{num} deleted.", "success")
    return redirect(url_for("sales.list_sales"))

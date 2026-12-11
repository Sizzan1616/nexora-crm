import uuid
from decimal import Decimal
from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import db
from app.routes import client_required
from app.models.invoice import Invoice, InvoiceItem
from app.models.customer import Customer
from app.models.product import Product

invoices_bp = Blueprint("invoices", __name__, url_prefix="/client/invoices")


@invoices_bp.route("")
@client_required
def list_invoices():
    status = request.args.get("status", "").strip()
    search = request.args.get("search", "").strip()

    query = Invoice.query.filter_by(business_id=current_user.id)

    if status:
        if status == "Overdue":
            query = query.filter(Invoice.status == "Pending", Invoice.due_date < date.today())
        else:
            query = query.filter_by(status=status)

    if search:
        search_fmt = f"%{search}%"
        query = query.join(Customer).filter(
            db.or_(
                Invoice.invoice_number.ilike(search_fmt),
                Customer.name.ilike(search_fmt),
                Customer.company.ilike(search_fmt)
            )
        )

    invoices = query.order_by(Invoice.issue_date.desc()).all()
    customers = Customer.query.filter_by(business_id=current_user.id).order_by(Customer.name.asc()).all()
    products = Product.query.filter_by(business_id=current_user.id).order_by(Product.name.asc()).all()

    total_invoiced = sum([inv.total_amount for inv in invoices] or [Decimal("0.00")])
    pending_amount = sum([inv.total_amount for inv in invoices if inv.status == "Pending"] or [Decimal("0.00")])
    paid_amount = sum([inv.total_amount for inv in invoices if inv.status == "Paid"] or [Decimal("0.00")])

    return render_template(
        "client/invoices.html",
        invoices=invoices,
        customers=customers,
        products=products,
        status=status,
        search=search,
        total_invoiced=total_invoiced,
        pending_amount=pending_amount,
        paid_amount=paid_amount,
        today=date.today()
    )


@invoices_bp.route("/new", methods=["POST"])
@client_required
def create_invoice():
    customer_id = request.form.get("customer_id")
    issue_date_str = request.form.get("issue_date")
    due_date_str = request.form.get("due_date")
    tax_rate_str = request.form.get("tax_rate", "18.00")  # e.g. 18% standard GST
    status = request.form.get("status", "Pending")
    notes = request.form.get("notes", "").strip()

    descriptions = request.form.getlist("description[]")
    quantities = request.form.getlist("quantity[]")
    unit_prices = request.form.getlist("unit_price[]")
    product_ids = request.form.getlist("product_id[]")

    if not customer_id:
        flash("Customer selection is required.", "danger")
        return redirect(url_for("invoices.list_invoices"))

    customer = Customer.query.filter_by(id=int(customer_id), business_id=current_user.id).first()
    if not customer:
        flash("Invalid customer record.", "danger")
        return redirect(url_for("invoices.list_invoices"))

    try:
        issue_date = datetime.strptime(issue_date_str, "%Y-%m-%d").date() if issue_date_str else date.today()
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date() if due_date_str else (date.today() + timedelta(days=15))
        tax_rate = Decimal(tax_rate_str) if tax_rate_str else Decimal("18.00")
    except Exception:
        flash("Invalid date or tax rate format.", "danger")
        return redirect(url_for("invoices.list_invoices"))

    inv_number = f"INV-{datetime.utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:4].upper()}"

    invoice = Invoice(
        business_id=current_user.id,
        customer_id=customer.id,
        invoice_number=inv_number,
        issue_date=issue_date,
        due_date=due_date,
        subtotal=Decimal("0.00"),
        tax_rate=tax_rate,
        tax_amount=Decimal("0.00"),
        total_amount=Decimal("0.00"),
        status=status,
        notes=notes if notes else None
    )
    db.session.add(invoice)
    db.session.flush()

    subtotal = Decimal("0.00")

    for i in range(len(descriptions)):
        desc = descriptions[i].strip() if i < len(descriptions) else ""
        if not desc:
            continue

        qty = int(quantities[i]) if (i < len(quantities) and quantities[i].isdigit() and int(quantities[i]) > 0) else 1
        price = Decimal("0.00")
        if i < len(unit_prices) and unit_prices[i].strip():
            try:
                price = Decimal(unit_prices[i].strip())
            except Exception:
                pass

        p_id = int(product_ids[i]) if (i < len(product_ids) and product_ids[i].isdigit()) else None

        line_total = price * Decimal(qty)
        subtotal += line_total

        item = InvoiceItem(
            invoice_id=invoice.id,
            product_id=p_id,
            description=desc,
            quantity=qty,
            unit_price=price,
            total=line_total
        )
        db.session.add(item)

    tax_amount = (subtotal * tax_rate) / Decimal("100.00")
    total_amount = subtotal + tax_amount

    invoice.subtotal = subtotal
    invoice.tax_amount = tax_amount
    invoice.total_amount = total_amount

    db.session.commit()

    flash(f"Invoice #{invoice.invoice_number} generated for ₹{invoice.total_amount:,.2f}.", "success")
    return redirect(url_for("invoices.invoice_detail", id=invoice.id))


@invoices_bp.route("/<int:id>")
@client_required
def invoice_detail(id):
    invoice = Invoice.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    return render_template("client/invoice_detail.html", invoice=invoice)


@invoices_bp.route("/<int:id>/status", methods=["POST"])
@client_required
def update_status(id):
    invoice = Invoice.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    new_status = request.form.get("status")

    if new_status in ["Draft", "Pending", "Paid", "Cancelled"]:
        invoice.status = new_status
        db.session.commit()
        flash(f"Invoice status updated to '{new_status}'.", "success")

    return redirect(request.referrer or url_for("invoices.invoice_detail", id=invoice.id))


@invoices_bp.route("/<int:id>/delete", methods=["POST"])
@client_required
def delete_invoice(id):
    invoice = Invoice.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    inv_num = invoice.invoice_number
    db.session.delete(invoice)
    db.session.commit()
    flash(f"Invoice #{inv_num} removed.", "success")
    return redirect(url_for("invoices.list_invoices"))

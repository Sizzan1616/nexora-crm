import io
import csv
from decimal import Decimal
from datetime import datetime
from flask import Blueprint, render_template, Response, request
from flask_login import current_user
from app.extensions import db
from app.routes import client_required
from app.models.customer import Customer
from app.models.lead import Lead
from app.models.order import Order, OrderItem
from app.models.invoice import Invoice
from app.models.product import Product

reports_bp = Blueprint("reports", __name__, url_prefix="/client/reports")


@reports_bp.route("")
@client_required
def index():
    biz_id = current_user.id

    customers = Customer.query.filter_by(business_id=biz_id).all()
    leads = Lead.query.filter_by(business_id=biz_id).all()
    orders = Order.query.filter_by(business_id=biz_id).all()
    invoices = Invoice.query.filter_by(business_id=biz_id).all()
    products = Product.query.filter_by(business_id=biz_id).all()

    # Total counts
    total_customers = len(customers)
    total_leads = len(leads)
    won_leads = len([l for l in leads if l.stage == "Won"])
    conversion_rate = (won_leads / total_leads * 100) if total_leads > 0 else 0.0

    # Financial sums
    total_revenue = sum([o.total_amount for o in orders] or [Decimal("0.00")])
    total_invoiced = sum([i.total_amount for i in invoices] or [Decimal("0.00")])
    collected_invoices = sum([i.total_amount for i in invoices if i.status == "Paid"] or [Decimal("0.00")])
    pending_receivables = sum([i.total_amount for i in invoices if i.status == "Pending"] or [Decimal("0.00")])

    # Lead stage distribution
    stage_names = ["New", "Contacted", "Qualified", "Proposal", "Won", "Lost"]
    lead_distribution = {s: len([l for l in leads if l.stage == s]) for s in stage_names}

    # Top products by sales
    product_sales = {}
    for p in products:
        product_sales[p.name] = {"units": 0, "revenue": Decimal("0.00")}

    order_items = db.session.query(OrderItem).join(Order).filter(Order.business_id == biz_id).all()
    for item in order_items:
        p_name = item.product_name
        if p_name not in product_sales:
            product_sales[p_name] = {"units": 0, "revenue": Decimal("0.00")}
        product_sales[p_name]["units"] += item.quantity
        product_sales[p_name]["revenue"] += item.subtotal

    top_products = sorted(product_sales.items(), key=lambda x: x[1]["revenue"], reverse=True)[:5]

    return render_template(
        "client/reports.html",
        total_customers=total_customers,
        total_leads=total_leads,
        won_leads=won_leads,
        conversion_rate=round(conversion_rate, 1),
        total_revenue=total_revenue,
        total_invoiced=total_invoiced,
        collected_invoices=collected_invoices,
        pending_receivables=pending_receivables,
        lead_distribution=lead_distribution,
        top_products=top_products
    )


@reports_bp.route("/export/customers.csv")
@client_required
def export_customers_csv():
    customers = Customer.query.filter_by(business_id=current_user.id).order_by(Customer.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Name", "Email", "Phone", "Company", "Status", "Address", "Created Date"])

    for c in customers:
        writer.writerow([
            c.id,
            c.name,
            c.email or "",
            c.phone or "",
            c.company or "",
            c.status,
            (c.address or "").replace("\n", " "),
            c.created_at.strftime("%Y-%m-%d %H:%M")
        ])

    output.seek(0)
    filename = f"customers_export_{datetime.utcnow().strftime('%Y%m%d')}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

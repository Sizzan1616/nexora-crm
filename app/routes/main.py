from decimal import Decimal
from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.routes import client_required
from app.models.customer import Customer
from app.models.lead import Lead
from app.models.followup import FollowUp
from app.models.order import Order
from app.models.invoice import Invoice
from app.models.product import Product
from app.models.subscription_payment import SubscriptionPayment
from app.services.ai_service import AIService

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@main_bp.route("/client/dashboard")
@client_required
def dashboard():
    biz_id = current_user.id

    # Core Metrics - isolated strictly to current_user
    total_customers = Customer.query.filter_by(business_id=biz_id).count()
    
    leads_query = Lead.query.filter_by(business_id=biz_id)
    active_leads_count = leads_query.filter(Lead.stage.notin_(["Won", "Lost"])).count()
    won_leads_count = leads_query.filter_by(stage="Won").count()
    
    # Revenue summaries
    orders = Order.query.filter_by(business_id=biz_id).all()
    total_revenue = sum([o.total_amount for o in orders] or [Decimal("0.00")])
    
    # Pending follow-ups & Overdue
    all_followups = FollowUp.query.filter_by(business_id=biz_id).all()
    pending_followups = [f for f in all_followups if f.status == "Pending"]
    overdue_followups = [f for f in pending_followups if f.is_overdue]

    # Pipeline summary by stage
    stages = ["New", "Contacted", "Qualified", "Proposal", "Won", "Lost"]
    pipeline_counts = {}
    pipeline_values = {}
    for stg in stages:
        stg_leads = Lead.query.filter_by(business_id=biz_id, stage=stg).all()
        pipeline_counts[stg] = len(stg_leads)
        pipeline_values[stg] = float(sum([l.deal_value for l in stg_leads] or [Decimal("0.00")]))

    # Recent customers (last 5)
    recent_customers = Customer.query.filter_by(business_id=biz_id).order_by(Customer.created_at.desc()).limit(5).all()

    # Upcoming follow-up tasks (next 5 pending)
    upcoming_tasks = FollowUp.query.filter_by(business_id=biz_id, status="Pending").order_by(FollowUp.due_at.asc()).limit(5).all()

    # Recent orders
    recent_orders = Order.query.filter_by(business_id=biz_id).order_by(Order.order_date.desc()).limit(5).all()

    # Low stock alerts
    low_stock_products = [p for p in Product.query.filter_by(business_id=biz_id).all() if p.is_low_stock]

    # Monthly revenue for chart (last 6 months)
    today = datetime.utcnow()
    month_labels = []
    month_data = []
    for i in range(5, -1, -1):
        target_month_date = today - timedelta(days=i * 30)
        label = target_month_date.strftime("%b %Y")
        month_labels.append(label)
        
        # calculate orders in this month
        y = target_month_date.year
        m = target_month_date.month
        month_sum = sum([
            o.total_amount for o in orders
            if o.order_date.year == y and o.order_date.month == m
        ] or [Decimal("0.00")])
        month_data.append(float(month_sum))

    return render_template(
        "client/dashboard.html",
        total_customers=total_customers,
        active_leads_count=active_leads_count,
        won_leads_count=won_leads_count,
        total_revenue=float(total_revenue),
        pending_followups_count=len(pending_followups),
        overdue_followups_count=len(overdue_followups),
        pipeline_counts=pipeline_counts,
        pipeline_values=pipeline_values,
        recent_customers=recent_customers,
        upcoming_tasks=upcoming_tasks,
        recent_orders=recent_orders,
        low_stock_products=low_stock_products,
        month_labels=month_labels,
        month_data=month_data
    )


@main_bp.route("/client/ai-assistant", methods=["GET", "POST"])
@client_required
def ai_assistant():
    if request.method == "POST":
        data = request.get_json() or {}
        user_msg = data.get("message", "").strip()
        if not user_msg:
            return jsonify({"error": "Message is required"}), 400

        result = AIService.get_assistant_response(user_msg, current_user)
        return jsonify(result)

    return render_template("client/ai_assistant.html")


@main_bp.route("/client/email-generator", methods=["GET", "POST"])
@client_required
def email_generator():
    biz_id = current_user.id
    if request.method == "POST":
        data = request.get_json() or {}
        email_type = data.get("email_type", "quotation_followup")
        tone = data.get("tone", "professional")
        cust_id = data.get("customer_id")
        
        customer_name = ""
        company_name = ""
        cust_phone = ""
        cust_email = ""

        if cust_id:
            cust = Customer.query.filter_by(id=int(cust_id), business_id=biz_id).first()
            if cust:
                customer_name = cust.name
                company_name = cust.company or ""
                cust_phone = cust.phone or ""
                cust_email = cust.email or ""

        if not customer_name and data.get("custom_customer_name"):
            customer_name = data.get("custom_customer_name").strip()
        if not company_name and data.get("custom_company_name"):
            company_name = data.get("custom_company_name").strip()

        extra_context = {
            "deal_name": data.get("deal_name", ""),
            "deal_value": data.get("deal_value", ""),
            "invoice_number": data.get("invoice_number", ""),
            "invoice_amount": data.get("invoice_amount", ""),
            "due_date": data.get("due_date", ""),
            "custom_instructions": data.get("custom_instructions", "")
        }

        generated = AIService.generate_email(
            email_type=email_type,
            customer_name=customer_name,
            company_name=company_name,
            business_user=current_user,
            tone=tone,
            extra_context=extra_context
        )
        generated["recipient_email"] = cust_email
        generated["recipient_phone"] = cust_phone
        return jsonify(generated)

    # GET request - pass customers, leads, invoices for context linkage
    customers = Customer.query.filter_by(business_id=biz_id).order_by(Customer.name.asc()).all()
    leads = Lead.query.filter_by(business_id=biz_id).filter(Lead.stage.notin_(["Won", "Lost"])).all()
    invoices = Invoice.query.filter_by(business_id=biz_id, status="Pending").all()

    prefill_customer_id = request.args.get("customer_id", type=int)
    prefill_type = request.args.get("type", "quotation_followup")
    prefill_invoice_id = request.args.get("invoice_id", type=int)

    return render_template(
        "client/email_generator.html",
        customers=customers,
        leads=leads,
        invoices=invoices,
        prefill_customer_id=prefill_customer_id,
        prefill_type=prefill_type,
        prefill_invoice_id=prefill_invoice_id
    )


@main_bp.route("/client/profile", methods=["GET", "POST"])
@client_required
def profile():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        business_name = request.form.get("business_name", "").strip()
        phone = request.form.get("phone", "").strip()
        gst_number = request.form.get("gst_number", "").strip().upper()
        business_address = request.form.get("business_address", "").strip()
        new_password = request.form.get("new_password", "").strip()

        if not full_name or not business_name:
            flash("Full Name and Business Name are required.", "danger")
            return redirect(url_for("main.profile"))

        current_user.full_name = full_name
        current_user.business_name = business_name
        current_user.phone = phone
        current_user.gst_number = gst_number
        current_user.business_address = business_address

        if new_password:
            if len(new_password) < 6:
                flash("New password must be at least 6 characters.", "danger")
                return redirect(url_for("main.profile"))
            current_user.set_password(new_password)

        db.session.commit()
        flash("Profile and business details updated successfully.", "success")
        return redirect(url_for("main.profile"))

    return render_template("client/profile.html")


# Retain legacy routes for direct subscription handling without redirect
@main_bp.route("/client/subscription", methods=["GET"])
@client_required
def subscription():
    biz_id = current_user.id
    customer_count = Customer.query.filter_by(business_id=biz_id).count()
    invoice_count = Invoice.query.filter_by(business_id=biz_id).count()
    plan_info = current_user.plan_details
    days_left = current_user.days_until_expiry if current_user.days_until_expiry is not None else 30
    payments = SubscriptionPayment.query.filter_by(user_id=biz_id).order_by(SubscriptionPayment.created_at.desc()).limit(15).all()

    from app.services.subscription_service import PLANS
    return render_template(
        "client/subscription.html",
        plans=PLANS,
        current_plan=current_user.plan.lower(),
        customer_count=customer_count,
        invoice_count=invoice_count,
        plan_info=plan_info,
        days_left=days_left,
        payments=payments
    )


@main_bp.route("/client/subscription/change-plan", methods=["POST"])
@client_required
def change_plan():
    from app.services.subscription_service import PLANS
    new_plan = request.form.get("plan", "growth").lower()
    cycle = request.form.get("cycle", "monthly").lower()

    if new_plan in PLANS:
        current_user.plan = new_plan
        current_user.plan_billing_cycle = cycle
        current_user.subscription_status = "active"
        current_user.max_customers = PLANS[new_plan]["customer_limit"]
        current_user.max_invoices = PLANS[new_plan]["invoice_limit"]
        current_user.subscription_end_date = datetime.utcnow() + timedelta(days=365 if cycle == "yearly" else 30)

        db.session.commit()
        flash(f"🎉 Workspace upgraded to the {PLANS[new_plan]['name']} plan.", "success")
    else:
        flash("Invalid subscription plan selection.", "danger")

    return redirect(url_for("main.subscription"))

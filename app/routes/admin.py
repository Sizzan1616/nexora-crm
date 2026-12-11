import io
import csv
from decimal import Decimal
from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, Response, abort, jsonify
from flask_login import current_user
from app.extensions import db
from app.routes import admin_required
from app.models.user import User
from app.models.customer import Customer
from app.models.lead import Lead
from app.models.order import Order
from app.models.invoice import Invoice
from app.models.support_ticket import SupportTicket
from app.models.email_campaign import EmailCampaign, EmailLog
from app.models.subscription_payment import SubscriptionPayment, ActivityLog
from app.services.subscription_service import SubscriptionService, PLANS

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    total_users = User.query.filter_by(role="client").count()
    active_users = User.query.filter_by(role="client", is_active=True).count()
    suspended_users = User.query.filter_by(role="client", is_active=False).count()
    total_customers = Customer.query.count()
    total_leads = Lead.query.count()
    open_tickets = SupportTicket.query.filter(SupportTicket.status.in_(["Open", "In Progress"])).count()

    # Payments & Revenue
    total_orders = Order.query.count()
    platform_revenue = sum([o.total_amount for o in Order.query.all()] or [Decimal("0.00")])
    
    payments = SubscriptionPayment.query.filter_by(status="captured").all()
    subscription_revenue = sum([p.amount for p in payments] or [Decimal("0.00")])

    # Campaigns statistics
    total_campaigns = EmailCampaign.query.count()
    total_emails_sent = sum(c.sent_count for c in EmailCampaign.query.all())

    # Plan distribution
    plan_counts = {
        "free": User.query.filter_by(role="client", plan="free").count(),
        "starter": User.query.filter_by(role="client", plan="starter").count(),
        "growth": User.query.filter_by(role="client", plan="growth").count(),
        "business": User.query.filter_by(role="client", plan="business").count() + User.query.filter_by(role="client", plan="enterprise").count(),
    }

    recent_users = User.query.filter_by(role="client").order_by(User.created_at.desc()).limit(6).all()
    recent_tickets = SupportTicket.query.order_by(SupportTicket.created_at.desc()).limit(5).all()
    recent_payments = SubscriptionPayment.query.order_by(SubscriptionPayment.created_at.desc()).limit(6).all()
    recent_activities = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(8).all()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        active_users=active_users,
        suspended_users=suspended_users,
        total_customers=total_customers,
        total_leads=total_leads,
        open_tickets=open_tickets,
        total_orders=total_orders,
        platform_revenue=platform_revenue,
        subscription_revenue=subscription_revenue,
        total_campaigns=total_campaigns,
        total_emails_sent=total_emails_sent,
        plan_counts=plan_counts,
        recent_users=recent_users,
        recent_tickets=recent_tickets,
        recent_payments=recent_payments,
        recent_activities=recent_activities
    )


@admin_bp.route("/users")
@admin_required
def users():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    plan_filter = request.args.get("plan", "").strip().lower()

    query = User.query.filter(User.role.in_(["client", "admin"]))

    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            db.or_(
                User.full_name.ilike(search_fmt),
                User.business_name.ilike(search_fmt),
                User.email.ilike(search_fmt),
                User.phone.ilike(search_fmt)
            )
        )

    if status == "active":
        query = query.filter_by(is_active=True)
    elif status == "suspended":
        query = query.filter_by(is_active=False)

    if plan_filter:
        query = query.filter_by(plan=plan_filter)

    users_list = query.order_by(User.created_at.desc()).all()

    return render_template(
        "admin/users.html",
        users=users_list,
        search=search,
        status=status,
        plan_filter=plan_filter
    )


@admin_bp.route("/users/<int:id>/toggle-status", methods=["POST"])
@admin_required
def toggle_user_status(id):
    user = db.session.get(User, id)
    if not user:
        abort(404)
    if user.id == current_user.id:
        flash("You cannot suspend your own administrative account.", "danger")
        return redirect(url_for("admin.users"))

    user.is_active = not user.is_active
    db.session.commit()
    status_label = "activated" if user.is_active else "suspended"
    flash(f"Account for '{user.business_name}' has been {status_label}.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:id>/update-plan", methods=["POST"])
@admin_required
def update_user_plan(id):
    user = db.session.get(User, id)
    if not user:
        abort(404)

    new_plan = request.form.get("plan", "growth").lower()
    if new_plan in PLANS:
        user.plan = new_plan
        user.max_customers = PLANS[new_plan]["customer_limit"]
        user.max_invoices = PLANS[new_plan]["invoice_limit"]
        user.subscription_status = "active"
        user.subscription_end_date = datetime.utcnow() + timedelta(days=365)
        db.session.commit()
        flash(f"Updated '{user.business_name}' plan to {PLANS[new_plan]['name']}.", "success")
    else:
        flash("Invalid plan selection.", "danger")

    return redirect(url_for("admin.users"))


@admin_bp.route("/subscriptions")
@admin_required
def subscriptions():
    payments = SubscriptionPayment.query.order_by(SubscriptionPayment.created_at.desc()).all()
    total_revenue = sum(p.amount for p in payments if p.status == "captured")
    plans = PLANS
    return render_template("admin/subscriptions.html", payments=payments, total_revenue=total_revenue, plans=plans)


@admin_bp.route("/campaigns")
@admin_required
def campaigns():
    all_campaigns = EmailCampaign.query.order_by(EmailCampaign.created_at.desc()).all()
    return render_template("admin/campaigns.html", campaigns=all_campaigns)


@admin_bp.route("/activity-logs")
@admin_required
def activity_logs():
    logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(200).all()
    return render_template("admin/activity_logs.html", logs=logs)


@admin_bp.route("/customers")
@admin_required
def customers():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()

    query = Customer.query

    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            db.or_(
                Customer.name.ilike(search_fmt),
                Customer.company.ilike(search_fmt),
                Customer.email.ilike(search_fmt),
                Customer.phone.ilike(search_fmt)
            )
        )

    if status:
        query = query.filter_by(status=status)

    customers_list = query.order_by(Customer.created_at.desc()).limit(250).all()

    return render_template(
        "admin/customers.html",
        customers=customers_list,
        search=search,
        status=status
    )


@admin_bp.route("/reports")
@admin_required
def reports():
    total_tenants = User.query.filter_by(role="client").count()
    active_tenants = User.query.filter_by(role="client", is_active=True).count()
    total_customers = Customer.query.count()
    total_leads = Lead.query.count()
    total_orders = Order.query.count()
    total_invoices = Invoice.query.count()
    gross_volume = sum([o.total_amount for o in Order.query.all()] or [Decimal("0.00")])
    total_inv_val = sum([i.total_amount for i in Invoice.query.all()] or [Decimal("0.00")])

    top_biz_raw = User.query.filter_by(role="client").all()
    top_businesses = [(u, u.customers.count()) for u in top_biz_raw]
    top_businesses.sort(key=lambda x: x[1], reverse=True)

    return render_template(
        "admin/reports.html",
        total_biz=total_tenants,
        total_tenants=total_tenants,
        active_tenants=active_tenants,
        total_cust=total_customers,
        total_customers=total_customers,
        total_leads=total_leads,
        total_orders=total_orders,
        total_ord=total_orders,
        total_invoices=total_invoices,
        total_inv=total_inv_val,
        gross_volume=gross_volume,
        total_rev=gross_volume,
        top_businesses=top_businesses[:10]
    )


@admin_bp.route("/reports/export-users-csv")
@admin_required
def export_users_csv():
    return export_tenants()


@admin_bp.route("/reports/export-tenants")
@admin_required
def export_tenants():
    users_list = User.query.filter_by(role="client").order_by(User.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Business Name", "Owner Name", "Email", "Phone", "Plan", "Status", "Created At"])

    for u in users_list:
        writer.writerow([
            u.id,
            u.business_name,
            u.full_name,
            u.email,
            u.phone or "",
            u.plan,
            "Active" if u.is_active else "Suspended",
            u.created_at.strftime("%Y-%m-%d %H:%M:%S")
        ])

    output.seek(0)
    filename = f"crm_registered_businesses_{datetime.utcnow().strftime('%Y%m%d')}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@admin_bp.route("/support-tickets")
@admin_required
def support_tickets():
    status = request.args.get("status", "").strip()
    priority = request.args.get("priority", "").strip()

    query = SupportTicket.query

    if status:
        query = query.filter_by(status=status)
    if priority:
        query = query.filter_by(priority=priority)

    tickets = query.order_by(SupportTicket.created_at.desc()).all()

    return render_template(
        "admin/support_tickets.html",
        tickets=tickets,
        status=status,
        priority=priority
    )


@admin_bp.route("/support-tickets/<int:id>/respond", methods=["POST"])
@admin_required
def respond_ticket(id):
    ticket = db.session.get(SupportTicket, id)
    if not ticket:
        abort(404)
    new_status = request.form.get("status")
    new_priority = request.form.get("priority")
    admin_response = request.form.get("admin_response", "").strip()

    if new_status in ["Open", "In Progress", "Resolved", "Closed"]:
        ticket.status = new_status
    if new_priority in ["Low", "Medium", "High", "Urgent"]:
        ticket.priority = new_priority
    if admin_response:
        ticket.admin_response = admin_response

    db.session.commit()
    flash(f"Support Ticket #{ticket.id} updated successfully.", "success")
    return redirect(url_for("admin.support_tickets"))


@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        new_password = request.form.get("new_password", "").strip()

        if full_name:
            current_user.full_name = full_name
        if new_password:
            if len(new_password) < 6:
                flash("Password must be at least 6 characters.", "danger")
                return redirect(url_for("admin.settings"))
            current_user.set_password(new_password)

        db.session.commit()
        flash("Admin settings and credentials updated successfully.", "success")
        return redirect(url_for("admin.settings"))

    return render_template("admin/settings.html")

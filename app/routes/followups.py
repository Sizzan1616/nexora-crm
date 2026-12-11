from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import db
from app.routes import client_required
from app.models.followup import FollowUp
from app.models.customer import Customer
from app.models.lead import Lead

followups_bp = Blueprint("followups", __name__, url_prefix="/client/followups")


@followups_bp.route("")
@client_required
def list_followups():
    status_filter = request.args.get("status", "Pending")  # Pending, Completed, All, Overdue
    priority_filter = request.args.get("priority", "").strip()

    query = FollowUp.query.filter_by(business_id=current_user.id)

    if status_filter == "Pending":
        query = query.filter_by(status="Pending")
    elif status_filter == "Completed":
        query = query.filter_by(status="Completed")
    elif status_filter == "Overdue":
        query = query.filter(FollowUp.status == "Pending", FollowUp.due_at < datetime.utcnow())

    if priority_filter and priority_filter in ["Low", "Medium", "High"]:
        query = query.filter_by(priority=priority_filter)

    followups = query.order_by(FollowUp.due_at.asc()).all()

    # Dropdown choices
    customers = Customer.query.filter_by(business_id=current_user.id).order_by(Customer.name.asc()).all()
    leads = Lead.query.filter_by(business_id=current_user.id).order_by(Lead.name.asc()).all()

    # Counts for quick filter pills
    all_f = FollowUp.query.filter_by(business_id=current_user.id).all()
    pending_count = len([f for f in all_f if f.status == "Pending"])
    completed_count = len([f for f in all_f if f.status == "Completed"])
    overdue_count = len([f for f in all_f if f.is_overdue])

    return render_template(
        "client/followups.html",
        followups=followups,
        customers=customers,
        leads=leads,
        status_filter=status_filter,
        priority_filter=priority_filter,
        pending_count=pending_count,
        completed_count=completed_count,
        overdue_count=overdue_count
    )


@followups_bp.route("/new", methods=["POST"])
@client_required
def create_followup():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    due_at_str = request.form.get("due_at", "").strip()
    priority = request.form.get("priority", "Medium")
    customer_id = request.form.get("customer_id", "").strip()
    lead_id = request.form.get("lead_id", "").strip()

    if not title or not due_at_str:
        flash("Task title and scheduled due date/time are required.", "danger")
        return redirect(url_for("followups.list_followups"))

    try:
        # Handles HTML datetime-local format: YYYY-MM-DDTHH:MM
        due_at = datetime.strptime(due_at_str, "%Y-%m-%dT%H:%M")
    except ValueError:
        try:
            due_at = datetime.strptime(due_at_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            flash("Invalid date and time format.", "danger")
            return redirect(url_for("followups.list_followups"))

    cust_id = int(customer_id) if customer_id and customer_id.isdigit() else None
    if cust_id:
        cust = Customer.query.filter_by(id=cust_id, business_id=current_user.id).first()
        if not cust:
            cust_id = None

    l_id = int(lead_id) if lead_id and lead_id.isdigit() else None
    if l_id:
        l = Lead.query.filter_by(id=l_id, business_id=current_user.id).first()
        if not l:
            l_id = None

    followup = FollowUp(
        business_id=current_user.id,
        customer_id=cust_id,
        lead_id=l_id,
        title=title,
        description=description if description else None,
        due_at=due_at,
        priority=priority,
        status="Pending"
    )
    db.session.add(followup)
    db.session.commit()

    flash(f"Follow-up task '{followup.title}' scheduled for {due_at.strftime('%d %b, %I:%M %p')}.", "success")
    return redirect(url_for("followups.list_followups"))


@followups_bp.route("/<int:id>/toggle", methods=["POST"])
@client_required
def toggle_status(id):
    followup = FollowUp.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    if followup.status == "Pending":
        followup.status = "Completed"
        flash(f"Task '{followup.title}' marked as completed! 🎉", "success")
    else:
        followup.status = "Pending"
        flash(f"Task '{followup.title}' reopened.", "info")

    db.session.commit()
    return redirect(request.referrer or url_for("followups.list_followups"))


@followups_bp.route("/<int:id>/delete", methods=["POST"])
@client_required
def delete_followup(id):
    followup = FollowUp.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    db.session.delete(followup)
    db.session.commit()
    flash("Follow-up task deleted.", "success")
    return redirect(url_for("followups.list_followups"))

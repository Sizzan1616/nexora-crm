from decimal import Decimal
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import current_user
from app.extensions import db
from app.routes import client_required
from app.models.lead import Lead
from app.models.customer import Customer

leads_bp = Blueprint("leads", __name__, url_prefix="/client/leads")

STAGES = ["New", "Contacted", "Qualified", "Proposal", "Won", "Lost"]


@leads_bp.route("")
@client_required
def list_leads():
    view_mode = request.args.get("view", "kanban")  # kanban or list
    search = request.args.get("search", "").strip()
    priority = request.args.get("priority", "").strip()
    stage_filter = request.args.get("stage", "").strip()

    query = Lead.query.filter_by(business_id=current_user.id)

    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            db.or_(
                Lead.name.ilike(search_fmt),
                Lead.company.ilike(search_fmt),
                Lead.email.ilike(search_fmt),
                Lead.phone.ilike(search_fmt)
            )
        )

    if priority:
        query = query.filter_by(priority=priority)

    if stage_filter:
        query = query.filter_by(stage=stage_filter)

    leads = query.order_by(Lead.created_at.desc()).all()

    # Group into kanban columns
    kanban_columns = {stage: [] for stage in STAGES}
    for lead in leads:
        if lead.stage in kanban_columns:
            kanban_columns[lead.stage].append(lead)
        else:
            kanban_columns["New"].append(lead)

    # Customers for dropdown
    customers = Customer.query.filter_by(business_id=current_user.id).order_by(Customer.name.asc()).all()

    return render_template(
        "client/leads.html",
        leads=leads,
        kanban_columns=kanban_columns,
        stages=STAGES,
        view_mode=view_mode,
        search=search,
        priority=priority,
        stage_filter=stage_filter,
        customers=customers
    )


@leads_bp.route("/new", methods=["POST"])
@client_required
def create_lead():
    name = request.form.get("name", "").strip()
    company = request.form.get("company", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    source = request.form.get("source", "Website")
    stage = request.form.get("stage", "New")
    priority = request.form.get("priority", "Medium")
    deal_value_str = request.form.get("deal_value", "0.00").strip()
    expected_close_date_str = request.form.get("expected_close_date", "").strip()
    customer_id = request.form.get("customer_id", "").strip()
    notes = request.form.get("notes", "").strip()

    if not name:
        flash("Lead contact or opportunity name is required.", "danger")
        return redirect(url_for("leads.list_leads"))

    try:
        deal_value = Decimal(deal_value_str) if deal_value_str else Decimal("0.00")
    except Exception:
        deal_value = Decimal("0.00")

    expected_close_date = None
    if expected_close_date_str:
        try:
            expected_close_date = datetime.strptime(expected_close_date_str, "%Y-%m-%d").date()
        except ValueError:
            pass

    cust_id = int(customer_id) if customer_id and customer_id.isdigit() else None
    if cust_id:
        # Validate customer belongs to this business
        cust = Customer.query.filter_by(id=cust_id, business_id=current_user.id).first()
        if not cust:
            cust_id = None

    lead = Lead(
        business_id=current_user.id,
        customer_id=cust_id,
        name=name,
        company=company if company else None,
        email=email if email else None,
        phone=phone if phone else None,
        source=source,
        stage=stage if stage in STAGES else "New",
        priority=priority,
        deal_value=deal_value,
        expected_close_date=expected_close_date,
        notes=notes if notes else None
    )
    db.session.add(lead)
    db.session.commit()

    flash(f"Opportunity '{lead.name}' added to {lead.stage} pipeline.", "success")
    return redirect(url_for("leads.list_leads"))


@leads_bp.route("/<int:id>/update-stage", methods=["POST"])
@client_required
def update_stage(id):
    lead = Lead.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    
    # Check if JSON or Form
    if request.is_json:
        data = request.get_json()
        new_stage = data.get("stage")
    else:
        new_stage = request.form.get("stage")

    if new_stage in STAGES:
        lead.stage = new_stage
        db.session.commit()
        if request.is_json:
            return jsonify({"success": True, "lead_id": lead.id, "stage": lead.stage})
        flash(f"Lead moved to '{lead.stage}'.", "success")
    else:
        if request.is_json:
            return jsonify({"success": False, "error": "Invalid stage"}), 400
        flash("Invalid pipeline stage selected.", "danger")

    return redirect(url_for("leads.list_leads"))


@leads_bp.route("/<int:id>/edit", methods=["POST"])
@client_required
def edit_lead(id):
    lead = Lead.query.filter_by(id=id, business_id=current_user.id).first_or_404()

    name = request.form.get("name", "").strip()
    company = request.form.get("company", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    source = request.form.get("source", "Website")
    stage = request.form.get("stage", "New")
    priority = request.form.get("priority", "Medium")
    deal_value_str = request.form.get("deal_value", "0.00").strip()
    expected_close_date_str = request.form.get("expected_close_date", "").strip()
    customer_id = request.form.get("customer_id", "").strip()
    notes = request.form.get("notes", "").strip()

    if not name:
        flash("Lead name is required.", "danger")
        return redirect(url_for("leads.list_leads"))

    try:
        deal_value = Decimal(deal_value_str) if deal_value_str else Decimal("0.00")
    except Exception:
        deal_value = Decimal("0.00")

    expected_close_date = None
    if expected_close_date_str:
        try:
            expected_close_date = datetime.strptime(expected_close_date_str, "%Y-%m-%d").date()
        except ValueError:
            pass

    cust_id = int(customer_id) if customer_id and customer_id.isdigit() else None
    if cust_id:
        cust = Customer.query.filter_by(id=cust_id, business_id=current_user.id).first()
        if not cust:
            cust_id = None

    lead.name = name
    lead.company = company if company else None
    lead.email = email if email else None
    lead.phone = phone if phone else None
    lead.source = source
    if stage in STAGES:
        lead.stage = stage
    lead.priority = priority
    lead.deal_value = deal_value
    lead.expected_close_date = expected_close_date
    lead.customer_id = cust_id
    lead.notes = notes if notes else None

    db.session.commit()
    flash(f"Opportunity '{lead.name}' updated successfully.", "success")
    return redirect(url_for("leads.list_leads"))


@leads_bp.route("/<int:id>/delete", methods=["POST"])
@client_required
def delete_lead(id):
    lead = Lead.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    lead_name = lead.name
    db.session.delete(lead)
    db.session.commit()
    flash(f"Opportunity '{lead_name}' deleted.", "success")
    return redirect(url_for("leads.list_leads"))

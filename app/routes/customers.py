from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.routes import client_required
from app.models.customer import Customer
from app.models.lead import Lead
from app.models.followup import FollowUp
from app.models.order import Order
from app.models.invoice import Invoice

customers_bp = Blueprint("customers", __name__, url_prefix="/client/customers")


@customers_bp.route("")
@client_required
def list_customers():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()

    query = Customer.query.filter_by(business_id=current_user.id)

    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            db.or_(
                Customer.name.ilike(search_fmt),
                Customer.email.ilike(search_fmt),
                Customer.company.ilike(search_fmt),
                Customer.phone.ilike(search_fmt)
            )
        )

    if status and status in ["Active", "Lead", "Inactive"]:
        query = query.filter_by(status=status)

    pagination = query.order_by(Customer.created_at.desc()).paginate(page=page, per_page=10, error_out=False)

    return render_template(
        "client/customers.html",
        customers=pagination.items,
        pagination=pagination,
        search=search,
        status=status
    )


@customers_bp.route("/new", methods=["GET", "POST"])
@client_required
def create_customer():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        company = request.form.get("company", "").strip()
        address = request.form.get("address", "").strip()
        status = request.form.get("status", "Active")
        notes = request.form.get("notes", "").strip()

        if not name:
            flash("Customer or Contact name is required.", "danger")
            return render_template("client/customer_form.html", customer=None)

        customer = Customer(
            business_id=current_user.id,
            name=name,
            email=email if email else None,
            phone=phone if phone else None,
            company=company if company else None,
            address=address if address else None,
            status=status,
            notes=notes if notes else None
        )
        db.session.add(customer)
        db.session.commit()

        flash(f"Customer '{customer.name}' created successfully.", "success")
        return redirect(url_for("customers.customer_detail", id=customer.id))

    return render_template("client/customer_form.html", customer=None)


@customers_bp.route("/<int:id>")
@client_required
def customer_detail(id):
    customer = Customer.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    
    # Associated records
    leads = Lead.query.filter_by(customer_id=customer.id, business_id=current_user.id).order_by(Lead.created_at.desc()).all()
    followups = FollowUp.query.filter_by(customer_id=customer.id, business_id=current_user.id).order_by(FollowUp.due_at.asc()).all()
    orders = Order.query.filter_by(customer_id=customer.id, business_id=current_user.id).order_by(Order.order_date.desc()).all()
    invoices = Invoice.query.filter_by(customer_id=customer.id, business_id=current_user.id).order_by(Invoice.issue_date.desc()).all()

    return render_template(
        "client/customer_detail.html",
        customer=customer,
        leads=leads,
        followups=followups,
        orders=orders,
        invoices=invoices
    )


@customers_bp.route("/<int:id>/edit", methods=["GET", "POST"])
@client_required
def edit_customer(id):
    customer = Customer.query.filter_by(id=id, business_id=current_user.id).first_or_404()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        company = request.form.get("company", "").strip()
        address = request.form.get("address", "").strip()
        status = request.form.get("status", "Active")
        notes = request.form.get("notes", "").strip()

        if not name:
            flash("Customer or Contact name is required.", "danger")
            return render_template("client/customer_form.html", customer=customer)

        customer.name = name
        customer.email = email if email else None
        customer.phone = phone if phone else None
        customer.company = company if company else None
        customer.address = address if address else None
        customer.status = status
        customer.notes = notes if notes else None

        db.session.commit()
        flash(f"Customer '{customer.name}' updated successfully.", "success")
        return redirect(url_for("customers.customer_detail", id=customer.id))

    return render_template("client/customer_form.html", customer=customer)


@customers_bp.route("/<int:id>/delete", methods=["POST"])
@client_required
def delete_customer(id):
    customer = Customer.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    cust_name = customer.name
    db.session.delete(customer)
    db.session.commit()
    flash(f"Customer '{cust_name}' and all associated records have been removed.", "success")
    return redirect(url_for("customers.list_customers"))

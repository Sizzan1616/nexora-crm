from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import db
from app.routes import client_required
from app.models.support_ticket import SupportTicket

support_bp = Blueprint("support", __name__, url_prefix="/client/support")


@support_bp.route("", methods=["GET", "POST"])
@client_required
def index():
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        category = request.form.get("category", "General")
        priority = request.form.get("priority", "Medium")
        description = request.form.get("description", "").strip()

        if not subject or not description:
            flash("Subject and description are required to submit a ticket.", "danger")
            return redirect(url_for("support.index"))

        ticket = SupportTicket(
            business_id=current_user.id,
            created_by=current_user.id,
            subject=subject,
            category=category,
            priority=priority,
            description=description,
            status="Open"
        )
        db.session.add(ticket)
        db.session.commit()

        flash(f"Support ticket #{ticket.id} submitted. Our platform support team will respond shortly.", "success")
        return redirect(url_for("support.index"))

    tickets = SupportTicket.query.filter_by(business_id=current_user.id).order_by(SupportTicket.created_at.desc()).all()
    return render_template("client/support.html", tickets=tickets)


@support_bp.route("/<int:id>")
@client_required
def view_ticket(id):
    ticket = SupportTicket.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    return render_template("client/support.html", single_ticket=ticket, tickets=[ticket])

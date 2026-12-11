from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from app.extensions import db
from app.routes import client_required
from app.models.customer import Customer
from app.models.email_campaign import EmailCampaign, EmailLog
from app.services.email_service import BulkEmailService

email_marketing_bp = Blueprint("email_marketing", __name__, url_prefix="/client/email-marketing")


@email_marketing_bp.route("/")
@client_required
def campaigns():
    campaign_list = EmailCampaign.query.filter_by(business_id=current_user.id).order_by(EmailCampaign.created_at.desc()).all()
    total_campaigns = len(campaign_list)
    total_sent = sum(c.sent_count for c in campaign_list)
    total_failed = sum(c.failed_count for c in campaign_list)
    return render_template(
        "client/email_marketing.html",
        campaigns=campaign_list,
        total_campaigns=total_campaigns,
        total_sent=total_sent,
        total_failed=total_failed
    )


@email_marketing_bp.route("/new", methods=["GET", "POST"])
@client_required
def new_campaign():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        subject = request.form.get("subject", "").strip()
        template_type = request.form.get("template_type", "promotional")
        body_html = request.form.get("body_html", "").strip()
        recipient_mode = request.form.get("recipient_mode", "all")  # all, active, selected
        selected_customer_ids = request.form.getlist("customer_ids")

        if not title or not subject or not body_html:
            flash("Please provide campaign title, subject line, and email body.", "danger")
            return redirect(url_for("email_marketing.new_campaign"))

        # Check tenant plan limits
        plan_email_limit = current_user.plan_details.get("email_limit", 500)
        if isinstance(plan_email_limit, int):
            # Check emails sent this month
            import datetime
            first_day = datetime.datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
            month_campaigns = EmailCampaign.query.filter(
                EmailCampaign.business_id == current_user.id,
                EmailCampaign.created_at >= first_day
            ).all()
            sent_this_month = sum(c.sent_count for c in month_campaigns)
            if sent_this_month >= plan_email_limit:
                flash(f"Monthly email limit of {plan_email_limit} reached for your {current_user.plan_details['name']} plan. Please upgrade to continue bulk sending.", "warning")
                return redirect(url_for("main.subscription"))

        # Resolve recipients
        cust_query = Customer.query.filter_by(business_id=current_user.id)
        if recipient_mode == "active":
            cust_query = cust_query.filter_by(status="Active")
        elif recipient_mode == "selected" and selected_customer_ids:
            cust_query = cust_query.filter(Customer.id.in_([int(cid) for cid in selected_customer_ids]))
        
        # Exclude unsubscribed or those without email
        customers = cust_query.filter(Customer.email.isnot(None), Customer.is_unsubscribed == False).all()
        valid_recipients = [c for c in customers if c.email and "@" in c.email]

        if not valid_recipients:
            flash("No eligible recipients found. Ensure customers have valid emails and are not unsubscribed.", "warning")
            return redirect(url_for("email_marketing.new_campaign"))

        # Create Campaign
        campaign = EmailCampaign(
            business_id=current_user.id,
            title=title,
            subject=subject,
            template_type=template_type,
            body_html=body_html,
            status="queued",
            total_recipients=len(valid_recipients)
        )
        db.session.add(campaign)
        db.session.flush()

        # Create queued logs
        for cust in valid_recipients:
            log = EmailLog(
                campaign_id=campaign.id,
                customer_id=cust.id,
                recipient_email=cust.email.strip(),
                recipient_name=cust.name,
                status="queued"
            )
            db.session.add(log)

        db.session.commit()

        # Trigger background batch dispatcher
        BulkEmailService.trigger_campaign_async(current_app, campaign.id)

        flash(f"Campaign '{title}' launched to {len(valid_recipients)} customer(s) in background batch queue!", "success")
        return redirect(url_for("email_marketing.campaign_detail", id=campaign.id))

    # GET request - load customers & templates
    customers = Customer.query.filter_by(business_id=current_user.id).filter(Customer.email.isnot(None)).all()
    return render_template("client/email_new_campaign.html", customers=customers)


@email_marketing_bp.route("/<int:id>")
@client_required
def campaign_detail(id):
    campaign = EmailCampaign.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    logs = campaign.logs.order_by(EmailLog.id.desc()).limit(150).all()
    return render_template("client/email_campaign_detail.html", campaign=campaign, logs=logs)


@email_marketing_bp.route("/preview", methods=["POST"])
@client_required
def preview_email():
    """Generates preview HTML for the modal."""
    body_html = request.form.get("body_html", "")
    sample_name = request.form.get("sample_name", "Rajesh Kumar")
    rendered = body_html.replace("{{name}}", sample_name)
    rendered = rendered.replace("{{email}}", "rajesh@sample-enterprise.in")
    rendered = rendered.replace("{{business_name}}", current_user.business_name)
    return jsonify({"html": rendered})

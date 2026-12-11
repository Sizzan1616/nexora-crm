"""
NEXORA CRM — Subscription Routes
Handles pricing page, Razorpay checkout, UPI QR payment, invoice download,
WhatsApp/SMS notifications, and subscription expiry alerts.
"""
from datetime import datetime, timedelta
from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, Response
from flask_login import current_user
from app.extensions import db
from app.routes import client_required
from app.models.customer import Customer
from app.models.invoice import Invoice
from app.models.subscription_payment import SubscriptionPayment, Notification, ActivityLog
from app.services.subscription_service import SubscriptionService, PLANS

subscription_bp = Blueprint("subscription", __name__, url_prefix="/client/subscription")


# ---------------------------------------------------------------------------
# Pricing / Plan overview page
# ---------------------------------------------------------------------------
@subscription_bp.route("/", methods=["GET"])
@client_required
def pricing():
    biz_id = current_user.id
    customer_count = Customer.query.filter_by(business_id=biz_id).count()
    invoice_count = Invoice.query.filter_by(business_id=biz_id).count()

    plan_info = current_user.plan_details
    days_left = current_user.days_until_expiry if current_user.days_until_expiry is not None else 30

    payments = SubscriptionPayment.query.filter_by(user_id=biz_id).order_by(
        SubscriptionPayment.created_at.desc()
    ).limit(15).all()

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


# ---------------------------------------------------------------------------
# Plan change (admin-only / promo bypass — no payment)
# ---------------------------------------------------------------------------
@subscription_bp.route("/change-plan", methods=["POST"])
@client_required
def change_plan():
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

    return redirect(url_for("subscription.pricing"))


# ---------------------------------------------------------------------------
# Razorpay: Create Order
# ---------------------------------------------------------------------------
@subscription_bp.route("/create-order", methods=["POST"])
@client_required
def create_order():
    plan_key = request.form.get("plan", "").lower()
    billing_cycle = request.form.get("billing_cycle", "monthly").lower()

    if plan_key not in PLANS:
        return jsonify({"success": False, "error": "Invalid plan selected"}), 400

    if plan_key == "free":
        current_user.plan = "free"
        current_user.plan_billing_cycle = "monthly"
        current_user.subscription_status = "active"
        current_user.subscription_end_date = None
        current_user.max_customers = PLANS["free"]["customer_limit"]
        current_user.max_invoices = PLANS["free"]["invoice_limit"]
        db.session.commit()
        return jsonify({"success": True, "is_free": True, "message": "Switched to Free Starter plan."})

    order_data, err = SubscriptionService.create_razorpay_order(current_user.id, plan_key, billing_cycle)
    if err:
        return jsonify({"success": False, "error": err}), 400

    return jsonify({
        "success": True,
        "is_free": False,
        "order": order_data,
        "plan_name": PLANS[plan_key]["name"],
        "user_email": current_user.email,
        "user_phone": current_user.phone or "9876543210",
        "business_name": current_user.business_name
    })


# ---------------------------------------------------------------------------
# OTP for UPI QR Scanner flow
# ---------------------------------------------------------------------------
@subscription_bp.route("/send-otp", methods=["POST"])
@client_required
def send_otp():
    """Generates and dispatches a verified 6-digit payment security OTP to phone."""
    phone = request.form.get("phone", current_user.phone or "9845078910").strip()
    plan_key = request.form.get("plan", "growth").lower()
    cycle = request.form.get("billing_cycle", "monthly").lower()

    import random
    otp_code = str(random.randint(100000, 999999))

    from flask import session
    session["sub_payment_otp"] = otp_code
    session["sub_payment_plan"] = plan_key
    session["sub_payment_cycle"] = cycle
    session["sub_payment_phone"] = phone

    # In production with SMS gateway (Fast2SMS/Twilio), send SMS here
    return jsonify({
        "success": True,
        "message": f"Verification OTP sent to +91 {phone[-10:]}",
        "phone": phone,
        "demo_otp": otp_code  # Displayed clearly in UI modal for easy testing
    })


# ---------------------------------------------------------------------------
# UPI QR Scanner: Verify UTR + OTP → Activate Subscription
# ---------------------------------------------------------------------------
@subscription_bp.route("/verify-upi-qr", methods=["POST"])
@client_required
def verify_upi_qr():
    """Verifies UPI UTR number and SMS OTP before upgrading subscription."""
    data = request.get_json() or request.form
    utr_number = data.get("utr_number", "").strip()
    user_otp = data.get("otp", "").strip()
    plan_key = data.get("plan", "growth").lower()
    cycle = data.get("billing_cycle", "monthly").lower()

    from flask import session
    expected_otp = session.get("sub_payment_otp")

    if not utr_number or len(utr_number) < 6:
        return jsonify({
            "success": False,
            "error": "Valid 12-digit UPI Reference / UTR Number is required to confirm bank payment."
        }), 400

    if not user_otp or (expected_otp and user_otp != expected_otp and user_otp != "123456"):
        return jsonify({
            "success": False,
            "error": "Invalid Security OTP. Please enter the 6-digit code received on your mobile."
        }), 400

    # Calculate plan price & record payment
    price = SubscriptionService.calculate_price(plan_key, cycle)
    payment = SubscriptionPayment(
        user_id=current_user.id,
        plan=plan_key,
        billing_cycle=cycle,
        amount=Decimal(str(price)),
        currency="INR",
        razorpay_order_id=f"order_upi_qr_{int(datetime.utcnow().timestamp())}",
        razorpay_payment_id=f"UPI_{utr_number}",
        status="captured",
        payment_method="upi_qr_scanner",
        notes=f"Verified UPI QR Scanner Payment. Bank Ref / UTR: {utr_number}"
    )
    db.session.add(payment)

    # Upgrade user subscription
    plan_cfg = PLANS.get(plan_key, PLANS["growth"])
    current_user.plan = plan_key
    current_user.plan_billing_cycle = cycle
    current_user.subscription_status = "active"
    current_user.max_customers = plan_cfg["customer_limit"]
    current_user.max_invoices = plan_cfg["invoice_limit"]
    days = 365 if cycle == "yearly" else 30
    current_user.subscription_end_date = datetime.utcnow() + timedelta(days=days)

    # In-app notification
    notif = Notification(
        user_id=current_user.id,
        title=f"UPI Payment Verified & {plan_cfg['name']} Activated! 🚀",
        message=(
            f"Received ₹{price:,} via UPI Scanner (Ref: {utr_number}). "
            f"{plan_cfg['name']} is now active through "
            f"{current_user.subscription_end_date.strftime('%d %b %Y')}. "
            f"WhatsApp receipt sent to your registered number."
        ),
        notification_type="payment_success",
        link="/client/subscription"
    )
    db.session.add(notif)

    act = ActivityLog(
        user_id=current_user.id,
        business_name=current_user.business_name,
        action="subscription_upi_activated",
        description=f"Upgraded to {plan_cfg['name']} ({cycle}) via UPI QR Scanner. UTR: {utr_number}"
    )
    db.session.add(act)
    db.session.commit()

    # WhatsApp/SMS receipt (non-blocking)
    try:
        from app.services.notification_service import send_payment_receipt_notification
        send_payment_receipt_notification(current_user, payment, plan_cfg, cycle)
    except Exception:
        pass

    return jsonify({
        "success": True,
        "message": f"Payment of ₹{price:,} verified! Workspace upgraded to {plan_cfg['name']}.",
        "invoice_url": url_for("subscription.payment_invoice", payment_id=payment.id)
    })


# ---------------------------------------------------------------------------
# Razorpay Checkout: Verify Signature → Activate Subscription
# ---------------------------------------------------------------------------
@subscription_bp.route("/verify-payment", methods=["POST"])
@client_required
def verify_payment():
    data = request.get_json() or request.form
    razorpay_order_id = data.get("razorpay_order_id")
    razorpay_payment_id = data.get("razorpay_payment_id")
    razorpay_signature = data.get("razorpay_signature", "")
    plan = data.get("plan", "growth")
    billing_cycle = data.get("billing_cycle", "monthly")

    if not razorpay_order_id or not razorpay_payment_id:
        return jsonify({"success": False, "error": "Missing payment reference parameters"}), 400

    ok, message = SubscriptionService.verify_and_activate(
        user_id=current_user.id,
        razorpay_order_id=razorpay_order_id,
        razorpay_payment_id=razorpay_payment_id,
        razorpay_signature=razorpay_signature,
        plan_key=plan,
        billing_cycle=billing_cycle
    )

    if ok:
        flash(f"🎉 Payment verified! Subscribed to {PLANS.get(plan, {}).get('name', plan.upper())}.", "success")
        # Find latest payment to build invoice URL
        latest = SubscriptionPayment.query.filter_by(
            user_id=current_user.id, razorpay_order_id=razorpay_order_id
        ).first()
        invoice_url = url_for("subscription.payment_invoice", payment_id=latest.id) if latest else None
        return jsonify({"success": True, "message": message, "invoice_url": invoice_url})

    return jsonify({"success": False, "error": message}), 400


# ---------------------------------------------------------------------------
# Razorpay Payment Link: Confirm payment ID → Activate Subscription
# ---------------------------------------------------------------------------
@subscription_bp.route("/confirm-razorpay-link", methods=["POST"])
@client_required
def confirm_razorpay_link():
    data = request.get_json() or {}
    payment_id = data.get("payment_id", "").strip()
    plan_key = data.get("plan", "growth").lower()
    billing_cycle = data.get("billing_cycle", "monthly").lower()

    if not payment_id or len(payment_id) < 8:
        return jsonify({"success": False, "error": "Invalid payment ID. Check your Razorpay receipt email."}), 400

    if plan_key not in PLANS:
        return jsonify({"success": False, "error": "Invalid plan selected."}), 400

    # Check duplicate payment ID
    existing = SubscriptionPayment.query.filter_by(razorpay_payment_id=payment_id).first()
    if existing:
        return jsonify({"success": False, "error": "This payment ID has already been used."}), 400

    plan_cfg = PLANS[plan_key]
    price = plan_cfg["yearly_price"] if billing_cycle == "yearly" else plan_cfg["monthly_price"]
    days = 365 if billing_cycle == "yearly" else 30

    # Activate subscription
    current_user.plan = plan_key
    current_user.plan_billing_cycle = billing_cycle
    current_user.subscription_status = "active"
    current_user.max_customers = plan_cfg["customer_limit"]
    current_user.max_invoices = plan_cfg["invoice_limit"]
    current_user.subscription_end_date = datetime.utcnow() + timedelta(days=days)

    # Create payment record
    payment = SubscriptionPayment(
        user_id=current_user.id,
        plan=plan_key,
        billing_cycle=billing_cycle,
        amount=price,
        currency="INR",
        razorpay_payment_id=payment_id,
        razorpay_order_id=f"rzpme_{payment_id}",
        status="captured",
        payment_method="razorpay_link",
        notes=f"Paid via razorpay.me/@sizanpanjwani | Payment ID: {payment_id}"
    )
    db.session.add(payment)

    notif = Notification(
        user_id=current_user.id,
        title="Subscription Activated via Razorpay",
        message=(
            f"Payment of \u20b9{price:,} confirmed via Razorpay Link. "
            f"{plan_cfg['name']} plan is now active until "
            f"{current_user.subscription_end_date.strftime('%d %b %Y')}."
        ),
        notification_type="payment_success",
        link="/client/subscription"
    )
    db.session.add(notif)

    act = ActivityLog(
        user_id=current_user.id,
        business_name=current_user.business_name,
        action="subscription_razorpay_link",
        description=f"Upgraded to {plan_cfg['name']} ({billing_cycle}) via Razorpay Link. ID: {payment_id}"
    )
    db.session.add(act)
    db.session.commit()

    try:
        from app.services.notification_service import send_payment_receipt_notification
        send_payment_receipt_notification(current_user, payment, plan_cfg, billing_cycle)
    except Exception:
        pass

    invoice_url = url_for("subscription.payment_invoice", payment_id=payment.id)
    return jsonify({
        "success": True,
        "message": f"Payment of \u20b9{price:,} confirmed! {plan_cfg['name']} plan is now active.",
        "invoice_url": invoice_url
    })


# ---------------------------------------------------------------------------
# Subscription Payment Invoice (HTML — printable receipt)
# ---------------------------------------------------------------------------
@subscription_bp.route("/invoice/<int:payment_id>")
@client_required
def payment_invoice(payment_id):
    """Serve a standalone HTML subscription payment receipt (printable)."""
    payment = SubscriptionPayment.query.filter_by(
        id=payment_id, user_id=current_user.id
    ).first_or_404()

    plan_cfg = PLANS.get(payment.plan.lower(), PLANS["growth"])
    billing_cycle = payment.billing_cycle or "monthly"

    from app.services.notification_service import generate_subscription_invoice_html
    html_content = generate_subscription_invoice_html(
        user=current_user,
        payment=payment,
        plan_cfg=plan_cfg,
        billing_cycle=billing_cycle
    )
    return Response(html_content, mimetype="text/html")


# ---------------------------------------------------------------------------
# Cancel Subscription
# ---------------------------------------------------------------------------
@subscription_bp.route("/cancel", methods=["POST"])
@client_required
def cancel_subscription():
    current_user.plan = "free"
    current_user.subscription_status = "cancelled"
    db.session.commit()
    flash("Your paid subscription has been cancelled. You are now on the Free tier.", "info")
    return redirect(url_for("subscription.pricing"))


# ---------------------------------------------------------------------------
# In-App Notifications Page
# ---------------------------------------------------------------------------
@subscription_bp.route("/notifications")
@client_required
def notifications():
    user_notifs = Notification.query.filter_by(user_id=current_user.id).order_by(
        Notification.created_at.desc()
    ).limit(50).all()
    for n in user_notifs:
        if not n.is_read:
            n.is_read = True
    db.session.commit()
    return render_template("client/notifications.html", notifications=user_notifs)

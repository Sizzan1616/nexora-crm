"""
NEXORA CRM — Subscription Invoice & WhatsApp/SMS Notification Service
=======================================================================
Generates an HTML payment receipt for subscription payments and
dispatches a WhatsApp/SMS alert to the registered phone number.

In production:
  - Replace _send_whatsapp_demo() with a real Fast2SMS / Twilio / WATI call.
  - Replace _send_sms_demo() with Fast2SMS DLT route.
"""
import os
import html as _html
from datetime import datetime
from decimal import Decimal


# -------------------------------------------------------------------------
# Subscription Invoice Generator
# -------------------------------------------------------------------------

def generate_subscription_invoice_html(user, payment, plan_cfg: dict, billing_cycle: str) -> str:
    """
    Returns a complete standalone HTML string for a subscription payment receipt.
    Can be served inline, converted to PDF via WeasyPrint (optional), or emailed.
    """
    amount_fmt = f"₹{int(payment.amount):,}"
    gst_rate = Decimal("18.00")
    base_amount = round(payment.amount / Decimal("1.18"), 2)
    gst_amount = payment.amount - base_amount
    plan_name = plan_cfg.get("name", payment.plan.upper())
    cycle_label = "Annual" if billing_cycle == "yearly" else "Monthly"
    invoice_no = f"NXR-SUB-{datetime.utcnow().strftime('%Y%m')}-{payment.id:04d}"
    issue_date = payment.created_at.strftime("%d %b %Y") if payment.created_at else datetime.utcnow().strftime("%d %b %Y")
    payment_id = payment.razorpay_payment_id or payment.razorpay_order_id or "—"
    business_name = _html.escape(user.business_name or "Your Business")
    user_name = _html.escape(user.full_name or "")
    user_email = _html.escape(user.email or "")
    user_phone = _html.escape(user.phone or "")
    gst_no = _html.escape(user.gst_number or "Not Provided")

    end_date = "—"
    if user.subscription_end_date:
        end_date = user.subscription_end_date.strftime("%d %b %Y")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Subscription Invoice — NEXORA CRM</title>
<style>
  *{{ box-sizing: border-box; margin: 0; padding: 0; }}
  body{{ font-family: 'Segoe UI', Arial, sans-serif; background: #F8FAFC; color: #0F172A; padding: 24px; }}
  .container{{ max-width: 720px; margin: 0 auto; background: #fff; border-radius: 16px;
               box-shadow: 0 4px 32px rgba(79,70,229,.12); overflow: hidden; }}
  .header{{ background: linear-gradient(135deg,#4F46E5,#06B6D4); padding: 36px 40px; color: white; }}
  .header h1{{ font-size: 2rem; font-weight: 800; letter-spacing: -.03em; }}
  .header p{{ opacity: .82; font-size: .9rem; margin-top: 4px; }}
  .badge{{ display: inline-block; background: rgba(255,255,255,.18); padding: 4px 12px;
           border-radius: 99px; font-size: .78rem; font-weight: 700; margin-top: 10px; letter-spacing: .05em; }}
  .body{{ padding: 36px 40px; }}
  .meta-grid{{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 28px; }}
  .meta-block label{{ font-size: .72rem; text-transform: uppercase; letter-spacing: .07em;
                      color: #64748B; font-weight: 700; display: block; margin-bottom: 4px; }}
  .meta-block p{{ font-size: .95rem; font-weight: 600; color: #1E293B; }}
  .meta-block p.secondary{{ font-weight: 400; color: #475569; font-size: .88rem; }}
  table{{ width: 100%; border-collapse: collapse; margin-bottom: 24px; }}
  thead th{{ background: #F1F5F9; padding: 12px 16px; text-align: left; font-size: .78rem;
             text-transform: uppercase; letter-spacing: .07em; color: #64748B; }}
  tbody td{{ padding: 14px 16px; border-bottom: 1px solid #F1F5F9; font-size: .92rem; color: #1E293B; }}
  .totals{{ background: #F8FAFC; border-radius: 12px; padding: 20px 24px; }}
  .totals-row{{ display: flex; justify-content: space-between; padding: 6px 0;
               font-size: .9rem; color: #475569; }}
  .totals-row.final{{ font-size: 1.1rem; font-weight: 800; color: #1E293B;
                      border-top: 2px solid #E2E8F0; margin-top: 8px; padding-top: 12px; }}
  .totals-row.final span:last-child{{ color: #4F46E5; }}
  .status-box{{ background: #DCFCE7; border: 1px solid #86EFAC; border-radius: 10px;
               padding: 14px 20px; margin: 24px 0; display: flex; align-items: center; gap: 12px; }}
  .status-box .icon{{ width: 36px; height: 36px; background: #22C55E; border-radius: 50%;
                      display: flex; align-items: center; justify-content: center; flex-shrink: 0; }}
  .status-box .icon svg{{ stroke: white; }}
  .status-box p{{ font-size: .88rem; color: #166534; }}
  .status-box p strong{{ font-size: .95rem; display: block; margin-bottom: 2px; }}
  .footer{{ background: #F8FAFC; padding: 20px 40px; border-top: 1px solid #E2E8F0;
           font-size: .78rem; color: #94A3B8; text-align: center; line-height: 1.6; }}
  .print-btn{{ display: none; }}
  @media print{{
    body{{ background: white; padding: 0; }}
    .print-btn{{ display: none !important; }}
    .container{{ box-shadow: none; }}
  }}
  @media (max-width: 600px){{ .meta-grid{{ grid-template-columns: 1fr; }} .body,.header{{ padding: 24px; }} }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>NEXORA CRM</h1>
    <p>Smarter Business Management — Subscription Invoice</p>
    <span class="badge">PAYMENT RECEIPT</span>
  </div>

  <div class="body">
    <div class="meta-grid">
      <div class="meta-block">
        <label>Invoice Number</label>
        <p>{invoice_no}</p>
      </div>
      <div class="meta-block">
        <label>Invoice Date</label>
        <p>{issue_date}</p>
      </div>
      <div class="meta-block">
        <label>Billed To</label>
        <p>{business_name}</p>
        <p class="secondary">{user_name}</p>
        <p class="secondary">{user_email}</p>
        {f'<p class="secondary">{user_phone}</p>' if user_phone else ''}
        <p class="secondary">GSTIN: {gst_no}</p>
      </div>
      <div class="meta-block">
        <label>Billed By</label>
        <p>NEXORA CRM Technologies</p>
        <p class="secondary">noreply@nexoracrm.in</p>
        <p class="secondary">GSTIN: 27AABCN1234N1Z9</p>
        <p class="secondary">Mumbai, Maharashtra - 400001</p>
      </div>
    </div>

    <table>
      <thead>
        <tr>
          <th>Description</th>
          <th>Plan</th>
          <th>Cycle</th>
          <th style="text-align:right">Amount</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>NEXORA CRM — SaaS Subscription</td>
          <td><strong>{plan_name}</strong></td>
          <td>{cycle_label}</td>
          <td style="text-align:right">₹{float(base_amount):,.2f}</td>
        </tr>
        <tr>
          <td colspan="3" style="color:#64748B;font-size:.85rem;">Valid until: <strong>{end_date}</strong></td>
          <td style="text-align:right;color:#64748B;font-size:.85rem;">GST @18%: ₹{float(gst_amount):,.2f}</td>
        </tr>
      </tbody>
    </table>

    <div class="totals">
      <div class="totals-row"><span>Subtotal (Base)</span><span>₹{float(base_amount):,.2f}</span></div>
      <div class="totals-row"><span>IGST / GST @ 18%</span><span>₹{float(gst_amount):,.2f}</span></div>
      <div class="totals-row final"><span>Total Paid (INR)</span><span>{amount_fmt}</span></div>
    </div>

    <div class="status-box">
      <div class="icon">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2.5">
          <polyline points="20 6 9 17 4 12"></polyline>
        </svg>
      </div>
      <div>
        <p><strong>Payment Captured Successfully ✓</strong>
        Payment ID: <code style="font-size:.85rem;background:#D1FAE5;padding:2px 6px;border-radius:4px;">{payment_id}</code></p>
        <p style="margin-top:4px;color:#166534;">Your <strong>{plan_name}</strong> subscription is active and valid through <strong>{end_date}</strong>.</p>
      </div>
    </div>
  </div>

  <div class="footer">
    This is a computer-generated receipt and does not require a signature. &nbsp;|&nbsp;
    NEXORA CRM Technologies, Mumbai, Maharashtra &nbsp;|&nbsp; support@nexoracrm.in
    <br>Thank you for choosing NEXORA CRM for your business management needs.
  </div>
</div>
</body>
</html>"""


# -------------------------------------------------------------------------
# WhatsApp / SMS Notification
# -------------------------------------------------------------------------

def _send_whatsapp_demo(phone: str, message: str, label: str = "") -> dict:
    """
    DEMO MODE — logs the message. Replace with WATI / 360Dialog / Twilio WhatsApp API.

    Production replacement example (WATI):
        import requests
        resp = requests.post(
            "https://live-mt-server.wati.io/api/v1/sendTemplateMessage",
            headers={"Authorization": f"Bearer {WATI_API_KEY}"},
            json={"whatsappNumber": phone, "template_name": "payment_receipt", "parameters": [...]}
        )

    Production replacement example (Twilio):
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        client.messages.create(
            from_="whatsapp:+14155238886",
            to=f"whatsapp:+91{phone[-10:]}",
            body=message
        )
    """
    import sys
    clean_phone = phone.replace(" ", "").replace("-", "").replace("+91", "").strip()
    if len(clean_phone) >= 10:
        clean_phone = clean_phone[-10:]
    print(f"[NEXORA WhatsApp DEMO] To: +91{clean_phone} | {label}", file=sys.stderr)
    print(f"  Message: {message[:180]}...", file=sys.stderr)
    return {"success": True, "mode": "demo", "phone": f"+91{clean_phone}"}


def _send_sms_demo(phone: str, message: str) -> dict:
    """
    DEMO MODE — logs the SMS. Replace with Fast2SMS / MSG91 / Twilio SMS API.

    Production replacement example (Fast2SMS):
        import requests
        resp = requests.post("https://www.fast2sms.com/dev/bulkV2", headers={
            "authorization": FAST2SMS_API_KEY
        }, data={"route": "dlt", "sender_id": "NEXCRM", "message": message,
                 "language": "english", "flash": 0, "numbers": phone[-10:]})
    """
    import sys
    clean_phone = phone.replace(" ", "").replace("+91", "").strip()[-10:]
    print(f"[NEXORA SMS DEMO] To: +91{clean_phone} | {message[:160]}", file=sys.stderr)
    return {"success": True, "mode": "demo", "phone": f"+91{clean_phone}"}


def send_payment_receipt_notification(user, payment, plan_cfg: dict, billing_cycle: str) -> dict:
    """
    After a successful subscription payment:
    1. Builds a WhatsApp/SMS text message.
    2. Sends it to the user's registered phone (demo mode: just logs it).
    3. Returns status dict.

    In production, swap _send_whatsapp_demo() with actual API call.
    """
    phone = (user.phone or "").replace(" ", "").replace("-", "")
    if not phone:
        return {"success": False, "reason": "no_phone_registered"}

    plan_name = plan_cfg.get("name", payment.plan.upper())
    amount_fmt = f"Rs.{int(payment.amount):,}"
    cycle_label = "yearly" if billing_cycle == "yearly" else "monthly"
    invoice_no = f"NXR-SUB-{datetime.utcnow().strftime('%Y%m')}-{payment.id:04d}"
    end_date = user.subscription_end_date.strftime("%d %b %Y") if user.subscription_end_date else "N/A"
    payment_id = payment.razorpay_payment_id or payment.razorpay_order_id or "—"

    whatsapp_msg = (
        f"*NEXORA CRM — Payment Confirmed* ✅\n\n"
        f"Hi {user.full_name},\n"
        f"Your payment has been received successfully.\n\n"
        f"*Plan:* {plan_name} ({cycle_label.upper()})\n"
        f"*Amount Paid:* {amount_fmt} (incl. 18% GST)\n"
        f"*Payment ID:* {payment_id}\n"
        f"*Invoice No:* {invoice_no}\n"
        f"*Valid Until:* {end_date}\n\n"
        f"Download your invoice from your NEXORA CRM dashboard:\n"
        f"https://nexoracrm.in/client/subscription\n\n"
        f"Thank you for choosing NEXORA CRM!\n"
        f"Support: support@nexoracrm.in"
    )

    sms_msg = (
        f"NEXORA CRM: Payment confirmed! "
        f"{plan_name} ({cycle_label}) {amount_fmt}. "
        f"Invoice: {invoice_no}. Valid till {end_date}. "
        f"ID: {payment_id}. Login: nexoracrm.in"
    )

    wa_result = _send_whatsapp_demo(phone, whatsapp_msg, label=f"Invoice {invoice_no}")
    sms_result = _send_sms_demo(phone, sms_msg)

    return {
        "success": True,
        "whatsapp": wa_result,
        "sms": sms_result,
        "invoice_number": invoice_no
    }


def send_expiry_reminder_notification(user, days_left: int) -> dict:
    """
    Sends WhatsApp/SMS reminder when subscription is about to expire.
    Called by check_and_generate_alerts().
    """
    phone = (user.phone or "").replace(" ", "").replace("-", "")
    if not phone:
        return {"success": False, "reason": "no_phone"}

    plan_name = user.plan_details.get("name", user.plan.upper())
    end_date = user.subscription_end_date.strftime("%d %b %Y") if user.subscription_end_date else "soon"

    if days_left <= 0:
        urgency = "EXPIRED"
        body = (
            f"*NEXORA CRM — Subscription Expired* ⚠️\n\n"
            f"Hi {user.full_name},\n"
            f"Your *{plan_name}* plan has expired.\n"
            f"Renew immediately to restore invoice generation and email campaigns.\n"
            f"Renew now: https://nexoracrm.in/client/subscription"
        )
    elif days_left == 1:
        urgency = "EXPIRES TOMORROW"
        body = (
            f"*NEXORA CRM — Last Day!* 🔔\n\n"
            f"Hi {user.full_name},\n"
            f"Your *{plan_name}* plan expires tomorrow ({end_date}).\n"
            f"Renew today to avoid interruption: https://nexoracrm.in/client/subscription"
        )
    else:
        urgency = f"{days_left} DAYS LEFT"
        body = (
            f"*NEXORA CRM — Renewal Reminder* 🔔\n\n"
            f"Hi {user.full_name},\n"
            f"Your *{plan_name}* plan expires on *{end_date}* ({days_left} days left).\n"
            f"Renew early and get uninterrupted CRM access.\n"
            f"Renew now: https://nexoracrm.in/client/subscription"
        )

    return _send_whatsapp_demo(phone, body, label=f"Expiry {urgency}")

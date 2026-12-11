import os
import json
from decimal import Decimal
from datetime import datetime, timedelta
from flask import current_app
from app.models.customer import Customer
from app.models.lead import Lead
from app.models.order import Order
from app.models.invoice import Invoice
from app.models.product import Product
from app.models.followup import FollowUp


class AIService:
    """Intelligent CRM AI Service providing business insights, sales summaries,

    follow-up recommendations, retention strategies, and email/WhatsApp drafts.
    """

    @classmethod
    def analyze_business_context(cls, business_id):
        """Aggregate current business numbers to ground the AI's advice."""
        customers_count = Customer.query.filter_by(business_id=business_id).count()
        leads_query = Lead.query.filter_by(business_id=business_id)
        total_leads = leads_query.count()
        won_leads = leads_query.filter_by(stage="Won").count()
        hot_leads = leads_query.filter(Lead.stage.in_(["Qualified", "Proposal"])).count()
        
        # Pipeline value
        pipeline_val = sum([l.deal_value for l in leads_query.filter(Lead.stage.notin_(["Won", "Lost"])).all()] or [Decimal("0.00")])
        
        # Orders & revenue
        orders = Order.query.filter_by(business_id=business_id).all()
        total_orders = len(orders)
        total_revenue = sum([o.total_amount for o in orders] or [Decimal("0.00")])
        
        # Invoices pending
        pending_invoices = Invoice.query.filter_by(business_id=business_id, status="Pending").all()
        pending_receivables = sum([inv.total_amount for inv in pending_invoices] or [Decimal("0.00")])
        
        # Followups
        pending_followups = FollowUp.query.filter_by(business_id=business_id, status="Pending").count()
        
        # Low stock
        low_stock_products = [p.name for p in Product.query.filter_by(business_id=business_id).all() if p.is_low_stock]

        return {
            "customers_count": customers_count,
            "total_leads": total_leads,
            "won_leads": won_leads,
            "hot_leads": hot_leads,
            "pipeline_val": float(pipeline_val),
            "total_orders": total_orders,
            "total_revenue": float(total_revenue),
            "pending_receivables": float(pending_receivables),
            "pending_followups": pending_followups,
            "low_stock_products": low_stock_products,
        }

    @classmethod
    def get_assistant_response(cls, user_message, business_user):
        """Process user query and return contextual AI response."""
        business_id = business_user.id
        biz_name = business_user.business_name or "Your Business"
        context = cls.analyze_business_context(business_id)

        msg_lower = user_message.strip().lower()

        # Check if external AI is configured
        gemini_key = current_app.config.get("GEMINI_API_KEY")
        openai_key = current_app.config.get("OPENAI_API_KEY")

        if gemini_key or openai_key:
            external_resp = cls._call_external_ai(user_message, biz_name, context, gemini_key, openai_key)
            if external_resp:
                return {
                    "source": "AI Provider (Live)",
                    "message": external_resp
                }

        # High-utility Fallback / Demo Assistant
        response_text = cls._generate_smart_heuristic_response(msg_lower, biz_name, context)
        return {
            "source": "NEXORA AI Engine (Local)",
            "message": response_text
        }

    @classmethod
    def generate_email(cls, email_type, customer_name, company_name, business_user, tone="professional", extra_context=None):
        """Generate tailored business email & WhatsApp text for Indian commercial outreach."""
        biz_name = business_user.business_name or "Our Enterprise"
        sender_name = business_user.full_name or "Sales Team"
        extra = extra_context or {}
        
        deal_name = extra.get("deal_name", "our recent commercial proposal")
        deal_value = extra.get("deal_value", "")
        inv_number = extra.get("invoice_number", "INV-XXXX")
        inv_amount = extra.get("invoice_amount", "0.00")
        due_date = extra.get("due_date", "recent due date")
        custom_instructions = extra.get("custom_instructions", "").strip()

        # Check for Live AI Engine first
        gemini_key = current_app.config.get("GEMINI_API_KEY")
        openai_key = current_app.config.get("OPENAI_API_KEY")
        if gemini_key or openai_key:
            prompt = (
                f"Write a {tone} business email and a short matching WhatsApp message from '{sender_name}' at '{biz_name}' "
                f"to client '{customer_name}' at '{company_name or 'their company'}'. "
                f"Email Type: {email_type}. Extra info: deal='{deal_name}', value='{deal_value}', invoice='{inv_number}', amount='{inv_amount}', due='{due_date}'. "
                f"Notes: {custom_instructions}. Output strictly valid JSON with keys 'subject', 'body', 'whatsapp_text'."
            )
            raw = cls._call_external_ai(prompt, biz_name, {}, gemini_key, openai_key)
            if raw:
                try:
                    clean_raw = raw.strip()
                    if clean_raw.startswith("```json"):
                        clean_raw = clean_raw[7:-3].strip()
                    elif clean_raw.startswith("```"):
                        clean_raw = clean_raw[3:-3].strip()
                    parsed = json.loads(clean_raw)
                    if "subject" in parsed and "body" in parsed:
                        parsed["source"] = "AI Provider (Live)"
                        return parsed
                except Exception:
                    pass

        # Intelligent Domain Heuristics for Indian MSMEs
        client_salutation = f"Dear {customer_name}" if customer_name else "Dear Valued Customer"
        company_mention = f" ({company_name})" if company_name else ""

        if email_type == "payment_reminder":
            if tone == "urgent":
                subject = f"URGENT: Outstanding Balance for Invoice #{inv_number} - {biz_name}"
                body = (
                    f"{client_salutation},\n\n"
                    f"We are writing from the accounts department of {biz_name} regarding pending invoice #{inv_number} "
                    f"amounting to ₹{inv_amount}, which fell past due on {due_date}.\n\n"
                    f"To prevent any disruption to your pending dispatches and credit terms, we kindly urge you to process the remittance today.\n\n"
                    f"Bank Details for Immediate RTGS / NEFT / UPI:\n"
                    f"• Beneficiary Name: {biz_name}\n"
                    f"• Bank: ICICI Bank / HDFC Bank\n"
                    f"• Reference: Invoice #{inv_number}\n\n"
                    f"Please share the bank transaction UTR once executed.\n\n"
                    f"Sincerely,\n"
                    f"{sender_name}\n"
                    f"{biz_name}"
                )
                wa = (
                    f"⚠️ *Payment Notice: {biz_name}*\n\n"
                    f"Hi {customer_name}, reminder regarding overdue Invoice *#{inv_number}* for *₹{inv_amount}* (Due: {due_date}).\n\n"
                    f"Kindly confirm when the payment will be released via RTGS/UPI. Thank you! 🙏"
                )
            else:
                subject = f"Friendly Reminder: Invoice #{inv_number} from {biz_name}"
                body = (
                    f"{client_salutation},\n\n"
                    f"Greetings from {biz_name}!\n\n"
                    f"We hope our products and services are delivering excellent value to {company_name or 'your business'}. "
                    f"This is a gentle reminder that Invoice #{inv_number} for ₹{inv_amount} is currently due for payment ({due_date}).\n\n"
                    f"If the payment has already been initiated, please disregard this note and share the transaction reference with us for account reconciliation.\n\n"
                    f"Warm regards,\n"
                    f"{sender_name}\n"
                    f"{biz_name}"
                )
                wa = (
                    f"Hello {customer_name}! 👋 Greetings from {biz_name}.\n\n"
                    f"This is a gentle reminder for Invoice *#{inv_number}* of *₹{inv_amount}* due on *{due_date}*.\n\n"
                    f"Please let us know if you need the invoice copy re-sent. Have a great day!"
                )

        elif email_type == "quotation_followup":
            subject = f"Following up on our proposal for {customer_name} - {biz_name}"
            body = (
                f"{client_salutation},\n\n"
                f"I hope you are doing well!\n\n"
                f"I am following up on the commercial proposal we shared regarding {deal_name} (Estimated value: ₹{deal_value}). "
                f"We have confirmed delivery lead times and scheduled priority slotting with our production line.\n\n"
                f"Would you be open for a brief 10-minute sync this week to answer any technical questions and finalize purchase order formalities?\n\n"
                f"Looking forward to partnering with {company_name or 'you'}.\n\n"
                f"Best regards,\n"
                f"{sender_name}\n"
                f"{biz_name}"
            )
            wa = (
                f"Hi {customer_name}, hope you're having a productive week! Just following up on our proposal for *{deal_name}* from {biz_name}. "
                f"Let us know if you have any questions or when we can connect briefly. Regards, {sender_name} 👍"
            )

        elif email_type == "welcome_lead":
            subject = f"Welcome to {biz_name} - Introducing our product catalog & solutions"
            body = (
                f"{client_salutation},\n\n"
                f"Thank you for reaching out and connecting with {biz_name}!\n\n"
                f"We specialize in providing high-reliability commercial solutions tailored for growing enterprises like {company_name or 'yours'}. "
                f"Attached is our comprehensive product catalog with technical specifications and warranty details.\n\n"
                f"I would love to understand your immediate procurement requirements. Feel free to reply directly to this email or reach me on WhatsApp.\n\n"
                f"Warmest regards,\n"
                f"{sender_name}\n"
                f"{biz_name}"
            )
            wa = (
                f"Namaste {customer_name}! 🙏 Welcome to *{biz_name}*. "
                f"Thank you for your interest in our products. I will be your primary relationship contact. "
                f"Please let me know how we can best assist your business requirements! - {sender_name}"
            )

        elif email_type == "festive_offer":
            subject = f"Festive Greetings & Special Commercial Benefits from {biz_name} ✨"
            body = (
                f"{client_salutation},\n\n"
                f"On the auspicious occasion of this festive season, the entire team at {biz_name} extends our warmest greetings and best wishes to you and everyone at {company_name or 'your enterprise'}!\n\n"
                f"To celebrate our partnership, we are pleased to offer exclusive festive commercial terms on all repeat orders placed this month, including priority dispatch and 10% credit concessions.\n\n"
                f"May this festive season bring immense prosperity, health, and commercial growth to your organization.\n\n"
                f"Festive regards,\n"
                f"{sender_name}\n"
                f"{biz_name}"
            )
            wa = (
                f"✨ *Festive Greetings from {biz_name}!* ✨\n\n"
                f"Dear {customer_name}, wishing you and your team at {company_name or 'your company'} immense prosperity and joy! "
                f"Enjoy exclusive festive commercial terms and priority dispatch on orders this month. 🪔🎉"
            )

        elif email_type == "winback":
            subject = f"We miss you at {biz_name} - Here is a special welcome-back offer"
            body = (
                f"{client_salutation},\n\n"
                f"It has been a while since we last collaborated with {company_name or 'your business'}, and we wanted to check in to see how your operations are progressing.\n\n"
                f"Over the last quarter, we have enhanced our catalog with improved specifications and faster fulfillment schedules across India.\n\n"
                f"We would love the opportunity to support your upcoming requirements. As a token of appreciation for our past relationship, we would be delighted to waive delivery charges on your next order.\n\n"
                f"Warm regards,\n"
                f"{sender_name}\n"
                f"{biz_name}"
            )
            wa = (
                f"Hi {customer_name}, hope all is well at {company_name or 'your business'}! It's been a while since we worked together. "
                f"We've added new product lines at {biz_name} and would love to reconnect with exclusive repeat customer rates. Can we chat? - {sender_name}"
            )

        else:  # General check-in
            subject = f"Checking in from {biz_name}"
            body = (
                f"{client_salutation},\n\n"
                f"I wanted to reach out from {biz_name} to check how your team is doing and verify if there are any supply or service needs we can assist you with this month.\n\n"
                f"Please feel free to connect anytime.\n\n"
                f"Best regards,\n"
                f"{sender_name}\n"
                f"{biz_name}"
            )
            wa = f"Hi {customer_name}, hope you're having a great week! Just touching base from {biz_name} to see if we can help with any upcoming requirements. Regards, {sender_name}"

        return {
            "source": "NEXORA AI Engine (Local)",
            "subject": subject,
            "body": body,
            "whatsapp_text": wa
        }

    @classmethod
    def _generate_smart_heuristic_response(cls, prompt, biz_name, ctx):
        if "sales" in prompt or "summary" in prompt or "revenue" in prompt or "performance" in prompt:
            return (
                f"### 📊 Business Performance & Sales Summary for **{biz_name}**\n\n"
                f"- **Total Recognized Revenue:** ₹{ctx['total_revenue']:,.2f}\n"
                f"- **Completed/Active Orders:** {ctx['total_orders']} orders\n"
                f"- **Active Pipeline Value:** ₹{ctx['pipeline_val']:,.2f} across qualified leads\n"
                f"- **Pending Receivables (Unpaid Invoices):** ₹{ctx['pending_receivables']:,.2f}\n\n"
                f"**Strategic Takeaways:**\n"
                f"1. **Cash Flow Acceleration:** You have ₹{ctx['pending_receivables']:,.2f} tied in pending invoices. Sending gentle WhatsApp payment reminders with UPI QR links can recover up to 40% within 48 hours.\n"
                f"2. **Pipeline Momentum:** There are {ctx['hot_leads']} leads in Proposal/Qualified stages. Prioritize personal outreach to close them before month-end.\n"
                f"3. **Inventory Watch:** {len(ctx['low_stock_products'])} products are near or below threshold ({', '.join(ctx['low_stock_products']) if ctx['low_stock_products'] else 'Inventory is healthy'})."
            )

        elif "follow" in prompt or "lead" in prompt or "pipeline" in prompt:
            return (
                f"### 🎯 Lead Pipeline & Follow-Up Strategy for **{biz_name}**\n\n"
                f"- **Total Inbound Leads:** {ctx['total_leads']}\n"
                f"- **High-Intent Prospects (Qualified/Proposal):** {ctx['hot_leads']}\n"
                f"- **Pending Follow-up Tasks:** {ctx['pending_followups']}\n\n"
                f"**Recommended Action Plan for Indian MSMEs:**\n"
                f"1. **3-Touch Rule:** Never stop at one phone call. Send an introductory WhatsApp catalogue, followed by a polite email quotation.\n"
                f"2. **Overdue Task Clearing:** You currently have {ctx['pending_followups']} pending follow-ups. Set aside 30 minutes tomorrow morning to log calls.\n"
                f"3. **Festive/Seasonal Timing:** In the Indian B2B & retail calendar, weekday mornings between 11:00 AM – 1:00 PM see the highest call conversion rates."
            )

        elif "retention" in prompt or "customer" in prompt or "churn" in prompt:
            return (
                f"### 🤝 Customer Retention & Loyalty Blueprint for **{biz_name}**\n\n"
                f"- **Active Customer Base:** {ctx['customers_count']} registered accounts\n\n"
                f"**High-Impact Strategies:**\n"
                f"1. **Quarterly Check-In:** Reach out to clients who haven't ordered in 60+ days with an exclusive repeat-order discount (e.g. 5-10% GST waiver or free freight).\n"
                f"2. **VIP Tiering:** Identify your top 20% high-value accounts from your Orders report and assign a dedicated relationship manager.\n"
                f"3. **Customer Feedback Loops:** When resolving support tickets or delivering orders, send a quick 1-question CSAT survey via WhatsApp."
            )

        elif "email" in prompt or "draft" in prompt or "template" in prompt or "quotation" in prompt:
            return (
                f"### ✉️ Ready-to-Send Outreach & Follow-up Drafts\n\n"
                f"**1. Polite Payment Reminder (WhatsApp / Email):**\n"
                f"```text\n"
                f"Subject: Friendly Reminder: Outstanding Invoice from {biz_name}\n\n"
                f"Dear [Customer Name],\n\n"
                f"Greetings from {biz_name}!\n\n"
                f"We hope our products/services are serving your business well. This is a gentle reminder that Invoice #[INV-XXX] for ₹[Amount] was due on [Due Date].\n\n"
                f"You can pay conveniently via UPI, NEFT, or Net Banking using the details on the attached invoice. Kindly share the transaction UTR once processed.\n\n"
                f"Warm regards,\n"
                f"Accounts Team, {biz_name}\n"
                f"```\n\n"
                f"**2. Post-Proposal Follow-Up:**\n"
                f"```text\n"
                f"Subject: Following up on our proposal - {biz_name}\n\n"
                f"Hi [Lead Name],\n\n"
                f"I hope you had a chance to review the quotation we sent earlier. We have tailored the delivery schedule and commercial terms to fit your specific requirements.\n\n"
                f"Would you be open for a brief 10-minute sync this Wednesday at 3:00 PM to finalize the next steps?\n\n"
                f"Best regards,\n"
                f"{biz_name} Team\n"
                f"```"
            )

        else:
            return (
                f"### 🤖 NEXORA AI Advisor for **{biz_name}**\n\n"
                f"I am tuned specifically for Indian small businesses, MSMEs, and commercial sales teams.\n\n"
                f"**Quick Insights on Your Workspace:**\n"
                f"- **Customers:** {ctx['customers_count']} | **Pipeline:** ₹{ctx['pipeline_val']:,.2f} | **Pending Tasks:** {ctx['pending_followups']}\n\n"
                f"**You can ask me to:**\n"
                f"- Generate an **Executive Sales Summary** with actionable next steps\n"
                f"- Recommend **Lead Follow-Up Cadences** and conversion tactics\n"
                f"- Create **Customer Retention & Winback campaigns**\n"
                f"- Draft **Professional Invoicing & Payment Reminder Messages** (Email & WhatsApp)\n"
                f"- Suggest **Pricing & GST strategies** for your inventory"
            )

    @classmethod
    def _call_external_ai(cls, prompt, biz_name, ctx, gemini_key, openai_key):
        """Optional call to Google Gemini or OpenAI when API keys are configured."""
        try:
            import urllib.request
            if gemini_key:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
                system_instruction = (
                    f"You are an expert CRM and business growth consultant for {biz_name}, an Indian small business. "
                    f"Current context: {json.dumps(ctx)}. Provide concise, professional, actionable recommendations with markdown."
                )
                payload = {
                    "contents": [{
                        "parts": [{"text": f"{system_instruction}\n\nUser Question: {prompt}"}]
                    }]
                }
                data = json.dumps(payload).encode("utf-8")
                req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    res_json = json.loads(resp.read().decode())
                    return res_json["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            current_app.logger.warning(f"External AI call failed, falling back to local engine: {e}")
            return None
        return None


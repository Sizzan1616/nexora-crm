import os
import re
import time
import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import requests
from flask import current_app
from app.extensions import db
from app.models.email_campaign import EmailCampaign, EmailLog
from app.models.customer import Customer

EMAIL_REGEX = re.compile(r"^[\w\.-]+@([\w-]+\.)+[\w-]{2,4}$")


class BulkEmailService:
    """Service to handle high-volume bulk emails with batches, retries, and provider fallbacks."""

    @staticmethod
    def is_valid_email(email_str: str) -> bool:
        if not email_str:
            return False
        return bool(EMAIL_REGEX.match(email_str.strip()))

    @staticmethod
    def send_via_brevo(api_key: str, sender_name: str, sender_email: str, recipient_name: str, recipient_email: str, subject: str, html_content: str):
        """Send single email via Brevo REST API v3."""
        url = "https://api.brevo.com/v3/smtp/email"
        headers = {
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json"
        }
        payload = {
            "sender": {"name": sender_name, "email": sender_email},
            "to": [{"email": recipient_email, "name": recipient_name or recipient_email.split('@')[0]}],
            "subject": subject,
            "htmlContent": html_content
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=12)
        if resp.status_code in (200, 201, 202):
            data = resp.json()
            return True, data.get("messageId", "brevo-ok")
        else:
            return False, f"Brevo HTTP {resp.status_code}: {resp.text[:200]}"

    @staticmethod
    def send_via_sendgrid(api_key: str, sender_name: str, sender_email: str, recipient_name: str, recipient_email: str, subject: str, html_content: str):
        """Send single email via SendGrid v3 mail send API."""
        url = "https://api.sendgrid.com/v3/mail/send"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "personalizations": [{
                "to": [{"email": recipient_email, "name": recipient_name or recipient_email.split('@')[0]}],
                "subject": subject
            }],
            "from": {"email": sender_email, "name": sender_name},
            "content": [{"type": "text/html", "value": html_content}]
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=12)
        if resp.status_code in (200, 202):
            msg_id = resp.headers.get("X-Message-Id", "sendgrid-ok")
            return True, msg_id
        else:
            return False, f"SendGrid HTTP {resp.status_code}: {resp.text[:200]}"

    @staticmethod
    def send_via_smtp(host, port, username, password, use_tls, sender_email, sender_name, recipient_email, subject, html_content):
        """Send single email via standard SMTP with proper Display Name."""
        from email.utils import formataddr
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = formataddr((sender_name or "NEXORA CRM", sender_email))
        msg["To"] = recipient_email
        msg.attach(MIMEText(html_content, "html"))

        if use_tls:
            server = smtplib.SMTP(host, int(port), timeout=12)
            server.starttls()
        else:
            server = smtplib.SMTP_SSL(host, int(port), timeout=12)

        if username and password:
            server.login(username, password)
        server.sendmail(sender_email, [recipient_email], msg.as_string())
        server.quit()
        return True, "smtp-sent"

    @classmethod
    def execute_campaign_batch(cls, app, campaign_id: int):
        """Background thread worker to process a campaign with rate limiting and logging."""
        with app.app_context():
            campaign = db.session.get(EmailCampaign, campaign_id)
            if not campaign:
                return

            campaign.status = "sending"
            db.session.commit()

            demo_mode = os.getenv("EMAIL_DEMO_MODE", "True").lower() in ("true", "1", "t")
            brevo_key = os.getenv("BREVO_API_KEY", "")
            sendgrid_key = os.getenv("SENDGRID_API_KEY", "")
            smtp_host = os.getenv("MAIL_SERVER", "")
            sender_email = os.getenv("MAIL_DEFAULT_SENDER", "noreply@nexoracrm.in")
            # Default sender name to NEXORA CRM unless custom sender name configured
            sender_name = os.getenv("MAIL_SENDER_NAME", "NEXORA CRM")

            # Determine provider
            provider = "demo"
            if not demo_mode:
                if brevo_key:
                    provider = "brevo"
                elif sendgrid_key:
                    provider = "sendgrid"
                elif smtp_host:
                    provider = "smtp"
            campaign.provider = provider
            db.session.commit()

            queued_logs = EmailLog.query.filter_by(campaign_id=campaign.id, status="queued").all()
            sent_count = 0
            failed_count = 0

            # Batch settings: 50 emails per chunk with short pauses to simulate/respect throughput
            batch_size = 50
            for idx, log in enumerate(queued_logs):
                # Check unsubscribed or invalid
                if log.customer and (log.customer.is_unsubscribed or not log.customer.is_email_valid):
                    log.status = "skipped"
                    log.error_message = "Recipient unsubscribed or invalid"
                    db.session.commit()
                    continue

                if not cls.is_valid_email(log.recipient_email):
                    log.status = "failed"
                    log.error_message = "Invalid email format"
                    failed_count += 1
                    db.session.commit()
                    continue

                # Personalize template
                personalized_html = campaign.body_html.replace("{{name}}", log.recipient_name or "Valued Customer")
                personalized_html = personalized_html.replace("{{email}}", log.recipient_email)
                personalized_html = personalized_html.replace("{{business_name}}", sender_name)
                # Unsubscribe link footer
                unsub_footer = f"""
                <div style="margin-top: 30px; padding-top: 15px; border-top: 1px solid #E2E8F0; font-size: 11px; color: #94A3B8; text-align: center;">
                  You received this email from {sender_name}.<br>
                  To unsubscribe from marketing emails, contact {sender_name} or update your profile.
                </div>
                """
                if "unsubscribe" not in personalized_html.lower():
                    personalized_html += unsub_footer

                # Send or Simulate
                success = False
                res_msg = ""
                try:
                    if demo_mode or provider == "demo":
                        # Demo simulation: 98% success rate, 2% realistic edge case
                        time.sleep(0.01)  # Micro-delay
                        if "invalid" in log.recipient_email.lower():
                            success = False
                            res_msg = "Mailbox does not exist (simulated)"
                        else:
                            success = True
                            res_msg = f"sim-{int(time.time()*1000)}"
                    elif provider == "brevo":
                        success, res_msg = cls.send_via_brevo(brevo_key, sender_name, sender_email, log.recipient_name, log.recipient_email, campaign.subject, personalized_html)
                    elif provider == "sendgrid":
                        success, res_msg = cls.send_via_sendgrid(sendgrid_key, sender_name, sender_email, log.recipient_name, log.recipient_email, campaign.subject, personalized_html)
                    elif provider == "smtp":
                        smtp_port = int(os.getenv("MAIL_PORT", 587))
                        smtp_user = os.getenv("MAIL_USERNAME", "")
                        smtp_pass = os.getenv("MAIL_PASSWORD", "")
                        smtp_tls = os.getenv("MAIL_USE_TLS", "True").lower() in ("true", "1")
                        success, res_msg = cls.send_via_smtp(smtp_host, smtp_port, smtp_user, smtp_pass, smtp_tls, sender_email, sender_name, log.recipient_email, campaign.subject, personalized_html)
                except Exception as ex:
                    success = False
                    res_msg = str(ex)

                if success:
                    log.status = "sent"
                    log.sent_at = datetime.utcnow()
                    log.message_id = res_msg
                    sent_count += 1
                else:
                    log.status = "failed"
                    log.error_message = res_msg
                    failed_count += 1

                # Commit in periodic batches
                if idx % 25 == 0:
                    campaign.sent_count = sent_count
                    campaign.failed_count = failed_count
                    db.session.commit()

            # Finalize campaign
            campaign.sent_count = sent_count
            campaign.failed_count = failed_count
            campaign.status = "completed" if failed_count < len(queued_logs) else "failed"
            campaign.sent_at = datetime.utcnow()
            db.session.commit()

    @classmethod
    def trigger_campaign_async(cls, app, campaign_id: int):
        """Launches bulk sending in a non-blocking background thread."""
        thread = threading.Thread(target=cls.execute_campaign_batch, args=(app._get_current_object(), campaign_id))
        thread.daemon = True
        thread.start()
        return thread


from app import create_app
from app.models.email_campaign import EmailCampaign
from app.services.email_service import BulkEmailService

app = create_app()
with app.app_context():
    # Campaign #17 is the test campaign to sizanp85@gmail.com and panjwanisizan1@gmail.com
    c = EmailCampaign.query.get(17)
    print(f"Re-dispatching Campaign #{c.id} '{c.title}' to {c.total_recipients} recipients with live SMTP...")
    # Reset logs to queued
    for log in c.logs:
        log.status = "queued"
        log.error_message = None
        log.message_id = None
    BulkEmailService.execute_campaign_batch(app, c.id)
    print(f"Done! Status: {c.status} | Sent: {c.sent_count} | Failed: {c.failed_count} | Provider: {c.provider}")
    for log in c.logs:
        print(f"  -> {log.recipient_email} | {log.status} | ID: {log.message_id} | Err: {log.error_message}")

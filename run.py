import os
import click
from datetime import datetime, date, timedelta
from decimal import Decimal
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.customer import Customer
from app.models.lead import Lead
from app.models.followup import FollowUp
from app.models.product import Product
from app.models.order import Order, OrderItem
from app.models.invoice import Invoice, InvoiceItem
from app.models.support_ticket import SupportTicket

app = create_app(os.getenv("FLASK_ENV", "development"))


@app.cli.command("init-db")
def init_db():
    """Initialize database tables."""
    db.create_all()
    click.echo("[OK] Database tables initialized successfully.")


@app.cli.command("create-admin")
@click.option("--name", default="Super Admin", prompt=True, help="Admin Full Name")
@click.option("--email", prompt=True, help="Admin Email")
@click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True, help="Admin Password")
def create_admin(name, email, password):
    """Create a platform administrator account."""
    email_clean = email.lower().strip()
    existing = User.query.filter_by(email=email_clean).first()
    if existing:
        click.echo(f"Error: A user with email '{email_clean}' already exists.")
        return

    admin_user = User(
        full_name=name.strip(),
        business_name="Platform Administration",
        email=email_clean,
        role="admin",
        is_active=True
    )
    admin_user.set_password(password)
    db.session.add(admin_user)
    db.session.commit()
    click.echo(f"[OK] Platform administrator '{email_clean}' successfully created.")


@app.cli.command("seed-demo")
def seed_demo():
    """Seed comprehensive realistic demonstration data for Indian MSME presentation."""
    click.echo("Seeding demo data...")
    db.create_all()

    # 1. Ensure Admin exists
    admin_email = "admin@nexoracrm.in"
    admin = User.query.filter_by(email=admin_email).first()
    if not admin:
        admin = User(
            full_name="Rajesh Sharma",
            business_name="SmartCRM Central HQ",
            email=admin_email,
            role="admin",
            is_active=True
        )
        admin.set_password("Admin@12345")
        db.session.add(admin)

    # 2. Client Business User (e.g. Apex Electricals & Automation, Pune)
    client_email = "demo@apexelectricals.in"
    client = User.query.filter_by(email=client_email).first()
    if not client:
        client = User(
            full_name="Vikram Patil",
            business_name="Apex Electricals & Automation",
            email=client_email,
            phone="+91 98230 45678",
            gst_number="27AAACA1234A1Z5",
            business_address="Plot 42, MIDC Industrial Area, Bhosari, Pune - 411026, Maharashtra",
            role="client",
            is_active=True
        )
        client.set_password("Demo@12345")
        db.session.add(client)
        db.session.flush()

    biz_id = client.id

    # 3. Seed Products
    existing_products = Product.query.filter_by(business_id=biz_id).count()
    if existing_products == 0:
        sample_products = [
            Product(
                business_id=biz_id,
                name="Industrial Variable Frequency Drive (VFD) 15kW",
                sku="VFD-15KW-IND",
                category="Industrial Drives",
                price=Decimal("42500.00"),
                stock_quantity=14,
                low_stock_threshold=5,
                description="Heavy duty 3-phase AC motor inverter for factory automation."
            ),
            Product(
                business_id=biz_id,
                name="Smart Programmable Logic Controller (PLC) Kit",
                sku="PLC-MOD-24V",
                category="Automation",
                price=Decimal("28900.00"),
                stock_quantity=3,  # Low stock trigger!
                low_stock_threshold=5,
                description="Modular 24V DC PLC controller with Ethernet and Modbus RTU."
            ),
            Product(
                business_id=biz_id,
                name="Energy Monitoring IoT Gateway",
                sku="IOT-EN-GW-4G",
                category="IoT Devices",
                price=Decimal("15600.00"),
                stock_quantity=22,
                low_stock_threshold=6,
                description="4G cellular telemetry gateway for commercial power monitoring."
            ),
            Product(
                business_id=biz_id,
                name="Digital Multimeter & Calibrator",
                sku="DMM-PRO-CAL",
                category="Testing Tools",
                price=Decimal("8400.00"),
                stock_quantity=18,
                low_stock_threshold=4,
                description="True RMS high-precision diagnostic meter."
            ),
            Product(
                business_id=biz_id,
                name="Heavy Duty Contactor 65A 3-Pole",
                sku="CON-65A-3P",
                category="Switchgear",
                price=Decimal("3800.00"),
                stock_quantity=2,  # Low stock trigger!
                low_stock_threshold=8,
                description="AC-3 rated electric motor contactor."
            )
        ]
        db.session.add_all(sample_products)
        db.session.flush()

    # 4. Seed Customers
    existing_customers = Customer.query.filter_by(business_id=biz_id).count()
    if existing_customers == 0:
        c1 = Customer(
            business_id=biz_id,
            name="Ananya Deshmukh",
            company="Precision Machining Works",
            email="ananya@precisionmachining.com",
            phone="+91 97654 32101",
            address="Plot 18, Chakan Industrial Phase 2, Pune",
            status="Active",
            notes="Regular client since 2024. Pays within 15 days via RTGS."
        )
        c2 = Customer(
            business_id=biz_id,
            name="Rohan Singhania",
            company="Singhania Textiles Ltd",
            email="rohan.s@singhaniagroup.in",
            phone="+91 98112 99887",
            address="Textile Park, Ring Road, Surat, Gujarat",
            status="Active",
            notes="Interested in full plant IoT automation overhaul."
        )
        c3 = Customer(
            business_id=biz_id,
            name="Kavita Nair",
            company="Kaveri Food Processing Co",
            email="kavita.nair@kaverifoods.co.in",
            phone="+91 94471 23456",
            address="Kochi Special Economic Zone, Kakkanad, Kerala",
            status="Active",
            notes="Requires stainless steel enclosure enclosures for all panels."
        )
        c4 = Customer(
            business_id=biz_id,
            name="Deepak Verma",
            company="Zenith Packaging Solutions",
            email="dverma@zenithpack.in",
            phone="+91 98990 11223",
            address="Sector 58, Industrial Corridor, Noida, UP",
            status="Lead",
            notes="Evaluating quotations for 5 packaging line drives."
        )
        db.session.add_all([c1, c2, c3, c4])
        db.session.flush()

        # 5. Seed Leads
        leads = [
            Lead(
                business_id=biz_id,
                customer_id=c4.id,
                name="Deepak Verma",
                company="Zenith Packaging Solutions",
                email="dverma@zenithpack.in",
                phone="+91 98990 11223",
                source="Website",
                stage="Proposal",
                deal_value=Decimal("212500.00"),
                priority="High",
                expected_close_date=date.today() + timedelta(days=12),
                notes="Sent proposal for 5 VFD units and installation commissioning."
            ),
            Lead(
                business_id=biz_id,
                customer_id=c2.id,
                name="Rohan Singhania",
                company="Singhania Textiles Ltd",
                email="rohan.s@singhaniagroup.in",
                phone="+91 98112 99887",
                source="Referral",
                stage="Qualified",
                deal_value=Decimal("175000.00"),
                priority="High",
                expected_close_date=date.today() + timedelta(days=20),
                notes="Technical scope finalized. Awaiting commercial director clearance."
            ),
            Lead(
                business_id=biz_id,
                name="Amitabh Sen",
                company="Bengal Plastic Extrusions",
                email="amitabh.sen@bengalplastic.com",
                phone="+91 98300 55443",
                source="Exhibition",
                stage="Contacted",
                deal_value=Decimal("85000.00"),
                priority="Medium",
                expected_close_date=date.today() + timedelta(days=35),
                notes="Met at Elecrama Exhibition. Interested in smart power monitoring."
            ),
            Lead(
                business_id=biz_id,
                customer_id=c1.id,
                name="Ananya Deshmukh",
                company="Precision Machining Works",
                email="ananya@precisionmachining.com",
                phone="+91 97654 32101",
                source="WhatsApp",
                stage="Won",
                deal_value=Decimal("148000.00"),
                priority="High",
                expected_close_date=date.today() - timedelta(days=5),
                notes="Closed deal for assembly line retrofitting. Order executed!"
            )
        ]
        db.session.add_all(leads)
        db.session.flush()

        # 6. Seed FollowUps
        followups = [
            FollowUp(
                business_id=biz_id,
                customer_id=c4.id,
                lead_id=leads[0].id,
                title="Send revised quotation with 3-year warranty option",
                description="Client requested extended warranty terms on the 5 VFDs.",
                due_at=datetime.utcnow() + timedelta(days=1, hours=4),
                priority="High",
                status="Pending"
            ),
            FollowUp(
                business_id=biz_id,
                customer_id=c2.id,
                lead_id=leads[1].id,
                title="Call procurement manager for purchase order update",
                description="Follow up on commercial approval from Surat management.",
                due_at=datetime.utcnow() + timedelta(days=2, hours=2),
                priority="Medium",
                status="Pending"
            ),
            FollowUp(
                business_id=biz_id,
                customer_id=c3.id,
                title="Collect payment for overdue Invoice #INV-202610-001",
                description="Overdue invoice follow up call with finance department.",
                due_at=datetime.utcnow() - timedelta(days=1, hours=3),  # Overdue!
                priority="High",
                status="Pending"
            ),
            FollowUp(
                business_id=biz_id,
                customer_id=c1.id,
                title="Installation inspection signoff and customer feedback",
                description="Completed on-site commissioning with chief engineer.",
                due_at=datetime.utcnow() - timedelta(days=3),
                priority="Medium",
                status="Completed"
            )
        ]
        db.session.add_all(followups)
        db.session.flush()

        # 7. Seed Orders
        p1 = Product.query.filter_by(business_id=biz_id).first()
        ord1 = Order(
            business_id=biz_id,
            customer_id=c1.id,
            order_number="ORD-261024-9A4B",
            order_date=datetime.utcnow() - timedelta(days=6),
            total_amount=Decimal("85000.00"),
            payment_status="Paid",
            order_status="Completed",
            notes="Dispatched via BlueDart Surface. Delivered and acknowledged."
        )
        db.session.add(ord1)
        db.session.flush()

        item1 = OrderItem(
            order_id=ord1.id,
            product_id=p1.id if p1 else None,
            product_name=p1.name if p1 else "VFD 15kW Drive",
            quantity=2,
            unit_price=Decimal("42500.00"),
            subtotal=Decimal("85000.00")
        )
        db.session.add(item1)

        ord2 = Order(
            business_id=biz_id,
            customer_id=c3.id,
            order_number="ORD-261018-7F12",
            order_date=datetime.utcnow() - timedelta(days=12),
            total_amount=Decimal("57800.00"),
            payment_status="Pending",
            order_status="Processing",
            notes="Goods ready for dispatch upon 50% advance confirmation."
        )
        db.session.add(ord2)
        db.session.flush()

        item2 = OrderItem(
            order_id=ord2.id,
            product_name="Smart Programmable Logic Controller (PLC) Kit",
            quantity=2,
            unit_price=Decimal("28900.00"),
            subtotal=Decimal("57800.00")
        )
        db.session.add(item2)

        # 8. Seed Invoices
        inv1 = Invoice(
            business_id=biz_id,
            customer_id=c1.id,
            invoice_number="INV-202610-A101",
            issue_date=date.today() - timedelta(days=10),
            due_date=date.today() + timedelta(days=5),
            subtotal=Decimal("85000.00"),
            tax_rate=Decimal("18.00"),
            tax_amount=Decimal("15300.00"),
            total_amount=Decimal("100300.00"),
            status="Paid",
            notes="Payment received via RTGS (UTR: HDFC89127419). Thank you for your business."
        )
        db.session.add(inv1)
        db.session.flush()

        inv_item1 = InvoiceItem(
            invoice_id=inv1.id,
            description="Industrial Variable Frequency Drive (VFD) 15kW (HSN: 8504)",
            quantity=2,
            unit_price=Decimal("42500.00"),
            total=Decimal("85000.00")
        )
        db.session.add(inv_item1)

        inv2 = Invoice(
            business_id=biz_id,
            customer_id=c3.id,
            invoice_number="INV-202610-B202",
            issue_date=date.today() - timedelta(days=20),
            due_date=date.today() - timedelta(days=2),  # Overdue!
            subtotal=Decimal("57800.00"),
            tax_rate=Decimal("18.00"),
            tax_amount=Decimal("10404.00"),
            total_amount=Decimal("68204.00"),
            status="Pending",
            notes="Please remit via NEFT/RTGS to our ICICI Bank current account."
        )
        db.session.add(inv2)
        db.session.flush()

        inv_item2 = InvoiceItem(
            invoice_id=inv2.id,
            description="Smart Programmable Logic Controller (PLC) Kit (HSN: 8537)",
            quantity=2,
            unit_price=Decimal("28900.00"),
            total=Decimal("57800.00")
        )
        db.session.add(inv_item2)

        # 9. Seed Support Ticket
        t1 = SupportTicket(
            business_id=biz_id,
            created_by=biz_id,
            subject="Question regarding GST e-Invoicing export format",
            category="Billing",
            priority="Medium",
            description="Can we add HSN/SAC codes alongside each invoice line item for GSTR-1 matching?",
            status="Resolved",
            admin_response="Yes! HSN code descriptions can be included in the invoice line item description. We are also preparing a direct JSON export in our next quarterly release.",
            created_at=datetime.utcnow() - timedelta(days=4)
        )
        t2 = SupportTicket(
            business_id=biz_id,
            created_by=biz_id,
            subject="Requesting multi-currency support for Gulf exports",
            category="Feature Request",
            priority="Low",
            description="We are beginning export shipments to Dubai (AED). Can we select foreign currencies on quotation printouts?",
            status="In Progress",
            admin_response="Our engineering team has scheduled multi-currency billing for Q1 2027.",
            created_at=datetime.utcnow() - timedelta(days=1)
        )
        db.session.add_all([t1, t2])

    db.session.commit()
    click.echo("[OK] Demonstration database successfully seeded with realistic Indian MSME records.")
    click.echo("\n--- Demo Credentials ---")
    click.echo("Admin Portal:  admin@nexoracrm.in        / Admin@12345")
    click.echo("Client Portal: demo@apexelectricals.in / Demo@12345")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)


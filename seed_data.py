"""
NEXORA CRM - Comprehensive Demo Seed Data Script
=================================================
Generates realistic Indian MSME demo data for NEXORA CRM.

Usage:
    python seed_data.py           # Idempotent: only creates missing records
    python seed_data.py --reset   # Drop all tables and recreate from scratch
"""

import argparse
import random
import sys
from datetime import datetime, timedelta, date
from decimal import Decimal

# ---------------------------------------------------------------------------
# App bootstrap
# ---------------------------------------------------------------------------
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.customer import Customer
from app.models.lead import Lead
from app.models.product import Product
from app.models.order import Order, OrderItem
from app.models.invoice import Invoice, InvoiceItem
from app.models.followup import FollowUp
from app.models.support_ticket import SupportTicket
from app.models.email_campaign import EmailCampaign, EmailLog
from app.models.subscription_payment import SubscriptionPayment, Notification, ActivityLog

# Fixed random seed for reproducibility
random.seed(42)

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------
NOW = datetime.utcnow()


def days_ago(n):
    return NOW - timedelta(days=n)


def days_from_now(n):
    return NOW + timedelta(days=n)


def rdate(start_days_ago, end_days_ago=0):
    """Return a random datetime between start_days_ago and end_days_ago from now."""
    lo, hi = min(start_days_ago, end_days_ago), max(start_days_ago, end_days_ago)
    offset = random.randint(lo, hi)
    return NOW - timedelta(days=offset, hours=random.randint(0, 23), minutes=random.randint(0, 59))


def rdate_future(start_days=1, end_days=60):
    offset = random.randint(start_days, end_days)
    return NOW + timedelta(days=offset)


def pick(*args):
    return random.choice(args)


# ---------------------------------------------------------------------------
# Static data pools
# ---------------------------------------------------------------------------

INDIAN_FIRST_NAMES = [
    "Rajesh", "Priya", "Suresh", "Anita", "Vijay", "Kavita", "Mahesh", "Sunita",
    "Ramesh", "Geeta", "Dinesh", "Rekha", "Sunil", "Pooja", "Anil", "Meena",
    "Prakash", "Sangita", "Deepak", "Jyoti", "Santosh", "Asha", "Yogesh", "Nisha",
    "Nikhil", "Divya", "Ajay", "Sonal", "Ravi", "Kamla", "Amit", "Reena",
    "Kapil", "Swati", "Harish", "Lata", "Mukesh", "Bhavna", "Hitesh", "Payal",
    "Tejas", "Rupal", "Chirag", "Foram", "Nilesh", "Hiral", "Vishal", "Kiran",
    "Pradeep", "Manisha", "Girish", "Varsha", "Hemant", "Usha", "Bharat", "Sarla",
]

INDIAN_LAST_NAMES = [
    "Patel", "Shah", "Mehta", "Joshi", "Desai", "Kumar", "Singh", "Sharma",
    "Gupta", "Verma", "Agarwal", "Mishra", "Reddy", "Nair", "Pillai", "Iyer",
    "Rao", "Kulkarni", "Jain", "Pandey", "Tiwari", "Sinha", "Chopra", "Khanna",
    "Malhotra", "Bose", "Chatterjee", "Mukherjee", "Das", "Roy", "Ghosh", "Dey",
    "Patil", "Jadhav", "Shinde", "More", "Pawar", "Bhosale", "Chavan", "Mane",
]

CITIES = [
    ("Mumbai", "Maharashtra", "400"),
    ("Delhi", "Delhi", "110"),
    ("Pune", "Maharashtra", "411"),
    ("Bengaluru", "Karnataka", "560"),
    ("Ahmedabad", "Gujarat", "380"),
    ("Surat", "Gujarat", "395"),
    ("Jaipur", "Rajasthan", "302"),
    ("Chennai", "Tamil Nadu", "600"),
    ("Hyderabad", "Telangana", "500"),
    ("Kolkata", "West Bengal", "700"),
]

AREAS = {
    "Mumbai": ["Andheri West", "Bandra Kurla Complex", "Vikhroli Industrial Area", "Dharavi MSME Cluster", "Turbhe MIDC", "Bhiwandi Warehouse Zone"],
    "Delhi": ["Okhla Industrial Phase I", "Naraina Industrial Area", "Mayapuri", "Wazirpur", "Lawrence Road Ind Area", "Rohini Sector 5"],
    "Pune": ["Hinjewadi Phase 1", "Chakan MIDC", "Bhosari MIDC", "Pimpri-Chinchwad MIDC", "Ranjangaon MIDC", "Shirwal Industrial"],
    "Bengaluru": ["Peenya Industrial Estate", "Electronic City Phase 2", "Bommasandra KIADB", "Jigani Industrial Area", "Whitefield Tech Park"],
    "Ahmedabad": ["GIDC Naroda", "Vatva GIDC", "Changodar Industrial Estate", "Odhav GIDC", "Sanand Industrial Hub"],
    "Surat": ["SURAT GIDC Sachin", "Pandesara Industrial", "Ichhapore GIDC", "Kim Industrial Estate"],
    "Jaipur": ["Sitapura Industrial Area", "Kukas Industrial Zone", "Vishwakarma Ind Area", "Bindayaka RIICO"],
    "Chennai": ["Ambattur Industrial Estate", "Guindy Industrial Estate", "Siruseri IT Park", "Manali SIPCOT"],
    "Hyderabad": ["Nacharam Industrial Area", "Balanagar Industrial Hub", "Pashamylaram TGIIC", "Jeedimetla Industrial"],
    "Kolkata": ["Dankuni Industrial Complex", "Falta SEZ", "Kalyani Industrial Park", "Saltlake Sector V"],
}

COMPANY_SUFFIXES = [
    "Industries Pvt. Ltd.", "Engineering Works", "Traders & Suppliers",
    "Enterprises", "Components Pvt. Ltd.", "Solutions Ltd.", "Manufacturing Co.",
    "Industries", "Automation Pvt. Ltd.", "Services Pvt. Ltd.", "& Associates",
    "Tech Solutions", "Infra Pvt. Ltd.", "Commercial Pvt. Ltd.",
]

SOURCES = ["WhatsApp", "Website", "Referral", "Cold Call", "Exhibition", "LinkedIn", "Trade Portal"]

LEAD_STAGES_DIST = (
    ["New"] * 12 + ["Contacted"] * 15 + ["Qualified"] * 12 +
    ["Proposal"] * 10 + ["Won"] * 8 + ["Lost"] * 3
)

FOLLOWUP_TITLES = [
    "Send product catalog", "Follow up on quotation", "Schedule site visit",
    "Collect advance payment", "Demo presentation call", "Invoice payment reminder",
    "Renewal discussion", "Contract signing follow-up", "Post-sale check-in",
    "Credit limit review", "New product introduction", "Reference / testimonial request",
    "Complaint resolution follow-up", "Stock replenishment reminder",
    "Annual contract renewal", "Technical support follow-up",
]

TICKET_SUBJECTS_APEX = [
    ("Invoice PDF download not working", "Technical", "High", "Open",
     "I am unable to download the invoice PDF for invoice #AEA-INV-0023. The page shows a blank screen after clicking download.",
     None),
    ("GST number not reflecting on invoice", "Technical", "Medium", "In Progress",
     "My GST number 27AAACA1234A1Z5 is not showing on the generated invoices. This is causing compliance issues.",
     "We have identified the issue with the GST field rendering on invoice templates. A fix is being tested and will be deployed within 48 hours."),
    ("Request to upgrade from Growth to Business plan", "Billing", "Medium", "Resolved",
     "We want to upgrade our subscription from Growth Pro (monthly) to Business Scale (yearly). Please assist.",
     "Your account has been flagged for upgrade. Please visit the Subscription page and select Business Scale Yearly. The prorated credit will be applied automatically."),
    ("Bulk import customers from Excel - feature request", "Feature", "Low", "Closed",
     "We have 200+ customers in an Excel sheet and would like to bulk import them. Is there a CSV import feature planned?",
     "Thank you for the feedback. Bulk CSV import is on our Q1 2027 roadmap. We will notify you as soon as it is available."),
    ("WhatsApp integration for follow-up reminders", "Feature", "Low", "Open",
     "It would be very useful if the follow-up reminders could be sent via WhatsApp Business API. Many of our clients prefer WhatsApp.",
     None),
]

TEXTILE_TICKET_SUBJECTS = [
    ("Unable to send email campaign - SMTP error", "Technical", "High", "In Progress",
     "When I try to send an email campaign, I get an SMTP authentication error. I have set up my credentials correctly.",
     "Our team is investigating the SMTP relay issue on the demo provider. Please use the Brevo provider as a workaround for now."),
]

# ---------------------------------------------------------------------------
# Data generation helpers
# ---------------------------------------------------------------------------

def make_name():
    return f"{random.choice(INDIAN_FIRST_NAMES)} {random.choice(INDIAN_LAST_NAMES)}"


def make_phone():
    prefix = random.choice(["98", "97", "96", "95", "90", "91", "88", "87", "86", "85", "78", "77"])
    mid = str(random.randint(100, 999))
    end = str(random.randint(10000, 99999))
    return f"+91 {prefix}{mid} {end}"


def make_email(name, domain):
    slug = name.lower().replace(" ", ".").replace("&", "").replace(",", "")
    return f"{slug}@{domain}"


def make_company(city=None):
    fn = random.choice(INDIAN_LAST_NAMES)
    suffix = random.choice(COMPANY_SUFFIXES)
    if city and random.random() < 0.4:
        return f"{fn} {city} {suffix}"
    return f"{fn} {suffix}"


def make_address(city):
    state_pin = next((s, p) for c, s, p in CITIES if c == city)
    area = random.choice(AREAS.get(city, [f"{city} Industrial Area"]))
    pin = state_pin[1] + str(random.randint(100, 999))
    return f"{area}, {city} - {pin}, {state_pin[0]}"


def make_gst(state_code="27"):
    pan = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=5))
    num = "".join(random.choices("0123456789", k=4))
    return f"{state_code}{pan}{num}A1Z5"


def order_number(prefix, idx):
    return f"{prefix}-ORD-{str(idx).zfill(4)}"


def invoice_number(prefix, idx):
    return f"{prefix}-INV-{str(idx).zfill(4)}"


# ---------------------------------------------------------------------------
# Seed functions
# ---------------------------------------------------------------------------

def seed_users():
    print("\n[*] Seeding users...")

    # Admin
    admin = User.query.filter_by(email="admin@nexoracrm.in").first()
    if not admin:
        admin = User(
            full_name="Vikramaditya Singhania",
            business_name="NEXORA CRM Technologies",
            email="admin@nexoracrm.in",
            role="admin",
            is_active=True,
            phone="+91 98200 12345",
            plan="business",
            subscription_status="active",
            max_customers=999999,
            max_invoices=999999,
        )
        admin.set_password("Admin@12345")
        db.session.add(admin)
        db.session.commit()
        print("    [+] Admin: admin@nexoracrm.in / Admin@12345")
    else:
        # Ensure role is correct
        admin.role = "admin"
        admin.business_name = "NEXORA CRM Technologies"
        db.session.commit()
        print("    [~] Admin already exists, role ensured.")

    # Primary demo client - Apex Electricals
    apex = User.query.filter_by(email="demo@apexelectricals.in").first()
    if not apex:
        apex = User(
            full_name="Rajesh Patel",
            business_name="Apex Electricals & Automation Pvt. Ltd.",
            email="demo@apexelectricals.in",
            role="client",
            is_active=True,
            phone="+91 98450 78910",
            gst_number="27AAACA1234A1Z5",
            business_address="Gala #14, Hinjewadi Phase 1 MIDC, Pune - 411057, Maharashtra",
            plan="growth",
            plan_billing_cycle="monthly",
            subscription_status="active",
            subscription_end_date=days_from_now(5),   # 5 days left – triggers reminder banner
            max_customers=1000,
            max_invoices=500,
        )
        apex.set_password("Demo@12345")
        db.session.add(apex)
        db.session.commit()
        print("    [+] Client: demo@apexelectricals.in / Demo@12345  (Growth Pro)")
    else:
        print("    [~] Apex Electricals client already exists.")

    # Secondary demo client - Sharma Textiles
    sharma = User.query.filter_by(email="priya@sharmatextiles.in").first()
    if not sharma:
        sharma = User(
            full_name="Priya Sharma",
            business_name="Sharma Textile Exports Mumbai",
            email="priya@sharmatextiles.in",
            role="client",
            is_active=True,
            phone="+91 98210 55667",
            gst_number="27BBBCS5678B1Z3",
            business_address="Plot 22, Bhiwandi Warehouse Zone, Mumbai - 421302, Maharashtra",
            plan="starter",
            plan_billing_cycle="monthly",
            subscription_status="active",
            subscription_end_date=days_from_now(28),
            max_customers=200,
            max_invoices=100,
        )
        sharma.set_password("Client@12345")
        db.session.add(sharma)
        db.session.commit()
        print("    [+] Client: priya@sharmatextiles.in / Client@12345  (Starter)")
    else:
        print("    [~] Sharma Textiles client already exists.")

    # 4 extra tenants for admin overview
    extra_tenants = [
        ("Kavita Nair", "Nair Precision Engineering Coimbatore", "kavita@nairprecision.in",
         "+91 97890 11223", "33CCCCN4321C1Z7", "starter", "monthly", True, 90),
        ("Arjun Mehta", "Mehta Steel Fabricators Surat", "arjun@mehtasteel.co.in",
         "+91 98111 44556", "24DDDMA6789D1Z2", "business", "yearly", True, 300),
        ("Harish Reddy", "Reddy Solar Systems Hyderabad", "harish@reddysolar.in",
         "+91 97654 77889", "36EEERH3456E1Z8", "free", "monthly", True, 365),
        ("Manish Agarwal", "Agarwal Fasteners Delhi", "manish@agarwalfasteners.in",
         "+91 98765 00112", "07FFFAM1234F1Z4", "starter", "monthly", False, -15),
    ]
    for fn, bn, em, ph, gst, plan, cycle, active, end_days in extra_tenants:
        t = User.query.filter_by(email=em).first()
        if not t:
            t = User(
                full_name=fn,
                business_name=bn,
                email=em,
                role="client",
                is_active=active,
                phone=ph,
                gst_number=gst,
                plan=plan,
                plan_billing_cycle=cycle,
                subscription_status="active" if active else "expired",
                subscription_end_date=days_from_now(end_days),
                max_customers=100 if plan == "starter" else (25 if plan == "free" else 999999),
                max_invoices=50 if plan == "starter" else (10 if plan == "free" else 999999),
            )
            t.set_password("Tenant@12345")
            db.session.add(t)
    db.session.commit()
    print("    [+] Extra tenants seeded (4).")

    return admin, apex, sharma


# ---------------------------------------------------------------------------
# APEX ELECTRICALS seed helpers
# ---------------------------------------------------------------------------

def seed_apex_customers(apex_id):
    print("\n[*] Seeding Apex Electricals customers (60+)...")
    existing_count = Customer.query.filter_by(business_id=apex_id).count()
    if existing_count >= 60:
        print(f"    [~] Already {existing_count} customers, skipping.")
        return Customer.query.filter_by(business_id=apex_id).all()

    # Detailed hand-crafted top customers (key accounts)
    key_accounts = [
        ("Sunil Gavaskar Industries", "sunil.gavaskar@sgindustries.in",
         "+91 98221 44556", "Bhosari MIDC, Pune", "Pune", "Active", False, True),
        ("Kirloskar Oil Engines - Vendor Desk", "procure@kirloskar-vendor.in",
         "+91 99230 77889", "Shivajinagar, Pune", "Pune", "Active", False, True),
        ("Bharat Forge Subcontractor Cell", "procurement@bforge-sub.in",
         "+91 98900 11223", "Mundhwa Industrial Area, Pune", "Pune", "Active", False, True),
        ("Tata Motors Ancillary Unit 4", "ancillary4@tatamotors-supply.in",
         "+91 97654 33221", "Pimpri-Chinchwad MIDC, Pune", "Pune", "Active", False, True),
        ("Mahindra Heavy Auto Components", "store@mahindra-hac.in",
         "+91 98212 99001", "Chakan MIDC, Pune", "Pune", "Active", False, True),
        ("Godrej Tooling Spares Corp", "orders@godrejtoolingspares.in",
         "+91 98765 44112", "Vikhroli Industrial Area, Mumbai", "Mumbai", "Active", False, True),
        ("Reliance Infra Power Plant #2", "reliance.dahanu@relinfra.co.in",
         "+91 98333 11224", "Dahanu, Mumbai - 401602, Maharashtra", "Mumbai", "Active", False, True),
        ("L&T Hydrocarbon Engineering Spares", "purchase.hydro@lnt-heavy.co.in",
         "+91 98200 44551", "Powai, Mumbai - 400076, Maharashtra", "Mumbai", "Active", False, True),
        ("Thermax Boiler Automation Unit", "automation.cell@thermaxglobal.in",
         "+91 99211 88772", "Chinchwad, Pune - 411019, Maharashtra", "Pune", "Active", False, True),
        ("Suzlon Energy Generator Spares", "wind.supply@suzlon-spares.co.in",
         "+91 98110 99887", "Hadapsar, Pune - 411028, Maharashtra", "Pune", "Active", False, True),
        ("Crompton Greaves Switchgear Vendors", "cg.procure@cgglobal-parts.in",
         "+91 98450 33211", "Kanjurmarg, Mumbai - 400042, Maharashtra", "Mumbai", "Active", False, True),
        ("Bajaj Auto Assembly Line Spares", "chakan.spares@bajajauto-sub.in",
         "+91 98600 77112", "Akurdi, Pune - 411035, Maharashtra", "Pune", "Active", False, True),
        ("Siemens India Regional Office", "siemens.pune@siemens-india.co.in",
         "+91 97700 55443", "Viman Nagar, Pune - 411014, Maharashtra", "Pune", "Active", False, True),
        ("ABB India Automation Division", "abb.pune@abb-india.co.in",
         "+91 98230 66778", "Peenya Industrial Estate, Bengaluru - 560058, Karnataka", "Bengaluru", "Active", False, True),
        ("Havells India Sales Office", "havells.gurgaon@havells-dealer.in",
         "+91 98110 33221", "Okhla Industrial Phase I, Delhi - 110020, Delhi", "Delhi", "Active", False, True),
        ("Polycab Cables Regional Hub", "polycab.ahmd@polycab-dealer.in",
         "+91 97890 44556", "GIDC Naroda, Ahmedabad - 382330, Gujarat", "Ahmedabad", "Active", False, True),
        ("Larsen & Toubro Electrical Div", "lt.electrical@ltets.co.in",
         "+91 98200 77665", "Powai, Mumbai - 400072, Maharashtra", "Mumbai", "Active", False, True),
        ("Schneider Electric India Sales", "schneider.pune@se-india.in",
         "+91 97654 11223", "Magarpatta City, Pune - 411013, Maharashtra", "Pune", "Active", False, True),
        ("Indo Gulf Fertilizers Plant", "elec.dept@indogulf-plant.in",
         "+91 98111 55443", "GIDC Sachana, Ahmedabad - 382165, Gujarat", "Ahmedabad", "Active", False, True),
        ("Chennai Metro Rail Ltd Procurement", "procure@chennaimetro-spares.in",
         "+91 98400 22334", "Ambattur Industrial Estate, Chennai - 600058, Tamil Nadu", "Chennai", "Active", False, True),
    ]

    created_customers = []
    for (c_name, c_email, c_phone, c_addr, c_city, c_stat, c_unsub, is_email_valid) in key_accounts:
        ex = Customer.query.filter_by(business_id=apex_id, email=c_email).first()
        if not ex:
            co = c_name.split(" ")[0] + " " + c_name.split(" ")[1] if len(c_name.split(" ")) > 1 else c_name
            c = Customer(
                business_id=apex_id,
                name=c_name,
                email=c_email,
                phone=c_phone,
                company=c_name,
                address=c_addr,
                status=c_stat,
                is_unsubscribed=c_unsub,
                is_email_valid=is_email_valid,
                notes=f"Key account - {c_city} region. Established relationship.",
            )
            db.session.add(c)
            created_customers.append(c)
    db.session.commit()

    # Generate remaining bulk customers to reach 60+
    target = 62
    cur_count = Customer.query.filter_by(business_id=apex_id).count()
    idx = cur_count + 1
    bulk_customers = []
    while Customer.query.filter_by(business_id=apex_id).count() < target:
        city_name, state, pin_prefix = random.choice(CITIES)
        name = make_name()
        email_domain = random.choice([
            "gmail.com", "yahoo.in", "rediffmail.com",
            "apexvendor.in", "industrialsupply.co.in", "msmeindia.in"
        ])
        email = f"{name.lower().replace(' ', '.').replace(',', '')}{idx}@{email_domain}"
        # check unique
        if Customer.query.filter_by(business_id=apex_id, email=email).first():
            idx += 1
            continue
        company = make_company(city_name)
        address = make_address(city_name)
        status = random.choices(["Active", "Inactive"], weights=[85, 15])[0]
        is_unsub = status == "Inactive" and random.random() < 0.4
        c = Customer(
            business_id=apex_id,
            name=name,
            email=email,
            phone=make_phone(),
            company=company,
            address=address,
            status=status,
            is_unsubscribed=is_unsub,
            is_email_valid=not is_unsub,
            notes=f"Bulk account from {city_name} region.",
        )
        db.session.add(c)
        bulk_customers.append(c)
        idx += 1
        if idx % 10 == 0:
            db.session.commit()

    db.session.commit()
    all_customers = Customer.query.filter_by(business_id=apex_id).all()
    print(f"    [+] Apex customers total: {len(all_customers)}")
    return all_customers


def seed_apex_products(apex_id):
    print("\n[*] Seeding Apex Electricals products (30)...")
    if Product.query.filter_by(business_id=apex_id).count() >= 30:
        print("    [~] Products already seeded, skipping.")
        return Product.query.filter_by(business_id=apex_id).all()

    products_data = [
        # Electrical Components
        ("Siemens Contactor 32A 415V AC3", "AEA-EC-001", "Electrical Components", Decimal("3250.00"), 45, 10,
         "Siemens 3RT contactor, 32A, 415V, AC3 duty cycle. Suitable for induction motor switching."),
        ("Schneider Contactor 25A LC1-D25", "AEA-EC-002", "Electrical Components", Decimal("2890.00"), 38, 8,
         "Schneider TeSys D contactor, 25A, 415V. LC1-D25 series with coil 230V AC."),
        ("ABB Overload Relay OL-16A Adjustable", "AEA-EC-003", "Electrical Components", Decimal("1750.00"), 60, 15,
         "ABB TA25 thermal overload relay, 10-16A adjustable, trip class 10A."),
        ("L&T Power Factor Correction Capacitor 25KVAR", "AEA-EC-004", "Electrical Components", Decimal("4800.00"), 20, 5,
         "L&T cylindrical capacitor, 25KVAR, 440V, PP film, self healing technology."),
        ("Meco Digital Clamp Meter AC/DC 1000A", "AEA-EC-005", "Electrical Components", Decimal("3200.00"), 15, 3,
         "Meco True RMS digital clamp meter, 1000A AC/DC, with data hold, backlight."),

        # Automation Parts
        ("Schneider 3-Phase VFD 15HP ATV320", "AEA-AP-001", "Automation Parts", Decimal("45500.00"), 8, 2,
         "Schneider ATV320 Variable Frequency Drive 15HP/11kW, 3-phase 415V input. For pump/fan/conveyor control."),
        ("Siemens SINAMICS G120 VFD 7.5kW", "AEA-AP-002", "Automation Parts", Decimal("38200.00"), 6, 2,
         "Siemens G120 VFD 7.5kW/10HP, with CU240E-2 control unit, PM240-2 power module."),
        ("Delta VFD-E Series 5HP 3Ph 415V", "AEA-AP-003", "Automation Parts", Decimal("18900.00"), 12, 3,
         "Delta VFD015E43A, 1.5kW to 5HP range, V/F and sensorless vector control."),
        ("Omron PLC CP1E-N40DR-A 24 I/O", "AEA-AP-004", "Automation Parts", Decimal("22500.00"), 10, 3,
         "Omron CP1E-N40DR-A compact PLC, 24 I/O points, relay output, 100-240V AC power supply."),
        ("Allen Bradley Micro820 PLC 20 I/O", "AEA-AP-005", "Automation Parts", Decimal("29800.00"), 7, 2,
         "Allen Bradley Micro820 programmable controller, 20-point I/O, Ethernet/IP, micro SD slot."),
        ("Autonics Temperature Controller TC4S", "AEA-AP-006", "Automation Parts", Decimal("2800.00"), 30, 8,
         "Autonics TC4S temperature controller, 48x48mm, PID auto-tuning, 4-digit display, relay output."),
        ("Proximity Sensor Inductive M18 NPN NO", "AEA-AP-007", "Automation Parts", Decimal("650.00"), 80, 20,
         "M18 inductive proximity sensor, 8mm sensing range, NPN NO output, 12-24V DC, IP67 rated."),

        # Cables & Wiring
        ("Havells 4-Core 16 sq mm Armored Cable 100m", "AEA-CW-001", "Cables & Wiring", Decimal("38900.00"), 15, 4,
         "Havells FRLS 4-core 16 sq.mm armored copper cable, 100m drum. XLPE insulated, PVC outer sheath."),
        ("Polycab 2.5 sq mm FR Wire 90m Coil Yellow", "AEA-CW-002", "Cables & Wiring", Decimal("2450.00"), 70, 20,
         "Polycab FRLS 2.5 sq.mm single core copper wire, 90m coil, yellow. BIS certified, 1100V grade."),
        ("Finolex 6 sq mm FR Single Core Wire 90m Red", "AEA-CW-003", "Cables & Wiring", Decimal("4800.00"), 55, 15,
         "Finolex 6 sq.mm FRLS copper wire, 90m coil, red. Heat resistant, low smoke emission."),
        ("Sterlite Power Control Cable 7-Core 1.5 sq mm", "AEA-CW-004", "Cables & Wiring", Decimal("12500.00"), 20, 5,
         "Sterlite 7-core 1.5 sq.mm PVC insulated, PVC sheathed control cable, 100m drum."),
        ("Prysmian XLPE HT Cable 11kV 95 sq mm per meter", "AEA-CW-005", "Cables & Wiring", Decimal("850.00"), 500, 100,
         "Prysmian 11kV HT XLPE cable, 1-core 95 sq.mm, armored, rate per meter. For LT/HT panels."),

        # Control Panels
        ("MS Powder Coated IP54 Panel Box 600x400x200", "AEA-CP-001", "Control Panels", Decimal("3800.00"), 25, 6,
         "MS steel IP54 rated electrical panel enclosure 600x400x200mm, powder coated grey, with backplate."),
        ("MCB Distribution Board 8-Way TPN 100A", "AEA-CP-002", "Control Panels", Decimal("2200.00"), 35, 10,
         "8-way triple pole and neutral MCB DB, 100A main incomer, 32A per way, flush/surface mount."),
        ("APFC Panel 50KVAR 415V Automatic", "AEA-CP-003", "Control Panels", Decimal("95000.00"), 3, 1,
         "50KVAR automatic power factor correction panel, 415V 3Ph, 12-step, with thyristor switching."),
        ("VFD MCC Panel Custom 3 Drive 400V", "AEA-CP-004", "Control Panels", Decimal("185000.00"), 2, 1,
         "Custom motor control center panel with 3x VFD drives, isolators, MCBs, ammeter, voltmeter."),

        # Lighting
        ("Havells LED Batten 36W 4ft Cool White", "AEA-LT-001", "Lighting", Decimal("580.00"), 100, 25,
         "Havells Endura LED batten 36W, 4 feet, 6500K cool white, 3600 lumens, 3-year warranty."),
        ("Philips LED Street Light 60W IP65", "AEA-LT-002", "Lighting", Decimal("3200.00"), 40, 10,
         "Philips BRP172 LED street light 60W, IP65, 7200 lumens, 4000K, die-cast aluminum housing."),
        ("Syska LED High Bay 150W Industrial", "AEA-LT-003", "Lighting", Decimal("5500.00"), 25, 6,
         "Syska 150W LED high bay light, IP65, 15000 lumens, 5700K, for factory/warehouse ceiling height 8-15m."),
        ("Emergency LED Maintained 2-Hour 9W", "AEA-LT-004", "Lighting", Decimal("1200.00"), 50, 15,
         "9W LED emergency maintained light, 2-hour backup battery (NiMH), self-testing, IP42."),

        # Safety Equipment
        ("Honeywell Safety Helmet Type-I ABS White", "AEA-SE-001", "Safety Equipment", Decimal("450.00"), 120, 30,
         "Honeywell Vertex Type-I safety helmet, ABS shell, HDPE suspension, IS 2925 certified, white."),
        ("3M Full Face Respirator 6800 Medium", "AEA-SE-002", "Safety Equipment", Decimal("4800.00"), 20, 5,
         "3M 6800 full facepiece reusable respirator, medium size. Accepts P100, OV/AG cartridges."),
        ("Bosch GBM 10 RE Professional Drill Machine", "AEA-SE-003", "Safety Equipment", Decimal("6500.00"), 15, 4,
         "Bosch GBM 10 RE 500W drill, 0-2800 RPM, variable speed, reverse, includes carry case."),
        ("Fluke 117 True RMS Digital Multimeter", "AEA-SE-004", "Safety Equipment", Decimal("12500.00"), 10, 3,
         "Fluke 117 True-RMS multimeter, 600V CAT III, low impedance mode, non-contact voltage detection."),
        ("Electrical Insulated Gloves Class 00 500V", "AEA-SE-005", "Safety Equipment", Decimal("1800.00"), 60, 15,
         "Class 00 electrical insulating gloves, 500V rated, natural rubber, IEC 60903 compliant, size 10."),
        ("Arc Flash PPE Kit 8 cal/cm2 Cat 1", "AEA-SE-006", "Safety Equipment", Decimal("8900.00"), 8, 2,
         "Category 1 arc flash PPE kit: face shield, balaclava, jacket, 8 cal/cm2 protection level, NFPA 70E."),
    ]

    for pname, psku, pcat, pprice, pqty, pthresh, pdesc in products_data:
        ex = Product.query.filter_by(business_id=apex_id, sku=psku).first()
        if not ex:
            # Some products are intentionally low stock
            is_low = pqty <= pthresh + 2
            actual_qty = max(1, pthresh - 1) if is_low and random.random() < 0.4 else pqty
            p = Product(
                business_id=apex_id,
                name=pname,
                sku=psku,
                category=pcat,
                price=pprice,
                stock_quantity=actual_qty,
                low_stock_threshold=pthresh,
                description=pdesc,
            )
            db.session.add(p)
    db.session.commit()
    all_products = Product.query.filter_by(business_id=apex_id).all()
    print(f"    [+] Apex products total: {len(all_products)}")
    return all_products


def seed_apex_leads(apex_id, customers):
    print("\n[*] Seeding Apex Electricals leads (60)...")
    if Lead.query.filter_by(business_id=apex_id).count() >= 60:
        print("    [~] Leads already seeded, skipping.")
        return Lead.query.filter_by(business_id=apex_id).all()

    lead_names = [
        ("Retrofitting 10x CNC Line with Siemens VFD", "Tata Motors Ancillary Unit 4", "Won", "High", Decimal("380000")),
        ("Annual Switchgear Overhaul Contract", "Mahindra Heavy Auto Components", "Proposal", "Medium", Decimal("220000")),
        ("New Industrial Warehouse Wiring Harness", "Reliance Infra Power Plant #2", "Qualified", "High", Decimal("540000")),
        ("Factory Panel Upgrade & Energy Audit", "Sunil Gavaskar Industries", "Won", "High", Decimal("165000")),
        ("Industrial Lighting Upgrade to LED", "Bharat Forge Subcontractor Cell", "Won", "Medium", Decimal("120000")),
        ("VFD Installation 5-Motor Pump House", "Kirloskar Oil Engines - Vendor Desk", "Won", "High", Decimal("290000")),
        ("APFC Panel Supply 50KVAR", "L&T Hydrocarbon Engineering Spares", "Won", "High", Decimal("185000")),
        ("Emergency Lighting System Overhaul", "Thermax Boiler Automation Unit", "Won", "Medium", Decimal("95000")),
        ("AMC Contract for PLC Systems 2026-27", "Godrej Tooling Spares Corp", "Lost", "Low", Decimal("450000")),
        ("Competitor Underbid - Automation Tender", "Chennai Metro Rail Ltd Procurement", "Lost", "Medium", Decimal("1200000")),
        ("Budget Freeze - New Wiring Project", "ABB India Automation Division", "Lost", "Low", Decimal("250000")),
        ("Annual Maintenance Contract Renewal", "Siemens India Regional Office", "Proposal", "High", Decimal("360000")),
        ("Control Panel Upgrade Phase 2", "Crompton Greaves Switchgear Vendors", "Proposal", "Medium", Decimal("175000")),
        ("HT Cable Supply 11kV 500m", "Indo Gulf Fertilizers Plant", "Proposal", "High", Decimal("425000")),
        ("Safety PPE Kit Bulk Order 2026 Q4", "Havells India Sales Office", "Proposal", "Low", Decimal("85000")),
        ("Capacitor Bank 100KVAR Installation", "Polycab Cables Regional Hub", "Proposal", "Medium", Decimal("210000")),
        ("Smart Metering for 20-Outlet Panel", "Bajaj Auto Assembly Line Spares", "Proposal", "Medium", Decimal("155000")),
        ("Power Audit & Load Balancing Study", "Suzlon Energy Generator Spares", "Qualified", "High", Decimal("75000")),
        ("Conveyor Belt VFD Retrofit 3 Units", "Larsen & Toubro Electrical Div", "Qualified", "High", Decimal("320000")),
        ("IT Park Common Area Lighting Supply", "Schneider Electric India Sales", "Qualified", "Medium", Decimal("198000")),
        ("Panel Room Fire Suppression Integration", "ABB India Automation Division", "Qualified", "High", Decimal("165000")),
        ("Preventive Maintenance Contract Motors", "Siemens India Regional Office", "Qualified", "Medium", Decimal("240000")),
        ("Generator Synchronizing Panel Supply", "Indo Gulf Fertilizers Plant", "Qualified", "High", Decimal("580000")),
        ("Distribution Transformer 500kVA", "Reliance Infra Power Plant #2", "Qualified", "High", Decimal("950000")),
        ("Bus Bar Trunking System 400A 50m", "L&T Hydrocarbon Engineering Spares", "Qualified", "High", Decimal("495000")),
        ("Earthing & Lightning Protection Kit", "Thermax Boiler Automation Unit", "Qualified", "Medium", Decimal("145000")),
        ("Electrical Room Renovation Supply", "Havells India Sales Office", "Qualified", "Low", Decimal("210000")),
        ("Wire Harness Assembly 500 Units", "Bajaj Auto Assembly Line Spares", "Contacted", "Medium", Decimal("125000")),
        ("Industrial UPS 10kVA Online", "Chennai Metro Rail Ltd Procurement", "Contacted", "High", Decimal("185000")),
        ("Crane Hoist Electrical Control Panel", "Godrej Tooling Spares Corp", "Contacted", "High", Decimal("275000")),
        ("Earthing Electrode 500 Nos Supply", "Crompton Greaves Switchgear Vendors", "Contacted", "Low", Decimal("67000")),
        ("Annual Cable Supply Agreement 2027", "Havells India Sales Office", "Contacted", "Medium", Decimal("780000")),
        ("MCB & RCCB Bulk Supply Q1 2027", "Polycab Cables Regional Hub", "Contacted", "Medium", Decimal("145000")),
        ("Soft Starter 55kW Submersible Pump", "Kirloskar Oil Engines - Vendor Desk", "Contacted", "High", Decimal("95000")),
        ("Portable Test Equipment Package", "Bharat Forge Subcontractor Cell", "Contacted", "Low", Decimal("75000")),
        ("Industrial Ethernet Switch Rack", "Tata Motors Ancillary Unit 4", "Contacted", "Medium", Decimal("210000")),
        ("SCADA Integration Electrical Field", "Schneider Electric India Sales", "Contacted", "High", Decimal("685000")),
        ("Panel Board Painting & Labeling Tender", "Mahindra Heavy Auto Components", "Contacted", "Low", Decimal("45000")),
        ("3-Phase Energy Meter Supply 50 Nos", "Suzlon Energy Generator Spares", "Contacted", "Medium", Decimal("190000")),
        ("CNC Machine Servo Drive Replacement", "Siemens India Regional Office", "Contacted", "High", Decimal("350000")),
        ("Transformer Oil Testing Kit", "Larsen & Toubro Electrical Div", "Contacted", "Low", Decimal("58000")),
        ("HRC Fuse Links 100A Bulk Order", "Godrej Tooling Spares Corp", "Contacted", "Low", Decimal("38000")),
        ("Panel Indication Lamps & Pushbuttons", "ABB India Automation Division", "Contacted", "Low", Decimal("42000")),
        ("Electrical Insulation Testing Service", "Indo Gulf Fertilizers Plant", "New", "Medium", Decimal("85000")),
        ("AC Drive Repair & Recondition 5 Nos", "Chennai Metro Rail Ltd Procurement", "New", "Medium", Decimal("125000")),
        ("New Office Electrical Setup 3 Floors", "Polycab Cables Regional Hub", "New", "High", Decimal("475000")),
        ("Automatic Star-Delta Starter 30kW", "Bharatiya Infra Pvt. Ltd.", "New", "Medium", Decimal("48000")),
        ("LED Floodlight 100W Outdoor 20 Nos", "Dhananjay Construction Works", "New", "Low", Decimal("56000")),
        ("Distribution Board 24-Way TPN Supply", "Rajan Infrastructure", "New", "Medium", Decimal("95000")),
        ("Motor Control Starter DOL 11kW", "Narayan Engineering Co.", "New", "Low", Decimal("35000")),
        ("Capacitor Bank 25KVAR 440V Phase 1", "Shah Power Systems Pvt. Ltd.", "New", "Medium", Decimal("112000")),
        ("Electrical Earthing System 10-Point", "Meera Infra Projects", "New", "High", Decimal("145000")),
        ("MCB Main Incomer 100A TPN Supply", "Patel & Sons Electrical", "New", "Low", Decimal("28000")),
        ("Exhaust Fan 24-Inch Industrial Grade", "Gujarat Plywood Industries", "New", "Low", Decimal("42000")),
        ("Cable Tray GI 100x25 100m Supply", "Dhruv Automation Pvt. Ltd.", "New", "Medium", Decimal("95000")),
        ("LT Panel Feeder Busbar 400A", "Titan Components India", "New", "High", Decimal("320000")),
        ("UPS Battery Replacement 150Ah 10 Nos", "ICON Precision Engineering", "New", "Medium", Decimal("165000")),
        ("Control Transformer 5kVA 415-230V", "Sunrise Metal Works", "New", "Low", Decimal("45000")),
        ("Incomer MCCB 630A 50kA", "Mittal Steel Fabricators", "New", "High", Decimal("185000")),
        ("Submersible Pump Panel 7.5HP", "Raghav Agro Industries", "New", "Medium", Decimal("68000")),
        ("Electrical Cable Schedule for Tender", "Vidyut Engineers Pvt. Ltd.", "New", "Medium", Decimal("0")),
    ]

    # Interleave customer links where possible
    cust_map = {c.name: c.id for c in customers}

    stages_pool = list(LEAD_STAGES_DIST)
    random.shuffle(stages_pool)

    for i, (lname, lcomp, lstage, lpriority, lval) in enumerate(lead_names):
        ex = Lead.query.filter_by(business_id=apex_id, name=lname).first()
        if ex:
            continue

        source = random.choice(SOURCES)
        cust_id = cust_map.get(lcomp)
        # expected close date
        if lstage in ("Won", "Lost"):
            ecd = (rdate(10, 90)).date()
        elif lstage == "Proposal":
            ecd = rdate_future(7, 45).date()
        elif lstage == "Qualified":
            ecd = rdate_future(15, 90).date()
        else:
            ecd = rdate_future(30, 120).date()

        created = rdate(5, 180)
        lead = Lead(
            business_id=apex_id,
            customer_id=cust_id,
            name=lname,
            company=lcomp,
            email=f"lead{i}@{lcomp.lower().replace(' ', '').replace('&','').replace('.', '')[:12]}.example.in",
            phone=make_phone(),
            source=source,
            stage=lstage,
            deal_value=lval,
            priority=lpriority,
            expected_close_date=ecd,
            notes=f"Lead from {source}. Needs follow-up.",
            created_at=created,
        )
        db.session.add(lead)

    db.session.commit()
    all_leads = Lead.query.filter_by(business_id=apex_id).all()
    print(f"    [+] Apex leads total: {len(all_leads)}")
    return all_leads


def seed_apex_orders(apex_id, customers, products):
    print("\n[*] Seeding Apex Electricals orders (100+)...")
    if Order.query.filter_by(business_id=apex_id).count() >= 100:
        print("    [~] Orders already seeded, skipping.")
        return

    pay_statuses = ["Pending", "Partially Paid", "Paid", "Paid", "Paid"]
    ord_statuses_map = {
        "Paid": ["Completed", "Completed", "Completed"],
        "Partially Paid": ["Processing", "Completed"],
        "Pending": ["Processing", "Cancelled"],
    }

    active_customers = [c for c in customers if c.status == "Active"]
    for idx in range(1, 106):
        onum = order_number("AEA", idx)
        if Order.query.filter_by(business_id=apex_id, order_number=onum).first():
            continue

        cust = random.choice(active_customers)
        days_back = random.randint(1, 180)
        odate = rdate(days_back, days_back)
        pay_stat = random.choice(pay_statuses)
        ord_stat = random.choice(ord_statuses_map[pay_stat])

        # Build 1-4 order items
        num_items = random.randint(1, 4)
        order_products = random.sample(products, min(num_items, len(products)))
        total = Decimal("0.00")
        order = Order(
            business_id=apex_id,
            customer_id=cust.id,
            order_number=onum,
            order_date=odate,
            total_amount=Decimal("0.00"),
            payment_status=pay_stat,
            order_status=ord_stat,
            notes=f"Order from {cust.name}. {'Priority delivery.' if random.random() < 0.3 else ''}",
            created_at=odate,
        )
        db.session.add(order)
        db.session.flush()

        for prod in order_products:
            qty = random.randint(1, 10)
            unit_price = prod.price
            subtotal = unit_price * qty
            total += subtotal
            item = OrderItem(
                order_id=order.id,
                product_id=prod.id,
                product_name=prod.name,
                quantity=qty,
                unit_price=unit_price,
                subtotal=subtotal,
            )
            db.session.add(item)

        order.total_amount = total
        if idx % 20 == 0:
            db.session.commit()

    db.session.commit()
    total_orders = Order.query.filter_by(business_id=apex_id).count()
    print(f"    [+] Apex orders total: {total_orders}")


def seed_apex_invoices(apex_id, customers, products):
    print("\n[*] Seeding Apex Electricals invoices (50)...")
    if Invoice.query.filter_by(business_id=apex_id).count() >= 50:
        print("    [~] Invoices already seeded, skipping.")
        return

    # Status distribution: 20 Paid, 15 Pending, 10 Overdue (Pending + past due date), 5 Draft
    status_pool = (["Paid"] * 20 + ["Pending"] * 15 + ["Pending"] * 10 + ["Draft"] * 5)
    # For overdue: Pending but due_date in past
    overdue_indices = set(random.sample(range(10, 30), 10))

    active_customers = [c for c in customers if c.status == "Active"]

    for idx in range(1, 51):
        inv_num = invoice_number("AEA", idx)
        if Invoice.query.filter_by(business_id=apex_id, invoice_number=inv_num).first():
            continue

        cust = random.choice(active_customers)
        status = status_pool[idx - 1]
        days_back = random.randint(1, 180)
        issue_dt = rdate(days_back, days_back).date()

        if idx in overdue_indices:
            # Past due
            due_dt = issue_dt + timedelta(days=random.randint(7, 20))
            # Ensure due date is in the past
            if due_dt >= date.today():
                due_dt = date.today() - timedelta(days=random.randint(2, 15))
            status = "Pending"
        elif status == "Draft":
            due_dt = date.today() + timedelta(days=30)
            issue_dt = date.today()
        elif status == "Paid":
            due_dt = issue_dt + timedelta(days=random.randint(14, 30))
        else:
            due_dt = issue_dt + timedelta(days=random.randint(14, 45))

        # 1-3 line items
        inv_products = random.sample(products, min(random.randint(1, 3), len(products)))
        subtotal = Decimal("0.00")

        invoice = Invoice(
            business_id=apex_id,
            customer_id=cust.id,
            invoice_number=inv_num,
            issue_date=issue_dt,
            due_date=due_dt,
            subtotal=Decimal("0.00"),
            tax_rate=Decimal("18.00"),
            tax_amount=Decimal("0.00"),
            total_amount=Decimal("0.00"),
            status=status,
            notes="GST Invoice under Reverse Charge Mechanism where applicable." if idx % 7 == 0 else None,
            created_at=datetime.combine(issue_dt, datetime.min.time()),
        )
        db.session.add(invoice)
        db.session.flush()

        for prod in inv_products:
            qty = random.randint(1, 8)
            unit_price = prod.price
            line_total = unit_price * qty
            subtotal += line_total
            item = InvoiceItem(
                invoice_id=invoice.id,
                product_id=prod.id,
                description=prod.name,
                quantity=qty,
                unit_price=unit_price,
                total=line_total,
            )
            db.session.add(item)

        tax_amount = (subtotal * Decimal("18.00") / Decimal("100.00")).quantize(Decimal("0.01"))
        invoice.subtotal = subtotal
        invoice.tax_amount = tax_amount
        invoice.total_amount = subtotal + tax_amount

        if idx % 10 == 0:
            db.session.commit()

    db.session.commit()
    total_inv = Invoice.query.filter_by(business_id=apex_id).count()
    print(f"    [+] Apex invoices total: {total_inv}")


def seed_apex_followups(apex_id, customers, leads):
    print("\n[*] Seeding Apex Electricals follow-ups (50)...")
    if FollowUp.query.filter_by(business_id=apex_id).count() >= 50:
        print("    [~] Follow-ups already seeded, skipping.")
        return

    priorities = ["Low", "Medium", "High"]
    statuses = ["Pending", "Pending", "Pending", "Completed", "Cancelled"]
    active_customers = [c for c in customers if c.status == "Active"]
    active_leads = [l for l in leads if l.stage not in ("Won", "Lost")]

    for idx in range(1, 51):
        title = random.choice(FOLLOWUP_TITLES)
        priority = random.choice(priorities)
        status = random.choice(statuses)

        # ~40% overdue (past due_at in Pending state)
        is_overdue = (status == "Pending" and idx % 5 < 2)
        if is_overdue:
            due_at = rdate(2, 30)
        elif status == "Completed":
            due_at = rdate(1, 60)
        else:
            due_at = rdate_future(1, 45)

        cust = random.choice(active_customers)
        lead_id = random.choice(active_leads).id if active_leads and random.random() < 0.5 else None

        # Check for duplicate by title + customer
        ex = FollowUp.query.filter_by(
            business_id=apex_id, customer_id=cust.id, title=title
        ).first()
        if ex:
            # Slightly alter title
            title = title + f" #{idx}"

        fu = FollowUp(
            business_id=apex_id,
            customer_id=cust.id,
            lead_id=lead_id,
            title=title,
            description=f"Follow-up task for {cust.name}. Priority: {priority}. {'OVERDUE - immediate attention required.' if is_overdue else ''}",
            due_at=due_at,
            priority=priority,
            status=status,
            created_at=rdate(60, 180),
        )
        db.session.add(fu)
        if idx % 10 == 0:
            db.session.commit()

    db.session.commit()
    total_fu = FollowUp.query.filter_by(business_id=apex_id).count()
    print(f"    [+] Apex follow-ups total: {total_fu}")


def seed_apex_support_tickets(apex_id, apex_user_id):
    print("\n[*] Seeding Apex support tickets (5)...")
    for subj, cat, prio, stat, desc, admin_resp in TICKET_SUBJECTS_APEX:
        ex = SupportTicket.query.filter_by(business_id=apex_id, subject=subj).first()
        if ex:
            continue
        t = SupportTicket(
            business_id=apex_id,
            created_by=apex_user_id,
            subject=subj,
            category=cat,
            priority=prio,
            description=desc,
            status=stat,
            admin_response=admin_resp,
            created_at=rdate(1, 60),
        )
        db.session.add(t)
    db.session.commit()
    total_st = SupportTicket.query.filter_by(business_id=apex_id).count()
    print(f"    [+] Apex support tickets total: {total_st}")


def seed_apex_campaigns(apex_id, customers):
    print("\n[*] Seeding Apex email campaigns (8)...")
    if EmailCampaign.query.filter_by(business_id=apex_id).count() >= 8:
        print("    [~] Campaigns already seeded, skipping.")
        return

    campaigns = [
        ("Diwali Festive Industrial Clearance 2026",
         "Exclusive 15% Festive Commercial Discount on VFDs & Switchgear",
         "promotional", "brevo", "completed", 45, 44, 1, 32, days_ago(42)),
        ("Q4 GST Compliant Product Catalog 2026-27",
         "New 2026-27 Schneider & Siemens Product Catalog | Apex Electricals",
         "announcement", "sendgrid", "completed", 55, 55, 0, 28, days_ago(30)),
        ("Pending Account Balances & Overdue Invoice Reminder",
         "Friendly Account Balance Update from Apex Electricals",
         "reminder", "smtp", "completed", 18, 18, 0, 10, days_ago(20)),
        ("Industrial Client Satisfaction Survey - FY 2026-27",
         "Quick 2-min Survey: How can Apex Electricals serve you better?",
         "announcement", "brevo", "completed", 50, 48, 2, 20, days_ago(15)),
        ("New Product Launch: Arc Flash PPE Kits 2026",
         "Introducing Arc Flash Protection Category 1 & 2 Kits",
         "announcement", "demo", "completed", 30, 30, 0, 18, days_ago(10)),
        ("Year-End Clearance Sale - LED Lights & Cables",
         "Stock Clearance: Up to 25% Off on Lighting & Cable Inventory",
         "promotional", "demo", "completed", 60, 58, 2, 22, days_ago(5)),
        ("Monthly Newsletter - December 2026",
         "Apex Electricals Monthly Update: Industry News & New Products",
         "announcement", "brevo", "queued", 62, 0, 0, 0, None),
        ("Happy New Year 2027 - Special Offers",
         "New Year Greetings & Exclusive Offers from Apex Electricals",
         "promotional", "demo", "draft", 0, 0, 0, 0, None),
    ]

    active_custs = [c for c in customers if c.status == "Active" and c.is_email_valid]

    for (title, subject, ttype, provider, status,
         total_r, sent_c, failed_c, opened_c, sent_at) in campaigns:
        ex = EmailCampaign.query.filter_by(business_id=apex_id, title=title).first()
        if ex:
            continue

        camp = EmailCampaign(
            business_id=apex_id,
            title=title,
            subject=subject,
            body_html=f"<p>Dear {{{{name}}}},</p><p>{title}.</p><p>Best regards,<br>Rajesh Patel<br>Apex Electricals & Automation Pvt. Ltd.</p>",
            template_type=ttype,
            status=status,
            provider=provider,
            total_recipients=total_r,
            sent_count=sent_c,
            failed_count=failed_c,
            opened_count=opened_c,
            created_at=sent_at - timedelta(days=2) if sent_at else days_ago(1),
            sent_at=sent_at,
        )
        db.session.add(camp)
        db.session.flush()

        # Add email logs for completed campaigns
        if status == "completed" and sent_c > 0:
            sample_custs = active_custs[:min(sent_c + failed_c, len(active_custs))]
            for log_idx, c in enumerate(sample_custs):
                is_failed = (failed_c > 0 and log_idx >= sent_c)
                log = EmailLog(
                    campaign_id=camp.id,
                    customer_id=c.id,
                    recipient_email=c.email,
                    recipient_name=c.name,
                    status="failed" if is_failed else "sent",
                    error_message="MX record unreachable (simulated bounce)" if is_failed else None,
                    message_id=f"msg_{provider}_{camp.id}_{log_idx}",
                    sent_at=sent_at,
                    created_at=sent_at,
                )
                db.session.add(log)

    db.session.commit()
    total_camps = EmailCampaign.query.filter_by(business_id=apex_id).count()
    print(f"    [+] Apex email campaigns total: {total_camps}")


def seed_subscription_payments(admin_id, apex_id, sharma_id, extra_ids):
    print("\n[*] Seeding subscription payments (10)...")
    if SubscriptionPayment.query.count() >= 10:
        print("    [~] Subscription payments already seeded, skipping.")
        return

    payments = [
        # Apex Electricals - 6 months history
        (apex_id, "growth", "monthly", Decimal("2499.00"), "captured", "upi",
         "order_AEA_20260601", "pay_RZP_AEA_001", days_ago(180),
         "Activated Growth Pro via PhonePe UPI"),
        (apex_id, "growth", "monthly", Decimal("2499.00"), "captured", "upi",
         "order_AEA_20260701", "pay_RZP_AEA_002", days_ago(150),
         "Month 2 renewal - PhonePe"),
        (apex_id, "growth", "monthly", Decimal("2499.00"), "captured", "netbanking",
         "order_AEA_20260801", "pay_RZP_AEA_003", days_ago(120),
         "Month 3 renewal - HDFC NetBanking"),
        (apex_id, "growth", "monthly", Decimal("2499.00"), "captured", "upi",
         "order_AEA_20260901", "pay_RZP_AEA_004", days_ago(90),
         "Month 4 renewal - Google Pay"),
        (apex_id, "growth", "monthly", Decimal("2499.00"), "failed", "card",
         "order_AEA_20261001_F", "pay_RZP_AEA_005F", days_ago(60),
         "Failed transaction - card expired"),
        (apex_id, "growth", "monthly", Decimal("2499.00"), "captured", "upi",
         "order_AEA_20261001", "pay_RZP_AEA_006", days_ago(59),
         "Month 5 retry successful - PhonePe"),
        # Sharma Textiles
        (sharma_id, "starter", "monthly", Decimal("999.00"), "captured", "upi",
         "order_STEX_20261001", "pay_RZP_STX_001", days_ago(28),
         "Sharma Textiles - Starter Plan activation"),
        # Extra tenants
        (extra_ids[0], "starter", "monthly", Decimal("999.00"), "captured", "upi",
         "order_NPC_20261001", "pay_RZP_NPC_001", days_ago(90),
         "Nair Precision - Starter Plan"),
        (extra_ids[1], "business", "yearly", Decimal("49990.00"), "captured", "netbanking",
         "order_MSF_20260101", "pay_RZP_MSF_001", days_ago(300),
         "Mehta Steel - Business Scale Yearly via ICICI"),
        # Admin platform payment
        (admin_id, "business", "yearly", Decimal("0.00"), "captured", "mock_test",
         "order_ADMIN_PLATFORM", "pay_RZP_ADMIN_001", days_ago(365),
         "NEXORA CRM Admin Account - Internal activation"),
    ]

    for (uid, plan, cycle, amount, status, method,
         rzp_order, rzp_pay, created, notes) in payments:
        # Simple duplicate check on razorpay_order_id
        ex = SubscriptionPayment.query.filter_by(razorpay_order_id=rzp_order).first()
        if ex:
            continue
        sp = SubscriptionPayment(
            user_id=uid,
            plan=plan,
            billing_cycle=cycle,
            amount=amount,
            currency="INR",
            razorpay_order_id=rzp_order,
            razorpay_payment_id=rzp_pay,
            razorpay_signature="mock_verified_sig_demo_seed",
            status=status,
            payment_method=method,
            notes=notes,
            created_at=created,
            updated_at=created,
        )
        db.session.add(sp)

    db.session.commit()
    total_sp = SubscriptionPayment.query.count()
    print(f"    [+] Subscription payments total: {total_sp}")


def seed_notifications(apex_id, sharma_id):
    print("\n[*] Seeding notifications...")
    if Notification.query.filter_by(user_id=apex_id).count() > 0:
        print("    [~] Apex notifications already exist, skipping.")
    else:
        notifs = [
            Notification(user_id=apex_id,
                         title="Subscription Renews in 5 Days",
                         message="Your Growth Pro monthly plan expires on "
                                 + days_from_now(5).strftime("%d %b %Y")
                                 + ". Renew via UPI or Razorpay to avoid interruption.",
                         notification_type="expiry_warning",
                         link="/client/subscription", is_read=False,
                         created_at=days_ago(1)),
            Notification(user_id=apex_id,
                         title="Email Campaign Completed",
                         message="'Diwali Festive Industrial Clearance 2026' sent to 44 customers. 1 bounce.",
                         notification_type="campaign_complete",
                         link="/client/email-marketing", is_read=True,
                         created_at=days_ago(42)),
            Notification(user_id=apex_id,
                         title="New Support Ticket Response",
                         message="Admin has responded to your ticket: 'GST number not reflecting on invoice'.",
                         notification_type="system",
                         link="/client/support", is_read=False,
                         created_at=days_ago(3)),
            Notification(user_id=apex_id,
                         title="Low Stock Alert: 2 Products",
                         message="Schneider ATV320 VFD (stock: 2) and VFD MCC Panel (stock: 1) are below threshold.",
                         notification_type="system",
                         link="/client/products", is_read=False,
                         created_at=days_ago(1)),
            Notification(user_id=apex_id,
                         title="Payment Received - Invoice AEA-INV-0012",
                         message="₹88,650.00 received from Tata Motors Ancillary Unit 4. Invoice marked Paid.",
                         notification_type="payment_success",
                         link="/client/invoices", is_read=True,
                         created_at=days_ago(10)),
        ]
        db.session.add_all(notifs)
        db.session.commit()
        print(f"    [+] Apex notifications: {len(notifs)}")

    if Notification.query.filter_by(user_id=sharma_id).count() > 0:
        print("    [~] Sharma notifications already exist, skipping.")
    else:
        notif = Notification(
            user_id=sharma_id,
            title="Welcome to NEXORA CRM!",
            message="Your Starter plan is active. Import your customers and start tracking your business today.",
            notification_type="system",
            link="/client/customers", is_read=False,
            created_at=days_ago(28),
        )
        db.session.add(notif)
        db.session.commit()
        print("    [+] Sharma notification: 1")


def seed_activity_logs(admin_id, apex_id, sharma_id):
    print("\n[*] Seeding activity logs...")
    if ActivityLog.query.count() >= 15:
        print("    [~] Activity logs already sufficient, skipping.")
        return

    apex_biz = "Apex Electricals & Automation Pvt. Ltd."
    sharma_biz = "Sharma Textile Exports Mumbai"
    admin_biz = "NEXORA CRM Technologies"

    logs = [
        ActivityLog(user_id=apex_id, business_name=apex_biz,
                    action="subscription_activated",
                    description="Subscribed to Growth Pro Plan (Monthly ₹2,499). Txn: pay_RZP_AEA_001",
                    ip_address="103.47.12.88", created_at=days_ago(180)),
        ActivityLog(user_id=apex_id, business_name=apex_biz,
                    action="campaign_launched",
                    description="Launched 'Diwali Festive Industrial Clearance 2026' to 45 recipients via Brevo.",
                    ip_address="103.47.12.88", created_at=days_ago(42)),
        ActivityLog(user_id=apex_id, business_name=apex_biz,
                    action="customer_created",
                    description="Added new customer: Siemens India Regional Office.",
                    ip_address="103.47.12.88", created_at=days_ago(90)),
        ActivityLog(user_id=apex_id, business_name=apex_biz,
                    action="invoice_sent",
                    description="Invoice AEA-INV-0012 sent to Tata Motors Ancillary Unit 4 for ₹75,131.",
                    ip_address="103.47.12.88", created_at=days_ago(15)),
        ActivityLog(user_id=apex_id, business_name=apex_biz,
                    action="lead_won",
                    description="Lead 'Retrofitting 10x CNC Line with Siemens VFD' marked as Won. Deal: ₹3,80,000.",
                    ip_address="103.47.12.88", created_at=days_ago(60)),
        ActivityLog(user_id=apex_id, business_name=apex_biz,
                    action="subscription_payment_failed",
                    description="Renewal attempt failed - card expired. Retried successfully next day.",
                    ip_address="103.47.12.88", created_at=days_ago(60)),
        ActivityLog(user_id=apex_id, business_name=apex_biz,
                    action="product_added",
                    description="New product added to catalog: Arc Flash PPE Kit 8 cal/cm2 Cat 1.",
                    ip_address="103.47.12.88", created_at=days_ago(30)),
        ActivityLog(user_id=sharma_id, business_name=sharma_biz,
                    action="subscription_activated",
                    description="Subscribed to Starter Plan (Monthly ₹999). Txn: pay_RZP_STX_001",
                    ip_address="49.36.142.11", created_at=days_ago(28)),
        ActivityLog(user_id=sharma_id, business_name=sharma_biz,
                    action="customer_created",
                    description="Bulk import: 20 customers added.",
                    ip_address="49.36.142.11", created_at=days_ago(26)),
        ActivityLog(user_id=admin_id, business_name=admin_biz,
                    action="admin_login",
                    description="Admin login from IP 182.70.12.100.",
                    ip_address="182.70.12.100", created_at=days_ago(2)),
        ActivityLog(user_id=admin_id, business_name=admin_biz,
                    action="ticket_resolved",
                    description="Support ticket 'Request to upgrade from Growth to Business plan' resolved.",
                    ip_address="182.70.12.100", created_at=days_ago(5)),
        ActivityLog(user_id=admin_id, business_name=admin_biz,
                    action="plan_configured",
                    description="Pricing configuration reviewed. Business Scale yearly set to ₹49,990.",
                    ip_address="182.70.12.100", created_at=days_ago(30)),
    ]

    db.session.add_all(logs)
    db.session.commit()
    print(f"    [+] Activity logs total: {ActivityLog.query.count()}")


# ---------------------------------------------------------------------------
# SHARMA TEXTILES seed helpers (smaller dataset)
# ---------------------------------------------------------------------------

def seed_sharma_customers(sharma_id):
    print("\n[*] Seeding Sharma Textiles customers (20)...")
    if Customer.query.filter_by(business_id=sharma_id).count() >= 20:
        print("    [~] Already seeded, skipping.")
        return Customer.query.filter_by(business_id=sharma_id).all()

    textile_customers = [
        ("Ravi Textile Mills", "ravi@ravitextilemills.in", "+91 97890 12345", "Bhiwandi, Mumbai", "Active"),
        ("Sharma Brothers Fabrics", "orders@sharmabrothersfabrics.in", "+91 98211 44556", "Surat, Gujarat", "Active"),
        ("Patel Loom Works Surat", "procure@patelloom.in", "+91 97654 77889", "SURAT GIDC Sachin, Surat", "Active"),
        ("Mumbai Fashion Exports Pvt. Ltd.", "export@mumbaifashionexports.in", "+91 98111 00223", "Andheri West, Mumbai", "Active"),
        ("Jaipur Handloom House", "jaipur@jaipurloom.co.in", "+91 97654 55443", "Sitapura Industrial Area, Jaipur", "Active"),
        ("Ahmedabad Synthetics Corp", "sales@ahmedabadsynthetics.in", "+91 98765 11223", "Vatva GIDC, Ahmedabad", "Active"),
        ("Delhi Garment Manufacturers Assoc.", "dgma@delhigarments.in", "+91 98110 44556", "Lawrence Road Ind Area, Delhi", "Active"),
        ("Coimbatore Cotton Hub", "cch@coimbatorecotton.co.in", "+91 97890 22334", "Coimbatore, Tamil Nadu", "Active"),
        ("Ludhiana Woollen Traders", "lwt@ludhianawoollen.in", "+91 98111 77889", "Ludhiana, Punjab", "Active"),
        ("Tiruppur Knitwear Exports", "export@tirukknitwear.in", "+91 97654 33221", "Tiruppur, Tamil Nadu", "Active"),
        ("Bangalore Fashion Tech Pvt. Ltd.", "bft@bangalorefashiontech.in", "+91 98212 66778", "Peenya Industrial Estate, Bengaluru", "Active"),
        ("Hyderabad Silk House", "silk@hyderabadsilkhouse.in", "+91 98334 55443", "Nacharam Industrial Area, Hyderabad", "Active"),
        ("Kolkata Cotton & Jute Traders", "kcjt@kolkatacottonjute.in", "+91 98111 22334", "Dankuni Industrial Complex, Kolkata", "Active"),
        ("Nagpur Yarn Supplies", "nagpur@nagpuryarn.in", "+91 97890 66778", "Nagpur, Maharashtra", "Active"),
        ("Indore Textile Bazaar", "indbazaar@indoretextile.in", "+91 98211 99001", "Indore, Madhya Pradesh", "Active"),
        ("Rajasthan Handicraft Exports", "rhe@rajhandicraft.in", "+91 97654 11223", "Jaipur, Rajasthan", "Active"),
        ("Pune Readymade Garment Cluster", "prgc@punegarmentscluster.in", "+91 98213 44556", "Pimpri-Chinchwad, Pune", "Active"),
        ("Erode Textile Merchants", "etm@erodetextile.co.in", "+91 97890 77889", "Erode, Tamil Nadu", "Inactive"),
        ("Amritsar Khadi & Cotton", "akc@amritsarkhadi.in", "+91 98110 33221", "Amritsar, Punjab", "Active"),
        ("Vadodara Synthetic Textiles", "vst@vadodarasynthetic.in", "+91 97654 66778", "Vadodara, Gujarat", "Active"),
    ]

    created = []
    for name, email, phone, addr, status in textile_customers:
        ex = Customer.query.filter_by(business_id=sharma_id, email=email).first()
        if not ex:
            c = Customer(
                business_id=sharma_id,
                name=name,
                email=email,
                phone=phone,
                company=name,
                address=addr,
                status=status,
                is_unsubscribed=(status == "Inactive"),
                is_email_valid=(status == "Active"),
                notes="Textile export sector client.",
            )
            db.session.add(c)
            created.append(c)
    db.session.commit()
    all_custs = Customer.query.filter_by(business_id=sharma_id).all()
    print(f"    [+] Sharma customers total: {len(all_custs)}")
    return all_custs


def seed_sharma_products(sharma_id):
    print("\n[*] Seeding Sharma Textiles products (10)...")
    if Product.query.filter_by(business_id=sharma_id).count() >= 10:
        print("    [~] Already seeded, skipping.")
        return Product.query.filter_by(business_id=sharma_id).all()

    products = [
        ("Premium Cotton Fabric 60x60 White 100m Roll", "STX-CT-001", "Cotton Fabrics", Decimal("12500.00"), 50, 10,
         "60x60 combed cotton, 100m roll, plain weave, 150gsm. Export quality."),
        ("Polyester Chiffon 44-inch Roll 50m", "STX-PC-001", "Synthetic Fabrics", Decimal("4800.00"), 80, 20,
         "100% polyester chiffon, 44-inch width, 50m roll. Lightweight, 60gsm."),
        ("Silk Dupioni Hand Woven 1m", "STX-SD-001", "Silk Fabrics", Decimal("2200.00"), 200, 50,
         "Hand-woven silk dupioni, 44-inch wide. Banarasi origin. Per metre price."),
        ("Cotton-Linen Blend 55/45 Shirt Fabric 1m", "STX-CL-001", "Blended Fabrics", Decimal("580.00"), 500, 100,
         "55% cotton 45% linen blend, 58-inch wide, medium weight 170gsm."),
        ("Rayon Viscose Print Fabric 44-inch 1m", "STX-RV-001", "Printed Fabrics", Decimal("320.00"), 1000, 200,
         "Rayon viscose printed fabric, various designs, 44-inch, 110gsm."),
        ("Jute Hessian Cloth 40-inch Roll 50m", "STX-JH-001", "Jute Fabrics", Decimal("3200.00"), 30, 8,
         "Natural jute hessian 40-inch width, 50m roll, 285gsm. For export packaging."),
        ("Embroidered Bridal Lehenga Fabric 1m", "STX-BL-001", "Designer Fabrics", Decimal("4500.00"), 100, 20,
         "Heavy zari embroidered bridal lehenga fabric, 42-inch. Net & georgette base."),
        ("Handloom Khadi Cotton 44-inch 1m", "STX-KH-001", "Khadi & Handloom", Decimal("450.00"), 300, 60,
         "Handspun and handwoven khadi cotton, 44-inch, natural off-white. GI certified."),
        ("Denim Fabric 14oz 58-inch 1m", "STX-DN-001", "Denim Fabrics", Decimal("680.00"), 400, 80,
         "14oz ring-spun denim, 58-inch, indigo washed. Suitable for jeans & jackets."),
        ("Wool Tweed Fabric 54-inch 1m", "STX-WL-001", "Woollen Fabrics", Decimal("1800.00"), 150, 30,
         "100% pure wool tweed, 54-inch, herringbone pattern, 320gsm. Ludhiana origin."),
    ]

    for pname, psku, pcat, pprice, pqty, pthresh, pdesc in products:
        ex = Product.query.filter_by(business_id=sharma_id, sku=psku).first()
        if not ex:
            p = Product(
                business_id=sharma_id,
                name=pname, sku=psku, category=pcat,
                price=pprice, stock_quantity=pqty,
                low_stock_threshold=pthresh, description=pdesc,
            )
            db.session.add(p)
    db.session.commit()
    all_prods = Product.query.filter_by(business_id=sharma_id).all()
    print(f"    [+] Sharma products total: {len(all_prods)}")
    return all_prods


def seed_sharma_leads(sharma_id, customers):
    print("\n[*] Seeding Sharma Textiles leads (15)...")
    if Lead.query.filter_by(business_id=sharma_id).count() >= 15:
        print("    [~] Already seeded, skipping.")
        return Lead.query.filter_by(business_id=sharma_id).all()

    leads_data = [
        ("Bulk Export Order 10,000m Cotton Fabric", "Mumbai Fashion Exports Pvt. Ltd.", "Won", "High", Decimal("1250000")),
        ("Annual Silk Supply Agreement", "Jaipur Handloom House", "Proposal", "High", Decimal("850000")),
        ("Denim Fabric Bulk Order Q1 2027", "Delhi Garment Manufacturers Assoc.", "Qualified", "High", Decimal("680000")),
        ("Khadi Export to Germany via Trader", "Rajasthan Handicraft Exports", "Proposal", "Medium", Decimal("420000")),
        ("Rayon Print Fabric 50,000m Order", "Ahmedabad Synthetics Corp", "Qualified", "Medium", Decimal("1600000")),
        ("Linen Blend Sample Trial 500m", "Bangalore Fashion Tech Pvt. Ltd.", "Contacted", "Low", Decimal("290000")),
        ("Jute Hessian for Export Packaging", "Kolkata Cotton & Jute Traders", "Contacted", "Medium", Decimal("160000")),
        ("Bridal Lehenga Fabric Boutique Supply", "Hyderabad Silk House", "Contacted", "High", Decimal("450000")),
        ("Woollen Fabric Cold Climate Export", "Ludhiana Woollen Traders", "Won", "Medium", Decimal("780000")),
        ("Chiffon Saree Fabric Bulk Order", "Tiruppur Knitwear Exports", "Contacted", "Medium", Decimal("320000")),
        ("Corporate Uniform Fabric Supply", "Pune Readymade Garment Cluster", "New", "Low", Decimal("580000")),
        ("Eco-Friendly Fabric Range Inquiry", "Coimbatore Cotton Hub", "New", "Medium", Decimal("0")),
        ("Synthetic Fabric New Catalogue Request", "Vadodara Synthetic Textiles", "New", "Low", Decimal("0")),
        ("Fair Trade Cotton Certification Inquiry", "Amritsar Khadi & Cotton", "New", "Medium", Decimal("0")),
        ("Competitive Quote - Rayon vs Competitor", "Indore Textile Bazaar", "Lost", "Low", Decimal("450000")),
    ]

    cust_map = {c.name: c.id for c in customers}

    for lname, lcomp, lstage, lpriority, lval in leads_data:
        ex = Lead.query.filter_by(business_id=sharma_id, name=lname).first()
        if ex:
            continue
        source = random.choice(SOURCES)
        cust_id = cust_map.get(lcomp)
        lead = Lead(
            business_id=sharma_id,
            customer_id=cust_id,
            name=lname,
            company=lcomp,
            email=f"lead@{lcomp.lower().replace(' ', '').replace('.', '')[:15]}.example.in",
            phone=make_phone(),
            source=source,
            stage=lstage,
            deal_value=lval,
            priority=lpriority,
            expected_close_date=rdate_future(10, 90).date(),
            notes=f"Lead from {source}.",
            created_at=rdate(5, 90),
        )
        db.session.add(lead)
    db.session.commit()
    all_leads = Lead.query.filter_by(business_id=sharma_id).all()
    print(f"    [+] Sharma leads total: {len(all_leads)}")
    return all_leads


def seed_sharma_orders(sharma_id, customers, products):
    print("\n[*] Seeding Sharma Textiles orders (25)...")
    if Order.query.filter_by(business_id=sharma_id).count() >= 25:
        print("    [~] Already seeded, skipping.")
        return

    active_customers = [c for c in customers if c.status == "Active"]
    pay_statuses = ["Pending", "Partially Paid", "Paid", "Paid", "Paid"]
    ord_statuses_map = {
        "Paid": ["Completed"],
        "Partially Paid": ["Processing"],
        "Pending": ["Processing"],
    }

    for idx in range(1, 26):
        onum = order_number("STX", idx)
        if Order.query.filter_by(business_id=sharma_id, order_number=onum).first():
            continue

        cust = random.choice(active_customers)
        days_back = random.randint(1, 90)
        odate = rdate(days_back, days_back)
        pay_stat = random.choice(pay_statuses)
        ord_stat = random.choice(ord_statuses_map[pay_stat])
        num_items = random.randint(1, 3)
        order_products = random.sample(products, min(num_items, len(products)))
        total = Decimal("0.00")

        order = Order(
            business_id=sharma_id,
            customer_id=cust.id,
            order_number=onum,
            order_date=odate,
            total_amount=Decimal("0.00"),
            payment_status=pay_stat,
            order_status=ord_stat,
            created_at=odate,
        )
        db.session.add(order)
        db.session.flush()

        for prod in order_products:
            qty = random.randint(10, 100)
            unit_price = prod.price
            subtotal = unit_price * qty
            total += subtotal
            item = OrderItem(
                order_id=order.id,
                product_id=prod.id,
                product_name=prod.name,
                quantity=qty,
                unit_price=unit_price,
                subtotal=subtotal,
            )
            db.session.add(item)
        order.total_amount = total

    db.session.commit()
    total_orders = Order.query.filter_by(business_id=sharma_id).count()
    print(f"    [+] Sharma orders total: {total_orders}")


def seed_sharma_invoices(sharma_id, customers, products):
    print("\n[*] Seeding Sharma Textiles invoices (15)...")
    if Invoice.query.filter_by(business_id=sharma_id).count() >= 15:
        print("    [~] Already seeded, skipping.")
        return

    statuses = ["Paid"] * 7 + ["Pending"] * 5 + ["Draft"] * 3
    active_customers = [c for c in customers if c.status == "Active"]

    for idx in range(1, 16):
        inv_num = invoice_number("STX", idx)
        if Invoice.query.filter_by(business_id=sharma_id, invoice_number=inv_num).first():
            continue

        cust = random.choice(active_customers)
        status = statuses[idx - 1]
        days_back = random.randint(1, 90)
        issue_dt = rdate(days_back, days_back).date()
        due_dt = issue_dt + timedelta(days=30)
        inv_products = random.sample(products, min(random.randint(1, 3), len(products)))
        subtotal = Decimal("0.00")

        invoice = Invoice(
            business_id=sharma_id,
            customer_id=cust.id,
            invoice_number=inv_num,
            issue_date=issue_dt,
            due_date=due_dt,
            subtotal=Decimal("0.00"),
            tax_rate=Decimal("5.00"),  # Textile GST 5%
            tax_amount=Decimal("0.00"),
            total_amount=Decimal("0.00"),
            status=status,
            notes="GST @5% applicable on textile goods.",
            created_at=datetime.combine(issue_dt, datetime.min.time()),
        )
        db.session.add(invoice)
        db.session.flush()

        for prod in inv_products:
            qty = random.randint(10, 50)
            unit_price = prod.price
            line_total = unit_price * qty
            subtotal += line_total
            item = InvoiceItem(
                invoice_id=invoice.id,
                product_id=prod.id,
                description=prod.name,
                quantity=qty,
                unit_price=unit_price,
                total=line_total,
            )
            db.session.add(item)

        tax_amount = (subtotal * Decimal("5.00") / Decimal("100.00")).quantize(Decimal("0.01"))
        invoice.subtotal = subtotal
        invoice.tax_amount = tax_amount
        invoice.total_amount = subtotal + tax_amount

    db.session.commit()
    total_inv = Invoice.query.filter_by(business_id=sharma_id).count()
    print(f"    [+] Sharma invoices total: {total_inv}")


def seed_sharma_followups(sharma_id, customers, leads):
    print("\n[*] Seeding Sharma Textiles follow-ups (10)...")
    if FollowUp.query.filter_by(business_id=sharma_id).count() >= 10:
        print("    [~] Already seeded, skipping.")
        return

    active_customers = [c for c in customers if c.status == "Active"]
    for idx in range(1, 11):
        title = random.choice(FOLLOWUP_TITLES)
        priority = random.choice(["Low", "Medium", "High"])
        status = random.choice(["Pending", "Pending", "Completed", "Cancelled"])
        due_at = rdate(1, 20) if status == "Completed" else rdate_future(1, 30)
        cust = random.choice(active_customers)

        ex = FollowUp.query.filter_by(business_id=sharma_id, customer_id=cust.id, title=title).first()
        if ex:
            title = title + f" #{idx}"

        fu = FollowUp(
            business_id=sharma_id,
            customer_id=cust.id,
            title=title,
            description=f"Follow-up for {cust.name}.",
            due_at=due_at,
            priority=priority,
            status=status,
            created_at=rdate(10, 90),
        )
        db.session.add(fu)
    db.session.commit()
    total_fu = FollowUp.query.filter_by(business_id=sharma_id).count()
    print(f"    [+] Sharma follow-ups total: {total_fu}")


def seed_sharma_support_ticket(sharma_id, sharma_user_id):
    print("\n[*] Seeding Sharma support ticket...")
    for subj, cat, prio, stat, desc, admin_resp in TEXTILE_TICKET_SUBJECTS:
        ex = SupportTicket.query.filter_by(business_id=sharma_id, subject=subj).first()
        if not ex:
            t = SupportTicket(
                business_id=sharma_id,
                created_by=sharma_user_id,
                subject=subj,
                category=cat,
                priority=prio,
                description=desc,
                status=stat,
                admin_response=admin_resp,
                created_at=rdate(1, 15),
            )
            db.session.add(t)
    db.session.commit()
    print(f"    [+] Sharma support tickets: {SupportTicket.query.filter_by(business_id=sharma_id).count()}")


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

def seed_all():
    print("=" * 60)
    print("  NEXORA CRM — Comprehensive Demo Seed Data")
    print("=" * 60)

    app = create_app("development")
    with app.app_context():
        print("\n[*] Initializing database tables (create_all)...")
        db.create_all()
        print("    [+] Tables ready.")

        # --- Users ---
        admin, apex, sharma = seed_users()

        # Fetch extra tenant IDs for subscription payments
        extra_emails = [
            "kavita@nairprecision.in",
            "arjun@mehtasteel.co.in",
            "harish@reddysolar.in",
            "manish@agarwalfasteners.in",
        ]
        extra_ids = []
        for em in extra_emails:
            u = User.query.filter_by(email=em).first()
            extra_ids.append(u.id if u else admin.id)

        # --- APEX ELECTRICALS (Primary demo client) ---
        print("\n" + "─" * 50)
        print("  Apex Electricals & Automation Pvt. Ltd.")
        print("─" * 50)

        apex_customers = seed_apex_customers(apex.id)
        apex_products = seed_apex_products(apex.id)
        apex_leads = seed_apex_leads(apex.id, apex_customers)
        seed_apex_orders(apex.id, apex_customers, apex_products)
        seed_apex_invoices(apex.id, apex_customers, apex_products)
        seed_apex_followups(apex.id, apex_customers, apex_leads)
        seed_apex_support_tickets(apex.id, apex.id)
        seed_apex_campaigns(apex.id, apex_customers)

        # --- SHARMA TEXTILES (Secondary client) ---
        print("\n" + "─" * 50)
        print("  Sharma Textile Exports Mumbai")
        print("─" * 50)

        sharma_customers = seed_sharma_customers(sharma.id)
        sharma_products = seed_sharma_products(sharma.id)
        sharma_leads = seed_sharma_leads(sharma.id, sharma_customers)
        seed_sharma_orders(sharma.id, sharma_customers, sharma_products)
        seed_sharma_invoices(sharma.id, sharma_customers, sharma_products)
        seed_sharma_followups(sharma.id, sharma_customers, sharma_leads)
        seed_sharma_support_ticket(sharma.id, sharma.id)

        # --- Shared / cross-tenant data ---
        print("\n" + "─" * 50)
        print("  Shared / Admin Data")
        print("─" * 50)

        seed_subscription_payments(admin.id, apex.id, sharma.id, extra_ids)
        seed_notifications(apex.id, sharma.id)
        seed_activity_logs(admin.id, apex.id, sharma.id)

        # --- Final summary ---
        print("\n" + "=" * 60)
        print("  SEED COMPLETE — Record Counts")
        print("=" * 60)
        print(f"  Users                : {User.query.count()}")
        print(f"  Customers (Apex)     : {Customer.query.filter_by(business_id=apex.id).count()}")
        print(f"  Customers (Sharma)   : {Customer.query.filter_by(business_id=sharma.id).count()}")
        print(f"  Products  (Apex)     : {Product.query.filter_by(business_id=apex.id).count()}")
        print(f"  Products  (Sharma)   : {Product.query.filter_by(business_id=sharma.id).count()}")
        print(f"  Leads     (Apex)     : {Lead.query.filter_by(business_id=apex.id).count()}")
        print(f"  Leads     (Sharma)   : {Lead.query.filter_by(business_id=sharma.id).count()}")
        print(f"  Orders    (Apex)     : {Order.query.filter_by(business_id=apex.id).count()}")
        print(f"  Orders    (Sharma)   : {Order.query.filter_by(business_id=sharma.id).count()}")
        print(f"  Invoices  (Apex)     : {Invoice.query.filter_by(business_id=apex.id).count()}")
        print(f"  Invoices  (Sharma)   : {Invoice.query.filter_by(business_id=sharma.id).count()}")
        print(f"  FollowUps (Apex)     : {FollowUp.query.filter_by(business_id=apex.id).count()}")
        print(f"  FollowUps (Sharma)   : {FollowUp.query.filter_by(business_id=sharma.id).count()}")
        print(f"  Support Tickets      : {SupportTicket.query.count()}")
        print(f"  Email Campaigns      : {EmailCampaign.query.count()}")
        print(f"  Subscription Payments: {SubscriptionPayment.query.count()}")
        print(f"  Notifications        : {Notification.query.count()}")
        print(f"  Activity Logs        : {ActivityLog.query.count()}")
        print("=" * 60)
        print("\n  Credentials:")
        print("    Admin   : admin@nexoracrm.in     / Admin@12345")
        print("    Client 1: demo@apexelectricals.in / Demo@12345")
        print("    Client 2: priya@sharmatextiles.in / Client@12345")
        print("    Tenants : (email above)           / Tenant@12345")
        print("=" * 60)
        print("\n[OK] All NEXORA CRM demo seed data successfully loaded.\n")

        return {
            "users": User.query.count(),
            "apex_customers": Customer.query.filter_by(business_id=apex.id).count(),
            "sharma_customers": Customer.query.filter_by(business_id=sharma.id).count(),
            "apex_products": Product.query.filter_by(business_id=apex.id).count(),
            "sharma_products": Product.query.filter_by(business_id=sharma.id).count(),
            "apex_leads": Lead.query.filter_by(business_id=apex.id).count(),
            "sharma_leads": Lead.query.filter_by(business_id=sharma.id).count(),
            "apex_orders": Order.query.filter_by(business_id=apex.id).count(),
            "sharma_orders": Order.query.filter_by(business_id=sharma.id).count(),
            "apex_invoices": Invoice.query.filter_by(business_id=apex.id).count(),
            "sharma_invoices": Invoice.query.filter_by(business_id=sharma.id).count(),
            "followups": FollowUp.query.count(),
            "tickets": SupportTicket.query.count(),
            "campaigns": EmailCampaign.query.count(),
            "sub_payments": SubscriptionPayment.query.count(),
        }


def reset_and_seed():
    print("=" * 60)
    print("  NEXORA CRM — RESET MODE (drop + recreate all tables)")
    print("=" * 60)
    app = create_app("development")
    with app.app_context():
        print("\n[!] Dropping all tables...")
        db.drop_all()
        print("    [+] All tables dropped.")
    seed_all()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="NEXORA CRM — Demo Seed Data Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python seed_data.py           # Idempotent: only creates missing records
  python seed_data.py --reset   # Drop all tables, recreate and seed fresh
        """
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop all database tables and recreate from scratch before seeding.",
    )
    args = parser.parse_args()

    if args.reset:
        confirm = input("\n[!] WARNING: This will DELETE ALL DATA in the database.\n    Type 'yes' to confirm: ").strip()
        if confirm.lower() != "yes":
            print("[Aborted] Reset cancelled.")
            sys.exit(0)
        reset_and_seed()
    else:
        seed_all()


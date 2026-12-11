"""Test subscription page renders correctly for a logged-in client"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
app = create_app()

with app.app_context():
    from app.extensions import db
    from app.models.user import User
    
    user = User.query.filter_by(email='demo@apexelectricals.in').first()
    if not user:
        user = User.query.filter(User.role == 'client').first()
    
    if not user:
        print("No client user found in DB.")
    else:
        print(f"User: {user.email} | plan: {user.plan}")
        
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess['_user_id'] = str(user.id)
                sess['_fresh'] = True
                sess['_id'] = 'test'
            
            r = client.get('/client/subscription/')
            print(f"Status: {r.status_code}")
            
            if r.status_code == 200:
                html = r.data.decode('utf-8')
                checks = [
                    ('payModal', 'Modal div #payModal'),
                    ('upi_qr_code.png', 'QR image src'),
                    ('openPayModal', 'openPayModal function'),
                    ('pmSuccessOverlay', 'Success overlay'),
                    ('/client/subscription/send-otp', 'send-otp URL compiled'),
                    ('/client/subscription/verify-upi-qr', 'verify-upi URL compiled'),
                    ('/client/subscription/create-order', 'create-order URL compiled'),
                    ('/client/subscription/verify-payment', 'verify-payment URL compiled'),
                    ('checkout.razorpay.com/v1/checkout.js', 'Razorpay Standard Checkout SDK'),
                    ('pm-tab', 'Tab buttons CSS class'),
                    ('panelUpi', 'UPI panel'),
                    ('panelRzp', 'Razorpay panel'),
                    ('pmSwitchTab', 'Tab switch JS function'),
                    ('pmSubmitUpi', 'UPI submit function'),
                    ('pmStartRazorpayCheckout', 'Razorpay Standard Checkout start function'),
                    ('pm-panel-content', 'Panel content class'),
                    ('pm-open', 'Modal open class'),
                    ('pmShowSuccess', 'Success overlay function'),
                    ('Upgrade to', 'Upgrade button text'),
                ]
                print("\nContent checks:")
                all_ok = True
                for text, label in checks:
                    found = text in html
                    if not found: all_ok = False
                    print(f"  {'✓' if found else '✗ MISSING'} {label}")
                
                print(f"\nOverall: {'✅ ALL GOOD' if all_ok else '❌ Some items missing'}")
                
                if 'TemplateSyntaxError' in html or 'Internal Server Error' in html:
                    print("\n!!! TEMPLATE ERROR !!!")
                    idx = html.find('TemplateSyntaxError')
                    if idx == -1: idx = html.find('Internal Server Error')
                    print(html[max(0,idx-100):idx+500])
                
                # Check Subscribe Now is present for non-current plans
                sub_count = html.count('openPayModal')
                print(f"\n'openPayModal' call count: {sub_count} (expect 2-3 for non-active plans)")
                
            else:
                print(r.data.decode('utf-8')[:1000])

print("\n=== DONE ===")

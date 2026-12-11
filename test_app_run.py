"""Quick app startup test"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from app import create_app
    app = create_app()
    
    # Test subscription routes exist
    with app.test_client() as client:
        # Test static file serving
        r = client.get('/static/images/upi_qr_code.png')
        print(f"QR PNG status: {r.status_code}")
        
        # Test subscription page redirects (not logged in)
        r2 = client.get('/client/subscription/')
        print(f"Subscription page (anon): {r2.status_code} -> {r2.headers.get('Location', 'no redirect')}")
        
        # Test all subscription routes
        with app.app_context():
            from flask import url_for
            routes = ['subscription.pricing', 'subscription.create_order', 
                      'subscription.send_otp', 'subscription.verify_upi_qr',
                      'subscription.verify_payment', 'subscription.cancel_subscription']
            for route in routes:
                try:
                    u = url_for(route)
                    print(f"  ROUTE OK: {route} -> {u}")
                except Exception as ex:
                    print(f"  ROUTE ERR: {route} -> {ex}")
    
    print("\n=== APP STARTUP: OK ===")
except Exception as e:
    import traceback
    print(f"ERROR: {e}")
    traceback.print_exc()

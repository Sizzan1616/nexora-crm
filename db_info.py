import sqlite3

conn = sqlite3.connect('instance/crm.db')
cur = conn.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print("=== NEXORA CRM Database ===")
print(f"Tables ({len(tables)}):", tables)
print()

counts = ['users', 'customers', 'leads', 'products', 'orders', 'invoices',
          'followups', 'email_campaigns', 'subscription_payments', 'notifications']
for t in counts:
    try:
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        print(f"  {t:28s}: {cur.fetchone()[0]} records")
    except:
        pass

print()
print("=== Client Users ===")
cur.execute("SELECT email, role, plan, subscription_status FROM users ORDER BY id")
for r in cur.fetchall():
    print(f"  {r[0]:35s} | {r[1]:7s} | {r[2]:10s} | {r[3]}")

conn.close()
print("\n[OK] Database is connected and working!")

"""Quick app import check."""
from app import create_app
app = create_app('development')
rules = list(app.url_map.iter_rules())
print(f"[OK] App created successfully with {len(rules)} routes")
# Show blueprint list
blueprints = list(app.blueprints.keys())
print(f"[OK] Blueprints: {blueprints}")

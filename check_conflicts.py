"""Check base.html and CSS for potential conflicts with payment modal"""
import re

# Check base.html for CSRF and any modal elements
with open(r'app\templates\base.html', encoding='utf-8') as f:
    base = f.read()

print("=== BASE.HTML CHECKS ===")
print(f"csrf-token meta: {'FOUND' if 'csrf-token' in base else 'MISSING !!!!'}")
print(f"modal-backdrop CSS class: {'FOUND' in base if 'modal-backdrop' in base else 'NOT FOUND (good)'}")
print(f"modal-backdrop: {'FOUND' if 'modal-backdrop' in base else 'NOT found'}")

# Find csrf meta line
for i, line in enumerate(base.split('\n'), 1):
    if 'csrf' in line.lower():
        print(f"  Line {i}: {line.strip()}")

print()

# Check CSS for modal issues
with open(r'app\static\css\app.css', encoding='utf-8') as f:
    css = f.read()

print("=== CSS CHECKS ===")
# Find z-index values
for i, line in enumerate(css.split('\n'), 1):
    if 'z-index' in line and any(c.isdigit() for c in line):
        print(f"  Line {i}: {line.strip()}")

print()
# Find modal CSS
modal_found = []
for i, line in enumerate(css.split('\n'), 1):
    if 'modal' in line.lower():
        modal_found.append(f"  Line {i}: {line.strip()}")
if modal_found:
    print("Modal CSS found:")
    for m in modal_found[:20]:
        print(m)
else:
    print("No .modal CSS in app.css")

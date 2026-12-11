"""Check dark mode CSS variables and find all hardcoded colors in templates"""
import os, re

project = r"C:\Users\Admin\.gemini\antigravity\scratch\Smart-AI-CRM"

# Check dark theme in app.css
css_path = os.path.join(project, r"app\static\css\app.css")
with open(css_path, encoding='utf-8') as f:
    css = f.read()

# Find dark theme block
dark_start = css.find('[data-theme="dark"]')
if dark_start == -1:
    dark_start = css.find("[data-theme='dark']")
print(f"Dark theme CSS starts at char: {dark_start}")
# Count occurrences
dark_count = css.count('[data-theme="dark"]')
print(f"Dark theme rules count: {dark_count}")

# Find the main dark block
lines = css.split('\n')
dark_lines = [(i+1, l.strip()) for i, l in enumerate(lines) if 'data-theme' in l]
print(f"\nDark theme rules at lines:")
for ln, l in dark_lines[:30]:
    print(f"  {ln}: {l}")

# Check which CSS vars are defined for dark
print("\n--- Looking for dark theme variable overrides ---")
dark_idx = css.find('[data-theme="dark"] {')
if dark_idx != -1:
    block_end = css.find('\n}', dark_idx)
    dark_block = css[dark_idx:block_end+2]
    print(dark_block[:2000])

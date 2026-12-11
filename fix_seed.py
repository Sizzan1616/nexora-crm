"""Fix seed_data.py status_pool bug."""
with open(r'C:\Users\Admin\.gemini\antigravity\scratch\Smart-AI-CRM\seed_data.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find and fix the corrupted line
bad = '([" Paid\\] * 20 + [\\Pending\\] * 15 + [\\Pending\\] * 10 + [\\Draft\\] * 5)'
good = '(["Paid"] * 20 + ["Pending"] * 15 + ["Pending"] * 10 + ["Draft"] * 5)'

if bad in content:
    content = content.replace(bad, good)
    print("Fixed corrupted line.")
else:
    # Try alternative - scan for the status_pool line and replace it
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if 'status_pool' in line and 'Paid' in line and 'Draft' in line:
            print(f"Line {i+1}: {repr(line)}")
            lines[i] = '    status_pool = (["Paid"] * 20 + ["Pending"] * 15 + ["Pending"] * 10 + ["Draft"] * 5)'
            print(f"Fixed to: {lines[i]}")
    content = '\n'.join(lines)

with open(r'C:\Users\Admin\.gemini\antigravity\scratch\Smart-AI-CRM\seed_data.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("Done.")

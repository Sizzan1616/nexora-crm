"""
Standalone Local Web Database Viewer for NEXORA CRM
Opens directly in your browser on http://localhost:8080
"""
import sqlite3
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse
import json

DB_PATH = r"C:\Users\Admin\.gemini\antigravity\scratch\Smart-AI-CRM\instance\crm.db"

class DBViewerHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        selected_table = params.get('table', ['users'])[0]

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Get all table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
        tables = [r[0] for r in cursor.fetchall()]

        # Get columns and data for selected table
        columns = []
        rows = []
        total_rows = 0
        if selected_table in tables:
            cursor.execute(f"PRAGMA table_info({selected_table});")
            columns = [c[1] for c in cursor.fetchall()]
            
            cursor.execute(f"SELECT COUNT(*) FROM {selected_table};")
            total_rows = cursor.fetchone()[0]

            cursor.execute(f"SELECT * FROM {selected_table} LIMIT 100;")
            rows = cursor.fetchall()

        conn.close()

        # Build clean modern HTML
        tables_html = "".join([
            f'<a href="/?table={t}" class="tab-link {"active" if t == selected_table else ""}">{t}</a>'
            for t in tables
        ])

        headers_html = "".join([f'<th>{col}</th>' for col in columns])
        
        rows_html = ""
        for r in rows:
            tds = "".join([f'<td>{"" if v is None else str(v)}</td>' for v in r])
            rows_html += f"<tr>{tds}</tr>"

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>NEXORA CRM - Database Inspector</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    body {{ background: #0F172A; color: #F8FAFC; display: flex; height: 100vh; overflow: hidden; }}
    
    /* Sidebar */
    .sidebar {{ width: 260px; background: #1E293B; border-right: 1px solid #334155; display: flex; flex-direction: column; }}
    .sidebar-header {{ padding: 20px; border-bottom: 1px solid #334155; }}
    .sidebar-header h2 {{ font-size: 1.1rem; color: #818CF8; font-weight: 800; }}
    .sidebar-header p {{ font-size: 0.75rem; color: #94A3B8; margin-top: 4px; }}
    
    .table-list {{ flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 4px; }}
    .tab-link {{ display: block; padding: 10px 14px; color: #CBD5E1; text-decoration: none; border-radius: 8px; font-size: 0.88rem; font-weight: 600; transition: all 0.15s; }}
    .tab-link:hover {{ background: #334155; color: #FFF; }}
    .tab-link.active {{ background: #4F46E5; color: #FFF; box-shadow: 0 4px 12px rgba(79,70,229,0.3); }}

    /* Main Content */
    .content {{ flex: 1; display: flex; flex-direction: column; background: #0F172A; overflow: hidden; }}
    .top-bar {{ padding: 20px 24px; border-bottom: 1px solid #334155; background: #1E293B; display: flex; justify-content: space-between; align-items: center; }}
    .top-bar h1 {{ font-size: 1.3rem; font-weight: 700; color: #FFF; }}
    .top-bar span {{ font-size: 0.85rem; color: #34D399; background: rgba(52,211,153,0.15); padding: 4px 12px; border-radius: 999px; font-weight: 600; }}

    .table-container {{ flex: 1; overflow: auto; padding: 24px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; text-align: left; background: #1E293B; border-radius: 10px; overflow: hidden; }}
    th {{ background: #26334D; color: #94A3B8; padding: 12px 16px; font-weight: 700; border-bottom: 1px solid #334155; position: sticky; top: 0; }}
    td {{ padding: 12px 16px; border-bottom: 1px solid #26334D; color: #E2E8F0; max-width: 300px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    tr:hover td {{ background: #243047; }}
  </style>
</head>
<body>
  <div class="sidebar">
    <div class="sidebar-header">
      <h2>📁 CRM DATABASE</h2>
      <p>sqlite:///instance/crm.db</p>
    </div>
    <div class="table-list">
      {tables_html}
    </div>
  </div>

  <div class="content">
    <div class="top-bar">
      <h1>Table: <code>{selected_table}</code></h1>
      <span>Total Records: {total_rows}</span>
    </div>

    <div class="table-container">
      <table>
        <thead>
          <tr>{headers_html}</tr>
        </thead>
        <tbody>
          {rows_html if rows else '<tr><td colspan="' + str(len(columns) or 1) + '" style="text-align:center; padding: 40px; color: #64748B;">No rows in this table</td></tr>'}
        </tbody>
      </table>
    </div>
  </div>
</body>
</html>"""

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8080), DBViewerHandler)
    print("Serving DB Viewer on http://127.0.0.1:8080 ...")
    server.serve_forever()

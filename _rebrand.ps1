$base = 'C:\Users\Admin\.gemini\antigravity\scratch\Smart-AI-CRM\app\templates'
$files = @(
  'admin\activity_logs.html',
  'admin\campaigns.html',
  'admin\dashboard.html',
  'admin\subscriptions.html',
  'client\ai_assistant.html',
  'client\customers.html',
  'client\customer_form.html',
  'client\dashboard.html',
  'client\email_campaign_detail.html',
  'client\email_generator.html',
  'client\email_marketing.html',
  'client\email_new_campaign.html',
  'client\followups.html',
  'client\invoices.html',
  'client\invoice_detail.html',
  'client\leads.html',
  'client\notifications.html',
  'client\products.html',
  'client\profile.html',
  'client\reports.html',
  'client\sales.html',
  'client\subscription.html',
  'client\support.html',
  'errors\404.html',
  'errors\500.html'
)
foreach ($f in $files) {
  $path = Join-Path $base $f
  $content = Get-Content $path -Raw -Encoding UTF8
  $updated = $content -replace 'Smart CRM AI Engine \(Local Assistant\)', 'NEXORA AI Engine (Local Assistant)'
  $updated = $updated -replace 'Smart CRM', 'NEXORA CRM'
  if ($updated -ne $content) {
    Set-Content $path $updated -Encoding UTF8 -NoNewline
    Write-Host "Updated: $f"
  }
}
Write-Host 'Template pass done.'

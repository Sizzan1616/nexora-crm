$BASE = "C:\Users\Admin\.gemini\antigravity\scratch\Smart-AI-CRM"

$files = @(
    "$BASE\app\services\ai_service.py",
    "$BASE\app\services\email_service.py",
    "$BASE\app\static\js\app.js",
    "$BASE\app\templates\auth\login.html",
    "$BASE\app\templates\auth\register.html",
    "$BASE\app\templates\client\invoice_detail.html",
    "$BASE\app\templates\client\leads.html",
    "$BASE\app\templates\client\notifications.html",
    "$BASE\app\templates\client\products.html",
    "$BASE\app\templates\client\profile.html",
    "$BASE\app\templates\client\reports.html",
    "$BASE\app\templates\client\sales.html",
    "$BASE\app\templates\client\support.html",
    "$BASE\app\templates\errors\404.html",
    "$BASE\app\templates\errors\500.html"
)

foreach ($f in $files) {
    if (Test-Path $f) {
        $content = Get-Content $f -Raw
        $content = $content -replace 'Smart CRM AI Advisor', 'NEXORA AI Advisor'
        $content = $content -replace 'Smart CRM', 'NEXORA CRM'
        $content = $content -replace 'smartcrm_theme', 'nexora_theme'
        $content = $content -replace 'SmartCRM Business Suite', 'NEXORA CRM Business Suite'
        $content = $content -replace 'noreply@smartcrm\.in', 'noreply@nexoracrm.in'
        Set-Content $f $content
        Write-Host "Fixed: $f"
    } else {
        Write-Host "NOT FOUND: $f"
    }
}

Write-Host "Done."

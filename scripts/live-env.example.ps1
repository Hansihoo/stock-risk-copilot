$env:FRED_API_KEY = "your-fred-api-key"
$env:OPENDART_API_KEY = "your-opendart-api-key"
$env:STOCKRISK_SEC_USER_AGENT = "StockRiskCopilot contact@example.com"

# Optional. Keep empty unless this source is explicitly added later.
$env:ALPHA_VANTAGE_API_KEY = ""

Write-Host "Stock Risk live environment variables are set for this PowerShell session."
Write-Host "Check with: stockrisk sources status"

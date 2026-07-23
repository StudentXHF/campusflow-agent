param(
  [string]$BaseUrl = 'http://127.0.0.1:8000'
)

$health = Invoke-RestMethod -Uri "$BaseUrl/health"
if ($health.status -ne 'ok') {
  throw 'Health check failed'
}

$payload = @{
  content = "课程汇报`n截止：2026-07-25 15:00`n地点：主楼101`n材料：PPT、讲稿"
  source = 'smoke-test'
} | ConvertTo-Json
$body = [Text.Encoding]::UTF8.GetBytes($payload)

$action = Invoke-RestMethod -Method Post -Uri "$BaseUrl/api/v1/captures" -ContentType 'application/json; charset=utf-8' -Body $body
$confirmed = Invoke-RestMethod -Method Post -Uri "$BaseUrl/api/v1/actions/$($action.id)/confirm"
$completed = Invoke-RestMethod -Method Post -Uri "$BaseUrl/api/v1/actions/$($action.id)/complete"

[pscustomobject]@{
  Health = $health.status
  Extractor = $health.extractor
  Status = $completed.status
  EvidenceCount = $completed.evidence.Count
}

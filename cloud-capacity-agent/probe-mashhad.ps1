$ErrorActionPreference='Stop'
$folder=Join-Path $env:LOCALAPPDATA 'CloudCapacityAgent'
$file=Join-Path $folder 'credentials.env'
if (!(Test-Path -LiteralPath $file)) { throw 'credentials.env missing in current Windows profile' }
$values=@{}
foreach ($line in [IO.File]::ReadAllLines($file)) {
    $parts=$line.Split('=',2)
    if ($parts.Length -eq 2) { $values[$parts[0].Trim()]=$parts[1] }
}
foreach ($key in 'METABASE_USERNAME','METABASE_PASSWORD','GRAFANA_USERNAME','GRAFANA_PASSWORD') {
    if ([string]::IsNullOrWhiteSpace($values[$key])) { throw "Missing field $key" }
}
function ReportError($stage,$err) {
    $status=$err.Exception.Response.StatusCode
    if ($status) { Write-Output "$stage HTTP $([int]$status)" }
    else { Write-Output "$stage failed: $($err.Exception.GetBaseException().GetType().Name)" }
}
$mb='https://insight.greenweb.ir'
try {
    $body=@{username=$values.METABASE_USERNAME;password=$values.METABASE_PASSWORD}|ConvertTo-Json -Compress
    $token=(Invoke-RestMethod "$mb/api/session" -Method Post -ContentType application/json -Body $body -MaximumRedirection 0 -TimeoutSec 20).id
    if (!$token) { throw 'No session' }
    $headers=@{'X-Metabase-Session'=$token}
    $dash=Invoke-RestMethod "$mb/api/dashboard/256" -Headers $headers -MaximumRedirection 0 -TimeoutSec 30
    foreach ($card in $dash.dashcards) {
        if ($card.card.name -in 'CloudOrders-Config','CloudTermination-Config') {
            Write-Output "Metabase verified: $($card.card.name) card=$($card.card.id)"
            $params=@()
            foreach ($m in $card.parameter_mappings) {
                $p=$dash.parameters | Where-Object id -eq $m.parameter_id
                if ($p.slug -eq 'datacenter') { $v=@('MHD') }
                elseif ($p.slug -eq 'date') { $v=[TimeZoneInfo]::ConvertTimeBySystemTimeZoneId([datetime]::UtcNow,'Iran Standard Time').Date.AddDays(-1).ToString('yyyy-MM-dd') }
                else { continue }
                $params+=@{id=$p.id;type=$p.type;target=$m.target;value=$v}
            }
            if ($params.Count -ne 2) { Write-Output 'Daily filter mapping requires verification';continue }
            $query=@{parameters=$params}|ConvertTo-Json -Depth 20 -Compress
            $rows=@(Invoke-RestMethod "$mb/api/card/$($card.card.id)/query/json" -Method Post -Headers $headers -Body $query -ContentType application/json -MaximumRedirection 0 -TimeoutSec 45)
            Write-Output "Daily MHD query succeeded: $($card.card.name)"
        }
    }
} catch { ReportError 'Metabase' $_ }
finally { if ($token) { try { Invoke-RestMethod "$mb/api/session" -Method Delete -Headers $headers -MaximumRedirection 0 -TimeoutSec 10 | Out-Null } catch {} } }
$gf='https://mashhad-monitoring.greenplus.cloud'
try {
    $health=Invoke-RestMethod "$gf/api/health" -MaximumRedirection 0 -TimeoutSec 15
    if (!$health.version) { throw 'Unexpected Grafana response' }
    $body=@{user=$values.GRAFANA_USERNAME;password=$values.GRAFANA_PASSWORD}|ConvertTo-Json -Compress
    Invoke-RestMethod "$gf/login" -Method Post -Body $body -ContentType application/json -SessionVariable gfSession -MaximumRedirection 0 -TimeoutSec 20 | Out-Null
    $dash=Invoke-RestMethod "$gf/api/dashboards/uid/V9C4LOcVk" -WebSession $gfSession -MaximumRedirection 0 -TimeoutSec 20
    if (!$dash.dashboard.uid) { throw 'Dashboard unavailable' }
    Write-Output "Grafana verified: $($dash.dashboard.title)"
} catch { ReportError 'Grafana HTTPS' $_ }

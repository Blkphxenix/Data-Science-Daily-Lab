<#
.SYNOPSIS
    Audits hybrid server fleet telemetry, patch compliance, network health, and ITSM SLA metrics.
.DESCRIPTION
    Reads server telemetry and incident records from CSV, computes exact operational KPIs
    (MTTR, SLA compliance, network latency/packet loss by site, auth anomaly bursts, and
    patch-to-outage impact), prints a structured console report, and exports JSON/CSV artifacts.
#>
[CmdletBinding()]
param(
    [string]$InputCsv = "",
    [string]$OutputDir = ""
)

$ErrorActionPreference = 'Stop'
$scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
if (-not $InputCsv) { $InputCsv = Join-Path $scriptDir "data\server_telemetry_incidents_2026.csv" }
if (-not $OutputDir) { $OutputDir = Join-Path $scriptDir "output" }

function Get-Percentile {
    param(
        [double[]]$Values,
        [double]$Percentile
    )
    if (-not $Values -or $Values.Count -eq 0) { return 0.0 }
    $sorted = $Values | Sort-Object
    $idx = ($Percentile / 100.0) * ($sorted.Count - 1)
    $lo = [int][math]::Floor($idx)
    $hi = [int][math]::Ceiling($idx)
    if ($lo -eq $hi) { return [math]::Round($sorted[$lo], 2) }
    $frac = $idx - $lo
    return [math]::Round($sorted[$lo] + $frac * ($sorted[$hi] - $sorted[$lo]), 2)
}

if (-not (Test-Path -Path $InputCsv)) {
    throw "Input dataset not found: $InputCsv"
}

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$raw = Import-Csv -Path $InputCsv
$records = foreach ($r in $raw) {
    [PSCustomObject]@{
        event_id             = $r.event_id
        timestamp            = $r.timestamp
        hostname             = $r.hostname
        environment          = $r.environment
        region_site          = $r.region_site
        server_role          = $r.server_role
        os_family            = $r.os_family
        cpu_pct              = [double]$r.cpu_pct
        mem_pct              = [double]$r.mem_pct
        disk_io_wait_ms      = [double]$r.disk_io_wait_ms
        net_latency_ms       = [double]$r.net_latency_ms
        packet_loss_pct      = [double]$r.packet_loss_pct
        failed_auth_attempts = [int]$r.failed_auth_attempts
        patch_status         = $r.patch_status
        incident_severity    = $r.incident_severity
        incident_category    = $r.incident_category
        mttr_minutes         = [double]$r.mttr_minutes
        sla_target_minutes   = [int]$r.sla_target_minutes
        sla_breached         = ($r.sla_breached -eq 'True')
        downtime_minutes     = [double]$r.downtime_minutes
    }
}

$totalEvents = $records.Count
$uniqueHosts = ($records | Select-Object -ExpandProperty hostname -Unique).Count
$breachedTotal = ($records | Where-Object { $_.sla_breached }).Count
$slaCompliancePct = [math]::Round((($totalEvents - $breachedTotal) / $totalEvents) * 100.0, 2)
$slaBreachPct = [math]::Round(($breachedTotal / $totalEvents) * 100.0, 2)
$totalDowntimeMin = [math]::Round(($records | Measure-Object -Property downtime_minutes -Sum).Sum, 1)
$totalDowntimeHrs = [math]::Round($totalDowntimeMin / 60.0, 2)
$overallMeanMttr = [math]::Round(($records | Measure-Object -Property mttr_minutes -Average).Average, 2)
$overallMedianMttr = Get-Percentile -Values ($records | ForEach-Object { $_.mttr_minutes }) -Percentile 50

$patchOrder = @('Compliant', 'Pending_Reboot', 'Outdated_Critical')
$patchMetrics = foreach ($p in $patchOrder) {
    $grp = @($records | Where-Object { $_.patch_status -eq $p })
    $cnt = $grp.Count
    $br = @($grp | Where-Object { $_.sla_breached }).Count
    $dt = ($grp | Measure-Object -Property downtime_minutes -Sum).Sum
    [PSCustomObject]@{
        patch_status       = $p
        incidents          = $cnt
        share_pct          = [math]::Round(($cnt / $totalEvents) * 100.0, 2)
        sla_breaches       = $br
        sla_breach_pct     = [math]::Round(($br / $cnt) * 100.0, 2)
        mean_mttr_min      = [math]::Round(($grp | Measure-Object -Property mttr_minutes -Average).Average, 2)
        total_downtime_min = [math]::Round($dt, 1)
        total_downtime_hrs = [math]::Round($dt / 60.0, 2)
    }
}

$sevOrder = @('P1_Critical', 'P2_High', 'P3_Medium', 'P4_Low')
$severityMetrics = foreach ($s in $sevOrder) {
    $grp = @($records | Where-Object { $_.incident_severity -eq $s })
    $cnt = $grp.Count
    $br = @($grp | Where-Object { $_.sla_breached }).Count
    $dt = ($grp | Measure-Object -Property downtime_minutes -Sum).Sum
    $mttrs = @($grp | ForEach-Object { $_.mttr_minutes })
    [PSCustomObject]@{
        severity           = $s
        incidents          = $cnt
        sla_target_min     = $grp[0].sla_target_minutes
        mean_mttr_min      = [math]::Round(($grp | Measure-Object -Property mttr_minutes -Average).Average, 2)
        p95_mttr_min       = Get-Percentile -Values $mttrs -Percentile 95
        sla_breaches       = $br
        sla_breach_pct     = [math]::Round(($br / $cnt) * 100.0, 2)
        total_downtime_hrs = [math]::Round($dt / 60.0, 2)
    }
}

$siteMetrics = $records | Group-Object region_site | Sort-Object Name | ForEach-Object {
    $grp = $_.Group
    $cnt = $grp.Count
    $br = @($grp | Where-Object { $_.sla_breached }).Count
    $dt = ($grp | Measure-Object -Property downtime_minutes -Sum).Sum
    $lats = @($grp | ForEach-Object { $_.net_latency_ms })
    [PSCustomObject]@{
        region_site        = $_.Name
        incidents          = $cnt
        mean_latency_ms    = [math]::Round(($grp | Measure-Object -Property net_latency_ms -Average).Average, 2)
        p95_latency_ms     = Get-Percentile -Values $lats -Percentile 95
        mean_pkt_loss_pct  = [math]::Round(($grp | Measure-Object -Property packet_loss_pct -Average).Average, 2)
        sla_breach_pct     = [math]::Round(($br / $cnt) * 100.0, 2)
        total_downtime_hrs = [math]::Round($dt / 60.0, 2)
    }
}

$authAlerts = @($records | Where-Object { $_.failed_auth_attempts -ge 25 })
$authEdgeOrAd = @($authAlerts | Where-Object { $_.server_role -in @('EdgeGateway', 'DomainController') })
$authTotalAttempts = ($authAlerts | Measure-Object -Property failed_auth_attempts -Sum).Sum
$authMeanAttempts = [math]::Round(($authAlerts | Measure-Object -Property failed_auth_attempts -Average).Average, 2)

$hostRanking = $records | Group-Object hostname | ForEach-Object {
    $grp = $_.Group
    $first = $grp[0]
    $br = @($grp | Where-Object { $_.sla_breached }).Count
    $outdated = @($grp | Where-Object { $_.patch_status -eq 'Outdated_Critical' }).Count
    $dt = ($grp | Measure-Object -Property downtime_minutes -Sum).Sum
    [PSCustomObject]@{
        hostname           = $_.Name
        environment        = $first.environment
        region_site        = $first.region_site
        server_role        = $first.server_role
        incidents          = $grp.Count
        outdated_events    = $outdated
        sla_breaches       = $br
        sla_breach_pct     = [math]::Round(($br / $grp.Count) * 100.0, 2)
        mean_latency_ms    = [math]::Round(($grp | Measure-Object -Property net_latency_ms -Average).Average, 2)
        total_downtime_min = [math]::Round($dt, 1)
    }
} | Sort-Object total_downtime_min -Descending

$summary = [PSCustomObject]@{
    generated_utc        = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    total_events         = $totalEvents
    unique_hosts         = $uniqueHosts
    sla_breached_count   = $breachedTotal
    sla_compliance_pct   = $slaCompliancePct
    sla_breach_pct       = $slaBreachPct
    overall_mean_mttr    = $overallMeanMttr
    overall_median_mttr  = $overallMedianMttr
    total_downtime_min   = $totalDowntimeMin
    total_downtime_hrs   = $totalDowntimeHrs
    auth_anomaly_summary = [PSCustomObject]@{
        threshold_failed_attempts = 25
        flagged_incidents         = $authAlerts.Count
        share_of_fleet_pct        = [math]::Round(($authAlerts.Count / $totalEvents) * 100.0, 2)
        edge_or_ad_count          = $authEdgeOrAd.Count
        edge_or_ad_share_pct      = [math]::Round(($authEdgeOrAd.Count / $authAlerts.Count) * 100.0, 2)
        total_failed_attempts     = $authTotalAttempts
        mean_failed_attempts      = $authMeanAttempts
    }
    patch_compliance     = $patchMetrics
    severity_breakdown   = $severityMetrics
    site_network_health  = $siteMetrics
    top_5_risk_hosts     = @($hostRanking | Select-Object -First 5)
}

$jsonOut = Join-Path $OutputDir "infra_audit_summary.json"
$csvOut = Join-Path $OutputDir "host_risk_ranking.csv"
$summary | ConvertTo-Json -Depth 5 | Set-Content -Path $jsonOut -Encoding UTF8
$hostRanking | Export-Csv -Path $csvOut -NoTypeInformation -Encoding UTF8

Write-Output "=== HYBRID INFRASTRUCTURE AUDIT SUMMARY ==="
Write-Output ("Events: {0} | Hosts: {1} | SLA Compliance: {2}% ({3} breaches) | Total Downtime: {4} hrs" -f $totalEvents, $uniqueHosts, $slaCompliancePct, $breachedTotal, $totalDowntimeHrs)
Write-Output ""
Write-Output "--- Patch Compliance vs SLA & Downtime ---"
$patchMetrics | Format-Table -AutoSize | Out-String | Write-Output
Write-Output "--- ITSM Severity & MTTR ---"
$severityMetrics | Format-Table -AutoSize | Out-String | Write-Output
Write-Output "--- Site Network Telemetry ---"
$siteMetrics | Format-Table -AutoSize | Out-String | Write-Output
Write-Output "--- Auth Anomaly Summary (>=25 failed attempts) ---"
$summary.auth_anomaly_summary | Format-List | Out-String | Write-Output
Write-Output "--- Top 5 Hosts by Downtime ---"
$hostRanking | Select-Object -First 5 | Format-Table -AutoSize | Out-String | Write-Output

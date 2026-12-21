<#
.SYNOPSIS
    Audits Active Directory, VPN, and Bastion authentication logs for security anomalies and containment SLA compliance.
.DESCRIPTION
    Ingests CSV SIEM telemetry, evaluates MFA bypass exposure, ASN origin risk, impossible travel (>850 km/h),
    brute-force bursts (>=15 attempts/15m), privilege escalation attempts, and SOC containment SLA adherence.
    Exports structured JSON summary and high-risk principal ranking CSV to ./output/.
#>
[CmdletBinding()]
param(
    [string]$InputCsv = "",
    [string]$OutputDir = ""
)

$ErrorActionPreference = 'Stop'
$scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
if (-not $InputCsv) { $InputCsv = Join-Path $scriptDir "data\ad_vpn_auth_logs_2026.csv" }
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

function Get-SliceMetrics {
    param([object[]]$Items)
    $count = $Items.Count
    if ($count -eq 0) {
        return [PSCustomObject]@{
            events             = 0
            compromises        = 0
            compromise_pct     = 0.0
            severe_threats     = 0
            severe_threat_pct  = 0.0
            priv_esc_count     = 0
            priv_esc_pct       = 0.0
            sla_breaches       = 0
            sla_breach_pct     = 0.0
            mean_risk_score    = 0.0
            mean_response_min  = 0.0
            p95_response_min   = 0.0
        }
    }
    $compromises = @($Items | Where-Object { $_.soc_disposition -eq 'Confirmed_Compromise' }).Count
    $severe = @($Items | Where-Object { $_.soc_disposition -in @('Confirmed_Compromise', 'Suspicious_Blocked') }).Count
    $privEsc = @($Items | Where-Object { $_.privilege_escalation_attempt }).Count
    $breaches = @($Items | Where-Object { $_.containment_sla_breached }).Count
    $responses = @($Items | ForEach-Object { $_.response_minutes })
    [PSCustomObject]@{
        events            = $count
        compromises       = $compromises
        compromise_pct    = [math]::Round(($compromises / $count) * 100.0, 2)
        severe_threats    = $severe
        severe_threat_pct = [math]::Round(($severe / $count) * 100.0, 2)
        priv_esc_count    = $privEsc
        priv_esc_pct      = [math]::Round(($privEsc / $count) * 100.0, 2)
        sla_breaches      = $breaches
        sla_breach_pct    = [math]::Round(($breaches / $count) * 100.0, 2)
        mean_risk_score   = [math]::Round(($Items | Measure-Object -Property session_risk_score -Average).Average, 2)
        mean_response_min = [math]::Round(($Items | Measure-Object -Property response_minutes -Average).Average, 2)
        p95_response_min  = Get-Percentile -Values $responses -Percentile 95
    }
}

if (-not (Test-Path -Path $InputCsv)) {
    throw "Input dataset not found: $InputCsv"
}
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

$records = foreach ($r in (Import-Csv -Path $InputCsv)) {
    [PSCustomObject]@{
        event_id                     = $r.event_id
        timestamp_utc                = $r.timestamp_utc
        user_principal               = $r.user_principal
        account_tier                 = $r.account_tier
        department                   = $r.department
        auth_channel                 = $r.auth_channel
        source_ip                    = $r.source_ip
        source_country               = $r.source_country
        asn_category                 = $r.asn_category
        mfa_status                   = $r.mfa_status
        failed_attempts_15m          = [int]$r.failed_attempts_15m
        geo_velocity_kmh             = [double]$r.geo_velocity_kmh
        off_hours_flag               = ($r.off_hours_flag -eq 'True')
        ad_account_locked            = ($r.ad_account_locked -eq 'True')
        privilege_escalation_attempt = ($r.privilege_escalation_attempt -eq 'True')
        session_risk_score           = [double]$r.session_risk_score
        soc_disposition              = $r.soc_disposition
        response_minutes             = [double]$r.response_minutes
        sla_target_minutes           = [int]$r.sla_target_minutes
        containment_sla_breached     = ($r.containment_sla_breached -eq 'True')
    }
}

$overall = Get-SliceMetrics -Items $records
$slaCompliancePct = [math]::Round(100.0 - $overall.sla_breach_pct, 2)

$mfaOrder = @('Verified', 'Push_Denied', 'Bypassed_Legacy')
$mfaSummary = foreach ($m in $mfaOrder) {
    $grp = @($records | Where-Object { $_.mfa_status -eq $m })
    $stats = Get-SliceMetrics -Items $grp
    $stats | Add-Member -NotePropertyName mfa_status -NotePropertyValue $m -PassThru
}

$asnOrder = @('Corporate_LAN', 'ISP_Residential', 'Cloud_Hosting', 'Anonymizer_VPN')
$asnSummary = foreach ($a in $asnOrder) {
    $grp = @($records | Where-Object { $_.asn_category -eq $a })
    $stats = Get-SliceMetrics -Items $grp
    $stats | Add-Member -NotePropertyName asn_category -NotePropertyValue $a -PassThru
}

$tierOrder = @('Privileged_Admin', 'Service_Account', 'Standard_User')
$tierSummary = foreach ($t in $tierOrder) {
    $grp = @($records | Where-Object { $_.account_tier -eq $t })
    $stats = Get-SliceMetrics -Items $grp
    $stats | Add-Member -NotePropertyName account_tier -NotePropertyValue $t -PassThru
}

$channelSummary = $records | Group-Object auth_channel | Sort-Object Name | ForEach-Object {
    $stats = Get-SliceMetrics -Items $_.Group
    $stats | Add-Member -NotePropertyName auth_channel -NotePropertyValue $_.Name -PassThru
}

$impossibleTravel = @($records | Where-Object { $_.geo_velocity_kmh -gt 850.0 })
$bruteForce = @($records | Where-Object { $_.failed_attempts_15m -ge 15 })
$lockouts = @($records | Where-Object { $_.ad_account_locked })

$principalRanking = $records | Group-Object user_principal | ForEach-Object {
    $grp = $_.Group
    $stats = Get-SliceMetrics -Items $grp
    [PSCustomObject]@{
        user_principal    = $_.Name
        account_tier      = $grp[0].account_tier
        department        = $grp[0].department
        events            = $stats.events
        compromises       = $stats.compromises
        severe_threats    = $stats.severe_threats
        priv_esc_count    = $stats.priv_esc_count
        sla_breaches      = $stats.sla_breaches
        mean_risk_score   = $stats.mean_risk_score
        mean_response_min = $stats.mean_response_min
    }
} | Sort-Object compromises, severe_threats, mean_risk_score -Descending

$summaryPayload = [PSCustomObject]@{
    total_events          = $records.Count
    unique_principals     = ($records | Select-Object -ExpandProperty user_principal -Unique).Count
    sla_compliance_pct    = $slaCompliancePct
    overall               = $overall
    mfa_exposure          = $mfaSummary
    asn_threat_profile    = $asnSummary
    tier_containment_sla  = $tierSummary
    channel_breakdown     = $channelSummary
    impossible_travel_cnt = $impossibleTravel.Count
    brute_force_cnt       = $bruteForce.Count
    ad_lockouts_total     = $lockouts.Count
}

$summaryPath = Join-Path $OutputDir "ad_auth_audit_summary.json"
$rankingPath = Join-Path $OutputDir "high_risk_accounts.csv"
$summaryPayload | ConvertTo-Json -Depth 6 | Set-Content -Path $summaryPath -Encoding UTF8
$principalRanking | Export-Csv -Path $rankingPath -NoTypeInformation -Encoding UTF8

Write-Host ("AD/VPN Auth Audit Complete | Events: {0} | Compromises: {1} ({2}%) | SLA Compliance: {3}%" -f `
    $records.Count, $overall.compromises, $overall.compromise_pct, $slaCompliancePct)
Write-Host "Exported: $summaryPath"
Write-Host "Exported: $rankingPath"

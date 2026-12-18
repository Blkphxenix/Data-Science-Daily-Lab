<#
.SYNOPSIS
    Deterministic Star Schema dataset generator and BI KPI auditor for Healthcare Outpatient RCM.
.DESCRIPTION
    Generates a normalized Star Schema in ./data/ (dim_date, dim_facility, dim_service_line,
    dim_payer, and fact_patient_encounters with 760 rows), validates referential integrity,
    computes DAX-equivalent KPI aggregations across dimensions and months, and exports
    verification reports to ./output/.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DataDir = Join-Path $ProjectDir "data"
$OutputDir = Join-Path $ProjectDir "output"

foreach ($dir in @($DataDir, $OutputDir)) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir | Out-Null
    }
}

$rng = [System.Random]::new(20261218)

# 1. Build dim_date (2026-06-01 to 2026-11-30: 183 days)
$startDate = [datetime]::ParseExact("2026-06-01", "yyyy-MM-dd", $null)
$endDate   = [datetime]::ParseExact("2026-11-30", "yyyy-MM-dd", $null)

$dimDate = New-Object System.Collections.Generic.List[object]
$dateKeys = New-Object System.Collections.Generic.List[int]
$monthNames = @("", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")

$cursor = $startDate
while ($cursor -le $endDate) {
    $dk = [int]$cursor.ToString("yyyyMMdd")
    $quarter = [int][math]::Ceiling($cursor.Month / 3.0)
    $dow = $cursor.DayOfWeek.ToString()
    $isWeekend = if ($cursor.DayOfWeek -eq [DayOfWeek]::Saturday -or $cursor.DayOfWeek -eq [DayOfWeek]::Sunday) { 1 } else { 0 }

    $dimDate.Add([pscustomobject]@{
        date_key     = $dk
        full_date    = $cursor.ToString("yyyy-MM-dd")
        year         = $cursor.Year
        quarter      = "Q$quarter"
        month_num    = $cursor.Month
        month_name   = $monthNames[$cursor.Month]
        year_month   = $cursor.ToString("yyyy-MM")
        day_of_week  = $dow
        is_weekend   = $isWeekend
    })
    $dateKeys.Add($dk)
    $cursor = $cursor.AddDays(1)
}
$dimDate | Export-Csv -Path (Join-Path $DataDir "dim_date.csv") -NoTypeInformation -Encoding UTF8

# 2. Build dim_facility (4 outpatient facilities)
$dimFacility = @(
    [pscustomobject]@{ facility_id = "FAC-01"; facility_name = "North Metro Clinic";      region = "North";   facility_type = "Multi_Specialty";     exam_rooms = 18; monthly_fixed_overhead = 2500.00 }
    [pscustomobject]@{ facility_id = "FAC-02"; facility_name = "Central Specialty Hub";   region = "Central"; facility_type = "Specialty_Surgical";  exam_rooms = 24; monthly_fixed_overhead = 3500.00 }
    [pscustomobject]@{ facility_id = "FAC-03"; facility_name = "South Urgent & Imaging";  region = "South";   facility_type = "Urgent_Diagnostic";   exam_rooms = 14; monthly_fixed_overhead = 2200.00 }
    [pscustomobject]@{ facility_id = "FAC-04"; facility_name = "West Outpatient Pavilion";region = "West";    facility_type = "Multi_Specialty";     exam_rooms = 20; monthly_fixed_overhead = 2300.00 }
)
$dimFacility | Export-Csv -Path (Join-Path $DataDir "dim_facility.csv") -NoTypeInformation -Encoding UTF8

# 3. Build dim_service_line (12 service lines across 4 departments)
$dimService = @(
    [pscustomobject]@{ service_id = "SVC-101"; service_name = "Echocardiography & Doppler";   department = "Cardiology";          cpt_group = "93306"; standard_charge = 1150.00; direct_clinical_cost = 390.00; requires_prior_auth = 1 }
    [pscustomobject]@{ service_id = "SVC-102"; service_name = "Cardiac Stress & Holter";      department = "Cardiology";          cpt_group = "93015"; standard_charge = 780.00;  direct_clinical_cost = 245.00; requires_prior_auth = 0 }
    [pscustomobject]@{ service_id = "SVC-103"; service_name = "Cardiology Consult Level 4";   department = "Cardiology";          cpt_group = "99214"; standard_charge = 460.00;  direct_clinical_cost = 150.00; requires_prior_auth = 0 }
    [pscustomobject]@{ service_id = "SVC-201"; service_name = "Outpatient Arthroscopy Prep";  department = "Orthopedics";         cpt_group = "29881"; standard_charge = 1950.00; direct_clinical_cost = 760.00; requires_prior_auth = 1 }
    [pscustomobject]@{ service_id = "SVC-202"; service_name = "Physical Therapy Rehab Pack";  department = "Orthopedics";         cpt_group = "97110"; standard_charge = 420.00;  direct_clinical_cost = 165.00; requires_prior_auth = 0 }
    [pscustomobject]@{ service_id = "SVC-203"; service_name = "Joint Injection Ultrasound";   department = "Orthopedics";         cpt_group = "20611"; standard_charge = 690.00;  direct_clinical_cost = 220.00; requires_prior_auth = 1 }
    [pscustomobject]@{ service_id = "SVC-301"; service_name = "Contrast MRI Scan";            department = "Diagnostics_Imaging"; cpt_group = "70553"; standard_charge = 1680.00; direct_clinical_cost = 510.00; requires_prior_auth = 1 }
    [pscustomobject]@{ service_id = "SVC-302"; service_name = "Multi-Slice CT Angiography";   department = "Diagnostics_Imaging"; cpt_group = "71275"; standard_charge = 1420.00; direct_clinical_cost = 440.00; requires_prior_auth = 1 }
    [pscustomobject]@{ service_id = "SVC-303"; service_name = "Digital X-Ray & Panel";        department = "Diagnostics_Imaging"; cpt_group = "71046"; standard_charge = 310.00;  direct_clinical_cost = 85.00;  requires_prior_auth = 0 }
    [pscustomobject]@{ service_id = "SVC-401"; service_name = "Comprehensive Preventive Visit"; department = "Primary_Care";        cpt_group = "99396"; standard_charge = 340.00;  direct_clinical_cost = 115.00; requires_prior_auth = 0 }
    [pscustomobject]@{ service_id = "SVC-402"; service_name = "Chronic Care Management";      department = "Primary_Care";        cpt_group = "99490"; standard_charge = 260.00;  direct_clinical_cost = 90.00;  requires_prior_auth = 0 }
    [pscustomobject]@{ service_id = "SVC-403"; service_name = "Acute Urgent Triage Visit";    department = "Primary_Care";        cpt_group = "99204"; standard_charge = 390.00;  direct_clinical_cost = 135.00; requires_prior_auth = 0 }
)
$dimService | Export-Csv -Path (Join-Path $DataDir "dim_service_line.csv") -NoTypeInformation -Encoding UTF8

# 4. Build dim_payer (6 payers across 4 payer classes)
$dimPayer = @(
    [pscustomobject]@{ payer_id = "PAY-01"; payer_name = "BlueShield Commercial PPO"; payer_class = "Commercial_PPO";     contract_rate = 0.74; base_ar_days = 24; denial_risk_factor = 0.06 }
    [pscustomobject]@{ payer_id = "PAY-02"; payer_name = "Aetna Enterprise PPO";      payer_class = "Commercial_PPO";     contract_rate = 0.72; base_ar_days = 27; denial_risk_factor = 0.08 }
    [pscustomobject]@{ payer_id = "PAY-03"; payer_name = "CarePlus Medicare Adv";     payer_class = "Medicare_Advantage"; contract_rate = 0.61; base_ar_days = 34; denial_risk_factor = 0.13 }
    [pscustomobject]@{ payer_id = "PAY-04"; payer_name = "StateHealth Medicaid";      payer_class = "Medicaid_Managed";   contract_rate = 0.48; base_ar_days = 46; denial_risk_factor = 0.24 }
    [pscustomobject]@{ payer_id = "PAY-05"; payer_name = "MetroCare Medicaid";        payer_class = "Medicaid_Managed";   contract_rate = 0.50; base_ar_days = 43; denial_risk_factor = 0.21 }
    [pscustomobject]@{ payer_id = "PAY-06"; payer_name = "Uninsured Self-Pay";        payer_class = "Self_Pay";           contract_rate = 0.40; base_ar_days = 58; denial_risk_factor = 0.28 }
)
$dimPayer | Export-Csv -Path (Join-Path $DataDir "dim_payer.csv") -NoTypeInformation -Encoding UTF8

# Lookup maps
$facMap = @{}; foreach ($f in $dimFacility) { $facMap[$f.facility_id] = $f }
$svcMap = @{}; foreach ($s in $dimService)  { $svcMap[$s.service_id]  = $s }
$payMap = @{}; foreach ($p in $dimPayer)    { $payMap[$p.payer_id]    = $p }
$dateMap = @{}; foreach ($d in $dimDate)    { $dateMap[$d.date_key]   = $d }

# 5. Generate fact_patient_encounters (760 rows)
$facts = New-Object System.Collections.Generic.List[object]

for ($i = 1; $i -le 760; $i++) {
    $encId = "ENC-2026-{0:D4}" -f $i

    # Date weighting: slight Q4 volume ramp (Sep-Nov heavier than Jun)
    $mRoll = $rng.NextDouble()
    if ($mRoll -lt 0.13)     { $targetMonth = "2026-06" }
    elseif ($mRoll -lt 0.28) { $targetMonth = "2026-07" }
    elseif ($mRoll -lt 0.44) { $targetMonth = "2026-08" }
    elseif ($mRoll -lt 0.62) { $targetMonth = "2026-09" }
    elseif ($mRoll -lt 0.81) { $targetMonth = "2026-10" }
    else                     { $targetMonth = "2026-11" }

    $monthDates = @($dimDate | Where-Object { $_.year_month -eq $targetMonth })
    # Prefer weekdays (88%) vs weekends
    $wkDates = @($monthDates | Where-Object { $_.is_weekend -eq 0 })
    if ($rng.NextDouble() -lt 0.88 -and $wkDates.Count -gt 0) {
        $dObj = $wkDates[$rng.Next($wkDates.Count)]
    } else {
        $dObj = $monthDates[$rng.Next($monthDates.Count)]
    }

    # Facility selection
    $fRoll = $rng.NextDouble()
    if ($fRoll -lt 0.26)     { $facId = "FAC-01" }
    elseif ($fRoll -lt 0.56) { $facId = "FAC-02" }
    elseif ($fRoll -lt 0.78) { $facId = "FAC-03" }
    else                     { $facId = "FAC-04" }

    # Service line correlated with facility profile
    $sRoll = $rng.NextDouble()
    if ($facId -eq "FAC-02") {
        # Specialty surgical & cardiology heavier
        $svcChoices = @("SVC-101","SVC-101","SVC-102","SVC-201","SVC-201","SVC-203","SVC-301","SVC-302","SVC-103","SVC-202")
        $svcId = $svcChoices[$rng.Next($svcChoices.Count)]
    } elseif ($facId -eq "FAC-03") {
        # Urgent & Imaging heavy
        $svcChoices = @("SVC-301","SVC-301","SVC-302","SVC-303","SVC-403","SVC-403","SVC-203","SVC-102")
        $svcId = $svcChoices[$rng.Next($svcChoices.Count)]
    } else {
        $svcId = $dimService[$rng.Next($dimService.Count)].service_id
    }

    # Payer selection correlated with facility
    $pRoll = $rng.NextDouble()
    if ($facId -eq "FAC-03") {
        # Higher Medicaid / Self-pay at South Urgent & Imaging
        if ($pRoll -lt 0.16)     { $payId = "PAY-01" }
        elseif ($pRoll -lt 0.28) { $payId = "PAY-02" }
        elseif ($pRoll -lt 0.46) { $payId = "PAY-03" }
        elseif ($pRoll -lt 0.70) { $payId = "PAY-04" }
        elseif ($pRoll -lt 0.88) { $payId = "PAY-05" }
        else                     { $payId = "PAY-06" }
    } elseif ($facId -eq "FAC-02") {
        if ($pRoll -lt 0.34)     { $payId = "PAY-01" }
        elseif ($pRoll -lt 0.58) { $payId = "PAY-02" }
        elseif ($pRoll -lt 0.80) { $payId = "PAY-03" }
        elseif ($pRoll -lt 0.89) { $payId = "PAY-04" }
        elseif ($pRoll -lt 0.96) { $payId = "PAY-05" }
        else                     { $payId = "PAY-06" }
    } else {
        if ($pRoll -lt 0.28)     { $payId = "PAY-01" }
        elseif ($pRoll -lt 0.48) { $payId = "PAY-02" }
        elseif ($pRoll -lt 0.70) { $payId = "PAY-03" }
        elseif ($pRoll -lt 0.82) { $payId = "PAY-04" }
        elseif ($pRoll -lt 0.93) { $payId = "PAY-05" }
        else                     { $payId = "PAY-06" }
    }

    $svc = $svcMap[$svcId]
    $pay = $payMap[$payId]

    $units = 1
    if ($svc.department -eq "Orthopedics" -or $svc.service_id -eq "SVC-303") {
        if ($rng.NextDouble() -lt 0.28) { $units = 2 }
    }

    $grossCharge = [math]::Round($svc.standard_charge * $units, 2)
    $directCost  = [math]::Round($svc.direct_clinical_cost * $units * (0.95 + 0.10 * $rng.NextDouble()), 2)

    # Contractual adjustment (Self-Pay receives sliding discount ~25% instead of insurer fee schedule)
    if ($pay.payer_class -eq "Self_Pay") {
        $adjRate = 0.25 + 0.05 * $rng.NextDouble()
    } else {
        $adjRate = (1.0 - $pay.contract_rate) + (($rng.NextDouble() - 0.5) * 0.04)
    }
    $contractAdj = [math]::Round($grossCharge * $adjRate, 2)
    $netExpected = [math]::Round($grossCharge - $contractAdj, 2)

    # Denial probability driven by payer risk, prior-auth requirement, and FAC-03 workflow bottleneck
    $denialProb = $pay.denial_risk_factor
    if ($svc.requires_prior_auth -eq 1) { $denialProb += 0.09 }
    if ($facId -eq "FAC-03")            { $denialProb += 0.10 }
    if ($facId -eq "FAC-03" -and $svc.requires_prior_auth -eq 1) { $denialProb += 0.08 }
    if ($dObj.year_month -in @("2026-10", "2026-11") -and $svc.department -eq "Diagnostics_Imaging") {
        $denialProb += 0.06
    }
    $denialProb = [math]::Min(0.62, [math]::Max(0.03, $denialProb))

    $claimRoll = $rng.NextDouble()
    if ($claimRoll -lt $denialProb) {
        $claimStatus = "Denied"
        $firstPassClean = 0

        $rRoll = $rng.NextDouble()
        if ($svc.requires_prior_auth -eq 1 -and $rRoll -lt 0.60) {
            $denialReason = "Missing_Prior_Auth"
        } elseif ($rRoll -lt 0.78) {
            $denialReason = "Coding_Mismatch"
        } elseif ($rRoll -lt 0.92) {
            $denialReason = "Eligibility_Expired"
        } else {
            $denialReason = "Timely_Filing"
        }

        # Partial appeal recovery only on ~22% of denied claims (mainly commercial/medicare)
        if ($pay.payer_class -ne "Self_Pay" -and $rng.NextDouble() -lt 0.22) {
            $collected = [math]::Round($netExpected * (0.35 + 0.25 * $rng.NextDouble()), 2)
        } else {
            $collected = 0.00
        }
        $daysInAr = [int][math]::Round($pay.base_ar_days + 28 + $rng.Next(26))
    } elseif ($claimRoll -lt ($denialProb + 0.11)) {
        $claimStatus = "Paid_Partial"
        $firstPassClean = 0
        $denialReason = "None"
        $collectRatio = if ($pay.payer_class -eq "Self_Pay") { 0.42 + 0.25 * $rng.NextDouble() } else { 0.72 + 0.18 * $rng.NextDouble() }
        $collected = [math]::Round($netExpected * $collectRatio, 2)
        $daysInAr = [int][math]::Round($pay.base_ar_days + 10 + $rng.Next(18))
    } elseif ($dObj.year_month -eq "2026-11" -and $rng.NextDouble() -lt 0.16) {
        $claimStatus = "Pending_AR"
        $firstPassClean = 1
        $denialReason = "None"
        $collected = 0.00
        $daysInAr = [int][math]::Round($pay.base_ar_days + 6 + $rng.Next(14))
    } else {
        $claimStatus = "Paid_Full"
        $firstPassClean = 1
        $denialReason = "None"
        if ($pay.payer_class -eq "Self_Pay") {
            # Even "Paid_Full" self-pay often settles slightly below billed discounted rate or full
            $collected = [math]::Round($netExpected * (0.82 + 0.18 * $rng.NextDouble()), 2)
        } else {
            $collected = $netExpected
        }
        $daysInAr = [int][math]::Max(7, [math]::Round($pay.base_ar_days + ($rng.Next(13) - 6)))
    }

    $facts.Add([pscustomobject]@{
        encounter_id           = $encId
        date_key               = $dObj.date_key
        facility_id            = $facId
        service_id             = $svcId
        payer_id               = $payId
        claim_status           = $claimStatus
        denial_reason          = $denialReason
        units_billed           = $units
        gross_charge           = [math]::Round($grossCharge, 2)
        contractual_adjustment = [math]::Round($contractAdj, 2)
        net_expected_revenue   = [math]::Round($netExpected, 2)
        collected_amount       = [math]::Round($collected, 2)
        direct_cost            = [math]::Round($directCost, 2)
        days_in_ar             = $daysInAr
        first_pass_clean       = $firstPassClean
    })
}

$facts | Export-Csv -Path (Join-Path $DataDir "fact_patient_encounters.csv") -NoTypeInformation -Encoding UTF8

# 6. Referential Integrity Audit
$orphanDate = @($facts | Where-Object { -not $dateMap.ContainsKey($_.date_key) }).Count
$orphanFac  = @($facts | Where-Object { -not $facMap.ContainsKey($_.facility_id) }).Count
$orphanSvc  = @($facts | Where-Object { -not $svcMap.ContainsKey($_.service_id) }).Count
$orphanPay  = @($facts | Where-Object { -not $payMap.ContainsKey($_.payer_id) }).Count

# Helper for KPI calculation on a subset of fact rows
function Get-RcmKpis {
    param([object[]]$Subset, [double]$FixedOverhead = 0.0)
    $n = $Subset.Count
    if ($n -eq 0) { return $null }
    $gross     = ($Subset | Measure-Object -Property gross_charge -Sum).Sum
    $adj       = ($Subset | Measure-Object -Property contractual_adjustment -Sum).Sum
    $netExp    = ($Subset | Measure-Object -Property net_expected_revenue -Sum).Sum
    $collected = ($Subset | Measure-Object -Property collected_amount -Sum).Sum
    $dirCost   = ($Subset | Measure-Object -Property direct_cost -Sum).Sum
    $avgAr     = ($Subset | Measure-Object -Property days_in_ar -Average).Average
    $cleanCnt  = ($Subset | Where-Object { $_.first_pass_clean -eq 1 }).Count
    $denied    = @($Subset | Where-Object { $_.claim_status -eq "Denied" })
    $denCnt    = $denied.Count
    $denLeak   = 0.0
    if ($denCnt -gt 0) {
        $denLeak = ($denied | ForEach-Object { $_.net_expected_revenue - $_.collected_amount } | Measure-Object -Sum).Sum
    }
    $ncr       = if ($netExp -gt 0) { ($collected / $netExp) * 100.0 } else { 0.0 }
    $denRate   = ($denCnt / $n) * 100.0
    $fpy       = ($cleanCnt / $n) * 100.0
    $contrib   = $collected - $dirCost
    $contribPct = if ($collected -gt 0) { ($contrib / $collected) * 100.0 } else { 0.0 }
    $opMargin  = $contrib - $FixedOverhead

    return [pscustomobject]@{
        encounters            = $n
        gross_charges         = [math]::Round($gross, 2)
        contractual_adj       = [math]::Round($adj, 2)
        net_expected_revenue  = [math]::Round($netExp, 2)
        collected_amount      = [math]::Round($collected, 2)
        direct_cost           = [math]::Round($dirCost, 2)
        contribution_margin   = [math]::Round($contrib, 2)
        contribution_pct      = [math]::Round($contribPct, 2)
        fixed_overhead        = [math]::Round($FixedOverhead, 2)
        operating_margin      = [math]::Round($opMargin, 2)
        net_collection_rate   = [math]::Round($ncr, 2)
        denied_count          = $denCnt
        denial_rate_pct       = [math]::Round($denRate, 2)
        first_pass_yield_pct  = [math]::Round($fpy, 2)
        avg_days_in_ar        = [math]::Round($avgAr, 2)
        denial_leakage_usd    = [math]::Round($denLeak, 2)
    }
}

$totalOverhead6M = (($dimFacility | Measure-Object -Property monthly_fixed_overhead -Sum).Sum) * 6.0
$globalKpi = Get-RcmKpis -Subset $facts -FixedOverhead $totalOverhead6M

Write-Host "=== STAR SCHEMA INTEGRITY AUDIT ==="
Write-Host ("dim_date={0} | dim_facility={1} | dim_service_line={2} | dim_payer={3} | fact_patient_encounters={4}" -f $dimDate.Count, $dimFacility.Count, $dimService.Count, $dimPayer.Count, $facts.Count)
Write-Host ("Orphan Keys -> date:{0}, facility:{1}, service:{2}, payer:{3}" -f $orphanDate, $orphanFac, $orphanSvc, $orphanPay)

Write-Host "`n=== GLOBAL KPI SUMMARY ==="
$globalKpi | Format-List

# By Facility
$facKpis = foreach ($f in $dimFacility) {
    $sub = @($facts | Where-Object { $_.facility_id -eq $f.facility_id })
    $k = Get-RcmKpis -Subset $sub -FixedOverhead ($f.monthly_fixed_overhead * 6.0)
    [pscustomobject]@{
        facility_id         = $f.facility_id
        facility_name       = $f.facility_name
        encounters          = $k.encounters
        net_expected        = $k.net_expected_revenue
        collected           = $k.collected_amount
        ncr_pct             = $k.net_collection_rate
        denial_rate_pct     = $k.denial_rate_pct
        fpy_pct             = $k.first_pass_yield_pct
        avg_ar_days         = $k.avg_days_in_ar
        denial_leakage_usd  = $k.denial_leakage_usd
        contrib_margin      = $k.contribution_margin
        operating_margin    = $k.operating_margin
    }
}
Write-Host "`n=== BY FACILITY (dim_facility) ==="
$facKpis | Format-Table -AutoSize
$facKpis | Export-Csv -Path (Join-Path $OutputDir "kpi_by_facility.csv") -NoTypeInformation -Encoding UTF8

# By Payer Class & Payer
$payerKpis = foreach ($p in $dimPayer) {
    $sub = @($facts | Where-Object { $_.payer_id -eq $p.payer_id })
    $k = Get-RcmKpis -Subset $sub
    [pscustomobject]@{
        payer_id           = $p.payer_id
        payer_name         = $p.payer_name
        payer_class        = $p.payer_class
        encounters         = $k.encounters
        gross_charges      = $k.gross_charges
        net_expected       = $k.net_expected_revenue
        collected          = $k.collected_amount
        ncr_pct            = $k.net_collection_rate
        denial_rate_pct    = $k.denial_rate_pct
        avg_ar_days        = $k.avg_days_in_ar
        denial_leakage_usd = $k.denial_leakage_usd
    }
}
Write-Host "`n=== BY PAYER (dim_payer) ==="
$payerKpis | Format-Table -AutoSize
$payerKpis | Export-Csv -Path (Join-Path $OutputDir "kpi_by_payer.csv") -NoTypeInformation -Encoding UTF8

# By Department (dim_service_line)
$depts = @("Cardiology", "Orthopedics", "Diagnostics_Imaging", "Primary_Care")
$deptKpis = foreach ($dept in $depts) {
    $svcIds = @($dimService | Where-Object { $_.department -eq $dept } | Select-Object -ExpandProperty service_id)
    $sub = @($facts | Where-Object { $svcIds -contains $_.service_id })
    $k = Get-RcmKpis -Subset $sub
    [pscustomobject]@{
        department         = $dept
        encounters         = $k.encounters
        net_expected       = $k.net_expected_revenue
        collected          = $k.collected_amount
        ncr_pct            = $k.net_collection_rate
        denial_rate_pct    = $k.denial_rate_pct
        avg_ar_days        = $k.avg_days_in_ar
        contrib_margin     = $k.contribution_margin
        contrib_pct        = $k.contribution_pct
        denial_leakage_usd = $k.denial_leakage_usd
    }
}
Write-Host "`n=== BY DEPARTMENT (dim_service_line) ==="
$deptKpis | Format-Table -AutoSize
$deptKpis | Export-Csv -Path (Join-Path $OutputDir "kpi_by_department.csv") -NoTypeInformation -Encoding UTF8

# By Prior Auth Required vs Not Required
foreach ($paFlag in @(1, 0)) {
    $svcIds = @($dimService | Where-Object { $_.requires_prior_auth -eq $paFlag } | Select-Object -ExpandProperty service_id)
    $sub = @($facts | Where-Object { $svcIds -contains $_.service_id })
    $k = Get-RcmKpis -Subset $sub
    Write-Host ("PriorAuth={0}: n={1}, netExp={2}, collected={3}, NCR={4}%, DenialRate={5}%, DenialLeakage={6}" -f $paFlag, $k.encounters, $k.net_expected_revenue, $k.collected_amount, $k.net_collection_rate, $k.denial_rate_pct, $k.denial_leakage_usd)
}

# By Denial Reason
$deniedAll = @($facts | Where-Object { $_.claim_status -eq "Denied" })
$reasons = @("Missing_Prior_Auth", "Coding_Mismatch", "Eligibility_Expired", "Timely_Filing")
$denReasonSummary = foreach ($r in $reasons) {
    $sub = @($deniedAll | Where-Object { $_.denial_reason -eq $r })
    $leak = 0.0
    if ($sub.Count -gt 0) {
        $leak = ($sub | ForEach-Object { $_.net_expected_revenue - $_.collected_amount } | Measure-Object -Sum).Sum
    }
    $shareCnt = if ($deniedAll.Count -gt 0) { [math]::Round(($sub.Count / $deniedAll.Count) * 100.0, 2) } else { 0.0 }
    [pscustomobject]@{
        denial_reason      = $r
        denied_claims      = $sub.Count
        share_of_denials   = $shareCnt
        denial_leakage_usd = [math]::Round($leak, 2)
    }
}
Write-Host "`n=== BY DENIAL REASON ==="
$denReasonSummary | Format-Table -AutoSize
$denReasonSummary | Export-Csv -Path (Join-Path $OutputDir "kpi_by_denial_reason.csv") -NoTypeInformation -Encoding UTF8

# Monthly Trend + MoM + Rolling 3M (Time Intelligence)
$monthsList = @("2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11")
$monthlyKpis = New-Object System.Collections.Generic.List[object]
$prevCol = $null
$colHistory = New-Object System.Collections.Generic.List[double]

foreach ($ym in $monthsList) {
    $ymKeys = @($dimDate | Where-Object { $_.year_month -eq $ym } | Select-Object -ExpandProperty date_key)
    $sub = @($facts | Where-Object { $ymKeys -contains $_.date_key })
    $k = Get-RcmKpis -Subset $sub
    $colHistory.Add($k.collected_amount)

    $momPct = if ($null -ne $prevCol -and $prevCol -gt 0) {
        [math]::Round((($k.collected_amount - $prevCol) / $prevCol) * 100.0, 2)
    } else { $null }

    $winCount = [math]::Min(3, $colHistory.Count)
    $roll3m = 0.0
    for ($idx = $colHistory.Count - $winCount; $idx -lt $colHistory.Count; $idx++) {
        $roll3m += $colHistory[$idx]
    }
    $roll3mAvg = [math]::Round($roll3m / $winCount, 2)

    $monthlyKpis.Add([pscustomobject]@{
        year_month          = $ym
        encounters          = $k.encounters
        net_expected        = $k.net_expected_revenue
        collected           = $k.collected_amount
        mom_collected_pct   = $momPct
        rolling_3m_avg_col  = $roll3mAvg
        ncr_pct             = $k.net_collection_rate
        denial_rate_pct     = $k.denial_rate_pct
        denial_leakage_usd  = $k.denial_leakage_usd
    })
    $prevCol = $k.collected_amount
}
Write-Host "`n=== MONTHLY TIME INTELLIGENCE (dim_date) ==="
$monthlyKpis | Format-Table -AutoSize
$monthlyKpis | Export-Csv -Path (Join-Path $OutputDir "kpi_monthly_trend.csv") -NoTypeInformation -Encoding UTF8

# Export global JSON
$globalKpi | ConvertTo-Json -Depth 4 | Set-Content -Path (Join-Path $OutputDir "global_kpi_summary.json") -Encoding UTF8

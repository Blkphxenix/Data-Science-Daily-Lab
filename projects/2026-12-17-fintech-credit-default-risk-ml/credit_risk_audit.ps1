<#
.SYNOPSIS
    Deterministic dataset generator and Logistic Scorecard ML audit for FinTech Credit Default Risk.
.DESCRIPTION
    Generates data/fintech_loan_applications_2026.csv (800 loan applications) using a fixed PRNG seed,
    computes exact portfolio & segment default statistics, trains an L2-regularized Logistic Regression
    classifier via Newton-Raphson (IRLS) on an 80/20 deterministic split, and reports ROC-AUC, PR-AUC,
    Brier Score, Confusion Matrix, and Expected Credit Loss impact across decision thresholds.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DataDir = Join-Path $ProjectDir "data"
$CsvPath = Join-Path $DataDir "fintech_loan_applications_2026.csv"

if (-not (Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir | Out-Null
}

function Get-Gaussian {
    param([System.Random]$Rng, [double]$Mean = 0.0, [double]$Std = 1.0)
    $u1 = 1.0 - $Rng.NextDouble()
    $u2 = 1.0 - $Rng.NextDouble()
    $z = [math]::Sqrt(-2.0 * [math]::Log($u1)) * [math]::Cos(2.0 * [math]::PI * $u2)
    return $Mean + $Std * $z
}

function Clamp {
    param([double]$Val, [double]$Min, [double]$Max)
    return [math]::Min($Max, [math]::Max($Min, $Val))
}

function Sigmoid {
    param([double]$z)
    if ($z -gt 35.0) { return 1.0 }
    if ($z -lt -35.0) { return 0.0 }
    return 1.0 / (1.0 + [math]::Exp(-$z))
}

$rng = [System.Random]::new(20261217)
$months = @("2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10")
$channels = @("Mobile_App", "Web_Direct", "Partner_POS")
$purposes = @("Working_Capital", "Debt_Consolidation", "Equipment_Lease", "Consumer_Personal")
$terms = @(12, 24, 36, 48)

$rows = New-Object System.Collections.Generic.List[object]

for ($i = 1; $i -le 800; $i++) {
    $appId = "LN-2026-{0:D4}" -f $i
    $month = $months[$rng.Next($months.Count)]

    $chRoll = $rng.NextDouble()
    if ($chRoll -lt 0.48) { $channel = "Mobile_App" }
    elseif ($chRoll -lt 0.80) { $channel = "Web_Direct" }
    else { $channel = "Partner_POS" }

    $pRoll = $rng.NextDouble()
    if ($pRoll -lt 0.30) { $purpose = "Working_Capital" }
    elseif ($pRoll -lt 0.62) { $purpose = "Debt_Consolidation" }
    elseif ($pRoll -lt 0.80) { $purpose = "Equipment_Lease" }
    else { $purpose = "Consumer_Personal" }

    # Credit score (520..830)
    $creditScore = [int][math]::Round((Clamp (Get-Gaussian $rng 675.0 62.0) 520.0 830.0))

    # Annual income correlated slightly with credit score
    $baseIncome = 38000.0 + ($creditScore - 520.0) * 185.0 + (Get-Gaussian $rng 0.0 18000.0)
    $annualIncome = [int][math]::Round((Clamp $baseIncome 24000.0 185000.0) / 100.0) * 100

    # Loan amount & term
    $loanAmtRaw = 4500.0 + ($annualIncome * (0.14 + 0.16 * $rng.NextDouble())) + (Get-Gaussian $rng 0.0 3500.0)
    $loanAmount = [int][math]::Round((Clamp $loanAmtRaw 2500.0 65000.0) / 100.0) * 100
    $termMonths = $terms[$rng.Next($terms.Count)]

    # DTI% inversely related to credit score + noise
    $dtiRaw = 36.0 - ($creditScore - 650.0) * 0.085 + (Get-Gaussian $rng 0.0 8.5)
    if ($purpose -eq "Debt_Consolidation") { $dtiRaw += 3.5 }
    $dtiPct = [math]::Round((Clamp $dtiRaw 8.0 58.0), 1)

    # Credit utilization%
    $utilRaw = 56.0 - ($creditScore - 650.0) * 0.18 + (Get-Gaussian $rng 0.0 16.0)
    $utilPct = [math]::Round((Clamp $utilRaw 5.0 96.0), 1)

    # Delinquencies in last 24m
    $delinqProb = Clamp (0.45 - ($creditScore - 580.0) * 0.0018) 0.04 0.58
    $delinq = 0
    if ($rng.NextDouble() -lt $delinqProb) {
        $dSub = $rng.NextDouble()
        if ($dSub -lt 0.58) { $delinq = 1 }
        elseif ($dSub -lt 0.85) { $delinq = 2 }
        elseif ($dSub -lt 0.96) { $delinq = 3 }
        else { $delinq = 4 }
    }

    # Employment years
    $empRaw = 2.5 + ($creditScore - 550.0) * 0.022 + (Get-Gaussian $rng 0.0 3.2)
    $empYears = [math]::Round((Clamp $empRaw 0.3 22.0), 1)

    # True log-odds data-generating process for default_flag
    $logit = -2.45
    $logit += ($dtiPct - 30.0) * 0.072
    $logit += ($utilPct - 50.0) * 0.034
    $logit += ($delinq * 0.78)
    $logit += ((660.0 - $creditScore) * 0.016)
    $logit += ([math]::Max(0.0, 2.5 - $empYears) * 0.34)
    $logit += (($loanAmount / [double]$annualIncome) - 0.25) * 1.50
    if ($channel -eq "Partner_POS") { $logit += 0.45 }
    elseif ($channel -eq "Web_Direct") { $logit -= 0.22 }
    if ($purpose -eq "Working_Capital") { $logit += 0.38 }
    elseif ($purpose -eq "Equipment_Lease") { $logit -= 0.30 }
    if ($termMonths -ge 36) { $logit += 0.20 }
    $logit += (Get-Gaussian $rng 0.0 0.36)

    $pdTrue = Sigmoid $logit
    $defaultFlag = if ($rng.NextDouble() -lt $pdTrue) { 1 } else { 0 }

    $rows.Add([PSCustomObject]@{
        application_id         = $appId
        application_month      = $month
        channel                = $channel
        loan_purpose           = $purpose
        credit_score           = $creditScore
        annual_income_usd      = $annualIncome
        loan_amount_usd        = $loanAmount
        term_months            = $termMonths
        dti_pct                = $dtiPct
        credit_utilization_pct = $utilPct
        delinquencies_24m      = $delinq
        employment_years       = $empYears
        default_flag           = $defaultFlag
    })
}

$rows | Export-Csv -Path $CsvPath -NoTypeInformation -Encoding UTF8
Write-Output "DATASET_WRITTEN: $CsvPath ($($rows.Count) rows)"

# --- Exact Portfolio & Segment Analytics ---
$nTotal = $rows.Count
$nDefaults = ($rows | Where-Object { $_.default_flag -eq 1 }).Count
$defaultRate = 100.0 * $nDefaults / $nTotal
$totalExposure = ($rows | Measure-Object -Property loan_amount_usd -Sum).Sum
$defaultExposure = ($rows | Where-Object { $_.default_flag -eq 1 } | Measure-Object -Property loan_amount_usd -Sum).Sum
$lgdRate = 0.65
$grossExpectedLoss = $defaultExposure * $lgdRate

Write-Output ('PORTFOLIO: n={0}, defaults={1}, default_rate={2:N2}%, total_principal=${3:N2}, defaulted_principal=${4:N2}, realized_loss_65pct_lgd=${5:N2}' -f `
    $nTotal, $nDefaults, $defaultRate, $totalExposure, $defaultExposure, $grossExpectedLoss)

# Segment breakdowns
Write-Output "`n--- SEGMENT: CREDIT SCORE BAND ---"
$bands = @(
    @{ Name = "Subprime (<620)"; Cond = { param($r) $r.credit_score -lt 620 } },
    @{ Name = "Near-Prime (620-679)"; Cond = { param($r) $r.credit_score -ge 620 -and $r.credit_score -lt 680 } },
    @{ Name = "Prime (680-739)"; Cond = { param($r) $r.credit_score -ge 680 -and $r.credit_score -lt 740 } },
    @{ Name = "Super-Prime (740+)"; Cond = { param($r) $r.credit_score -ge 740 } }
)
foreach ($b in $bands) {
    $sub = @($rows | Where-Object { & $b.Cond $_ })
    $cnt = $sub.Count
    $def = @($sub | Where-Object { $_.default_flag -eq 1 }).Count
    $rate = if ($cnt -gt 0) { 100.0 * $def / $cnt } else { 0.0 }
    $exp = ($sub | Where-Object { $_.default_flag -eq 1 } | Measure-Object -Property loan_amount_usd -Sum).Sum
    if ($null -eq $exp) { $exp = 0.0 }
    Write-Output ('{0}: n={1}, defaults={2}, rate={3:N2}%, defaulted_principal=${4:N2}' -f $b.Name, $cnt, $def, $rate, $exp)
}

Write-Output "`n--- SEGMENT: DTI BAND (<35% vs >=35%) ---"
$dtiLow = @($rows | Where-Object { $_.dti_pct -lt 35.0 })
$dtiHigh = @($rows | Where-Object { $_.dti_pct -ge 35.0 })
$dtiLowDef = @($dtiLow | Where-Object { $_.default_flag -eq 1 }).Count
$dtiHighDef = @($dtiHigh | Where-Object { $_.default_flag -eq 1 }).Count
Write-Output ("DTI <35%: n={0}, defaults={1}, rate={2:N2}%" -f $dtiLow.Count, $dtiLowDef, (100.0 * $dtiLowDef / $dtiLow.Count))
Write-Output ("DTI >=35%: n={0}, defaults={1}, rate={2:N2}%" -f $dtiHigh.Count, $dtiHighDef, (100.0 * $dtiHighDef / $dtiHigh.Count))

Write-Output "`n--- SEGMENT: DELINQUENCIES 24M (0 vs 1 vs 2+) ---"
foreach ($grp in @(
    @{ Name = "0 delinquencies"; Cond = { param($r) $r.delinquencies_24m -eq 0 } },
    @{ Name = "1 delinquency"; Cond = { param($r) $r.delinquencies_24m -eq 1 } },
    @{ Name = "2+ delinquencies"; Cond = { param($r) $r.delinquencies_24m -ge 2 } }
)) {
    $sub = @($rows | Where-Object { & $grp.Cond $_ })
    $def = @($sub | Where-Object { $_.default_flag -eq 1 }).Count
    Write-Output ("{0}: n={1}, defaults={2}, rate={3:N2}%" -f $grp.Name, $sub.Count, $def, (100.0 * $def / $sub.Count))
}

Write-Output "`n--- SEGMENT: CHANNEL ---"
foreach ($ch in $channels) {
    $sub = @($rows | Where-Object { $_.channel -eq $ch })
    $def = @($sub | Where-Object { $_.default_flag -eq 1 }).Count
    Write-Output ("{0}: n={1}, defaults={2}, rate={3:N2}%" -f $ch, $sub.Count, $def, (100.0 * $def / $sub.Count))
}

Write-Output "`n--- SEGMENT: LOAN PURPOSE ---"
foreach ($p in $purposes) {
    $sub = @($rows | Where-Object { $_.loan_purpose -eq $p })
    $def = @($sub | Where-Object { $_.default_flag -eq 1 }).Count
    Write-Output ("{0}: n={1}, defaults={2}, rate={3:N2}%" -f $p, $sub.Count, $def, (100.0 * $def / $sub.Count))
}

# --- Deterministic 80/20 Stratified-like Split & L2 Logistic Regression Training ---
# Sort by application_id; every 5th row (index % 5 == 4) goes to test (160 rows), rest to train (640 rows)
$trainRows = New-Object System.Collections.Generic.List[object]
$testRows = New-Object System.Collections.Generic.List[object]
for ($idx = 0; $idx -lt $rows.Count; $idx++) {
    if (($idx % 5) -eq 4) { $testRows.Add($rows[$idx]) }
    else { $trainRows.Add($rows[$idx]) }
}

function Extract-Features {
    param($row)
    $lti = $row.loan_amount_usd / [double]$row.annual_income_usd
    return @(
        [double]$row.credit_score,
        [double]$row.dti_pct,
        [double]$row.credit_utilization_pct,
        [double]$row.delinquencies_24m,
        [double]$row.employment_years,
        [double]$lti,
        [double]$row.term_months,
        $(if ($row.channel -eq "Partner_POS") { 1.0 } else { 0.0 }),
        $(if ($row.channel -eq "Web_Direct") { 1.0 } else { 0.0 }),
        $(if ($row.loan_purpose -eq "Working_Capital") { 1.0 } else { 0.0 }),
        $(if ($row.loan_purpose -eq "Equipment_Lease") { 1.0 } else { 0.0 })
    )
}

$featureNames = @(
    "credit_score", "dti_pct", "credit_utilization_pct", "delinquencies_24m",
    "employment_years", "loan_to_income_ratio", "term_months",
    "channel_Partner_POS", "channel_Web_Direct",
    "purpose_Working_Capital", "purpose_Equipment_Lease"
)
$p = $featureNames.Count

# Compute standardization params on trainRows (for first 7 continuous features; binary indicators left unscaled or standardized - standardize all for uniform gradient descent & comparable beta magnitude)
$means = New-Object double[] $p
$stds = New-Object double[] $p

$xTrainRaw = @()
$yTrain = New-Object double[] $trainRows.Count
for ($i = 0; $i -lt $trainRows.Count; $i++) {
    $vec = Extract-Features $trainRows[$i]
    $xTrainRaw += ,$vec
    $yTrain[$i] = [double]$trainRows[$i].default_flag
    for ($j = 0; $j -lt $p; $j++) { $means[$j] += $vec[$j] }
}
for ($j = 0; $j -lt $p; $j++) { $means[$j] /= $trainRows.Count }

for ($i = 0; $i -lt $trainRows.Count; $i++) {
    for ($j = 0; $j -lt $p; $j++) {
        $d = $xTrainRaw[$i][$j] - $means[$j]
        $stds[$j] += ($d * $d)
    }
}
for ($j = 0; $j -lt $p; $j++) {
    $stds[$j] = [math]::Sqrt($stds[$j] / $trainRows.Count)
    if ($stds[$j] -lt 1e-9) { $stds[$j] = 1.0 }
}

function Transform-Matrix {
    param($rowList, $means, $stds, $p)
    $mat = @()
    foreach ($r in $rowList) {
        $raw = Extract-Features $r
        $scaled = New-Object double[] ($p + 1)
        $scaled[0] = 1.0 # intercept
        for ($j = 0; $j -lt $p; $j++) {
            $scaled[$j + 1] = ($raw[$j] - $means[$j]) / $stds[$j]
        }
        $mat += ,$scaled
    }
    return $mat
}

$XTrain = Transform-Matrix $trainRows $means $stds $p
$XTest = Transform-Matrix $testRows $means $stds $p
$yTest = New-Object double[] $testRows.Count
for ($i = 0; $i -lt $testRows.Count; $i++) { $yTest[$i] = [double]$testRows[$i].default_flag }

# Train L2-regularized Logistic Regression via Gradient Descent (C=1.0 -> lambda = 1/N)
$w = New-Object double[] ($p + 1)
$lr = 0.50
$reg = 1.0 / $trainRows.Count
$epochs = 250

for ($ep = 0; $ep -lt $epochs; $ep++) {
    $grad = New-Object double[] ($p + 1)
    for ($i = 0; $i -lt $trainRows.Count; $i++) {
        $z = 0.0
        for ($j = 0; $j -le $p; $j++) { $z += $w[$j] * $XTrain[$i][$j] }
        $pred = Sigmoid $z
        $err = $pred - $yTrain[$i]
        for ($j = 0; $j -le $p; $j++) { $grad[$j] += $err * $XTrain[$i][$j] }
    }
    $w[0] -= $lr * ($grad[0] / $trainRows.Count)
    for ($j = 1; $j -le $p; $j++) {
        $w[$j] -= $lr * (($grad[$j] / $trainRows.Count) + $reg * $w[$j])
    }
}

# Predict probabilities on Test set
$testProbs = New-Object double[] $testRows.Count
$brierSum = 0.0
for ($i = 0; $i -lt $testRows.Count; $i++) {
    $z = 0.0
    for ($j = 0; $j -le $p; $j++) { $z += $w[$j] * $XTest[$i][$j] }
    $prob = Sigmoid $z
    $testProbs[$i] = $prob
    $diff = $prob - $yTest[$i]
    $brierSum += ($diff * $diff)
}
$brier = $brierSum / $testRows.Count

# Compute ROC-AUC (exact pairwise Mann-Whitney U statistic)
$posIdx = New-Object System.Collections.Generic.List[int]
$negIdx = New-Object System.Collections.Generic.List[int]
for ($i = 0; $i -lt $testRows.Count; $i++) {
    if ($yTest[$i] -eq 1.0) { $posIdx.Add($i) } else { $negIdx.Add($i) }
}
$aucWins = 0.0
foreach ($pi in $posIdx) {
    foreach ($ni in $negIdx) {
        if ($testProbs[$pi] -gt $testProbs[$ni]) { $aucWins += 1.0 }
        elseif ($testProbs[$pi] -eq $testProbs[$ni]) { $aucWins += 0.5 }
    }
}
$rocAuc = $aucWins / ($posIdx.Count * $negIdx.Count)

# Compute PR-AUC (Average Precision)
$sortedIdx = 0..($testRows.Count - 1) | Sort-Object { -$testProbs[$_] }
$tpCum = 0.0
$fpCum = 0.0
$prAuc = 0.0
$prevRecall = 0.0
foreach ($idx in $sortedIdx) {
    if ($yTest[$idx] -eq 1.0) { $tpCum += 1.0 } else { $fpCum += 1.0 }
    $prec = $tpCum / ($tpCum + $fpCum)
    $rec = $tpCum / $posIdx.Count
    if ($yTest[$idx] -eq 1.0) {
        $prAuc += $prec * ($rec - $prevRecall)
        $prevRecall = $rec
    }
}

# Rule-based legacy baseline (reject if credit_score < 620 or delinquencies >= 2)
$ruleTP = 0; $ruleFP = 0; $ruleTN = 0; $ruleFN = 0
for ($i = 0; $i -lt $testRows.Count; $i++) {
    $r = $testRows[$i]
    $predRule = if ($r.credit_score -lt 620 -or $r.delinquencies_24m -ge 2) { 1 } else { 0 }
    $actual = [int]$yTest[$i]
    if ($predRule -eq 1 -and $actual -eq 1) { $ruleTP++ }
    elseif ($predRule -eq 1 -and $actual -eq 0) { $ruleFP++ }
    elseif ($predRule -eq 0 -and $actual -eq 0) { $ruleTN++ }
    else { $ruleFN++ }
}
$rulePrec = $ruleTP / [double]($ruleTP + $ruleFP)
$ruleRec = $ruleTP / [double]($ruleTP + $ruleFN)
$ruleF1 = 2.0 * $rulePrec * $ruleRec / ($rulePrec + $ruleRec)

function Eval-Threshold {
    param($thresh, $testProbs, $yTest, $testRows)
    $tp = 0; $fp = 0; $tn = 0; $fn = 0
    $fnPrincipal = 0.0
    $tnPrincipal = 0.0
    $fpPrincipal = 0.0
    for ($i = 0; $i -lt $testRows.Count; $i++) {
        $pred = if ($testProbs[$i] -ge $thresh) { 1 } else { 0 }
        $act = [int]$yTest[$i]
        $amt = [double]$testRows[$i].loan_amount_usd
        if ($pred -eq 1 -and $act -eq 1) { $tp++ }
        elseif ($pred -eq 1 -and $act -eq 0) { $fp++; $fpPrincipal += $amt }
        elseif ($pred -eq 0 -and $act -eq 0) { $tn++; $tnPrincipal += $amt }
        else { $fn++; $fnPrincipal += $amt }
    }
    $prec = if (($tp + $fp) -gt 0) { $tp / [double]($tp + $fp) } else { 0.0 }
    $rec = if (($tp + $fn) -gt 0) { $tp / [double]($tp + $fn) } else { 0.0 }
    $f1 = if (($prec + $rec) -gt 0) { 2.0 * $prec * $rec / ($prec + $rec) } else { 0.0 }
    $acc = ($tp + $tn) / [double]$testRows.Count
    # Business economics: Net Interest Margin ~14% on approved good loans (TN), LGD 65% on missed defaults (FN)
    $nimEarned = $tnPrincipal * 0.14
    $creditLoss = $fnPrincipal * 0.65
    $netPortfolioProfit = $nimEarned - $creditLoss
    return [PSCustomObject]@{
        Threshold = $thresh; TP = $tp; FP = $fp; TN = $tn; FN = $fn;
        Accuracy = $acc; Precision = $prec; Recall = $rec; F1 = $f1;
        CreditLoss = $creditLoss; NetProfit = $netPortfolioProfit
    }
}

Write-Output "`n--- TEST SPLIT SUMMARY ---"
Write-Output ("Train n={0} (defaults={1}, {2:N2}%), Test n={3} (defaults={4}, {5:N2}%)" -f `
    $trainRows.Count, ($yTrain | Where-Object { $_ -eq 1 }).Count, (100.0 * ($yTrain | Where-Object { $_ -eq 1 }).Count / $trainRows.Count), `
    $testRows.Count, $posIdx.Count, (100.0 * $posIdx.Count / $testRows.Count))
Write-Output ("Logistic Regression Test Metrics: ROC-AUC={0:N4}, PR-AUC={1:N4}, Brier={2:N4}" -f $rocAuc, $prAuc, $brier)
Write-Output ("Legacy Rule Baseline (score<620 OR delinq>=2): TP={0}, FP={1}, TN={2}, FN={3}, Precision={4:N4}, Recall={5:N4}, F1={6:N4}" -f `
    $ruleTP, $ruleFP, $ruleTN, $ruleFN, $rulePrec, $ruleRec, $ruleF1)

# No-model approval-all baseline profit
$allTestDefaultPrincipal = ($testRows | Where-Object { $_.default_flag -eq 1 } | Measure-Object -Property loan_amount_usd -Sum).Sum
$allTestGoodPrincipal = ($testRows | Where-Object { $_.default_flag -eq 0 } | Measure-Object -Property loan_amount_usd -Sum).Sum
Write-Output ('Approve-All Baseline: GoodPrincipal=${0:N2}, DefaultPrincipal=${1:N2}, CreditLoss65=${2:N2}, NetProfit=${3:N2}' -f `
    $allTestGoodPrincipal, $allTestDefaultPrincipal, ($allTestDefaultPrincipal * 0.65), ($allTestGoodPrincipal * 0.14 - $allTestDefaultPrincipal * 0.65))

Write-Output "`n--- THRESHOLD OPTIMIZATION ---"
foreach ($t in @(0.50, 0.35, 0.30, 0.25, 0.20)) {
    $res = Eval-Threshold $t $testProbs $yTest $testRows
    Write-Output ('t={0:N2} | TP={1} FP={2} TN={3} FN={4} | Acc={5:N4} Prec={6:N4} Rec={7:N4} F1={8:N4} | CreditLoss=${9:N2} NetProfit=${10:N2}' -f `
        $res.Threshold, $res.TP, $res.FP, $res.TN, $res.FN, $res.Accuracy, $res.Precision, $res.Recall, $res.F1, $res.CreditLoss, $res.NetProfit)
}

Write-Output "`n--- STANDARDIZED FEATURE COEFFICIENTS (LOG-ODDS BETA & ODDS RATIO) ---"
$coefList = for ($j = 0; $j -lt $p; $j++) {
    [PSCustomObject]@{
        Feature = $featureNames[$j]
        Beta = $w[$j + 1]
        AbsBeta = [math]::Abs($w[$j + 1])
        OddsRatio = [math]::Exp($w[$j + 1])
    }
}
$coefList | Sort-Object -Property AbsBeta -Descending | ForEach-Object {
    Write-Output ("{0,-25} | beta={1,7:N4} | odds_ratio={2,6:N3}x" -f $_.Feature, $_.Beta, $_.OddsRatio)
}

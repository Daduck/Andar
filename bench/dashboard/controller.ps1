# Run from a private installation with a pinned copy of lab/. No cloud credentials in source.
param([switch]$Once, [switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
# Resolve DPAPI cmdlets from this host even when launched by PowerShell 7.
Import-Module "$PSHOME/Modules/Microsoft.PowerShell.Security/Microsoft.PowerShell.Security.psd1" -ErrorAction Stop
Set-Location -LiteralPath $PSScriptRoot
$settings = Get-Content -LiteralPath controller.json -Raw | ConvertFrom-Json
$python = $settings.python
$wrangler = $settings.wrangler
$status = $settings.status
$probes = $settings.probes

function Write-ControllerState($state, $sample) {
    $record = @{at=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds();state=$state;sample=$sample}
    $record | ConvertTo-Json -Compress | Set-Content -LiteralPath controller-state.json -Encoding Ascii
}

function Start-CollectorIfMissing {
    $processes = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'"
    foreach ($process in $processes) {
        if ($process.CommandLine -match '\blab\.telemetry\b' -and
            $process.CommandLine.Replace('/','\').Contains($status.Replace('/','\'))) {
            return
        }
    }
    $arguments = @('-B','-m','lab.telemetry',('"'+$probes+'"'),('"'+$status+'"'))
    Start-Process -FilePath $python -ArgumentList $arguments -WindowStyle Hidden -WorkingDirectory $PSScriptRoot
}

function Send-StatusSample {
    # Pin the input while the collector continues replacing the live file.
    $pending = Join-Path $PSScriptRoot 'pending.json'
    $latest = Join-Path $PSScriptRoot 'published.json'
    $previous = Join-Path $PSScriptRoot 'previous.json'
    [IO.File]::Copy($status, $pending, $true)
    $stamp = [long](Get-Content -LiteralPath $pending -Raw | ConvertFrom-Json).checked
    $values = Get-Content -LiteralPath writer.dpapi
    if ($values.Count -ne 2) { throw 'Expected two encrypted fields' }
    try {
        $key = ConvertTo-SecureString $values[0]
        $secret = ConvertTo-SecureString $values[1]
        $env:ANDAR_R2_KEY_ID = [Net.NetworkCredential]::new('', $key).Password
        $env:ANDAR_R2_SECRET = [Net.NetworkCredential]::new('', $secret).Password
        $result = & $python -B -m lab.relay $pending --live-review current.json --once 2>$null
        if ($LASTEXITCODE -ne 0 -or $result -isnot [string] -or $result -cne "Published sample $stamp") {
            throw 'Publish failed'
        }
    } finally {
        $env:ANDAR_R2_KEY_ID = $null
        $env:ANDAR_R2_SECRET = $null
        if ($key) { $key.Dispose() }
        if ($secret) { $secret.Dispose() }
    }
    if ([IO.File]::Exists($latest)) {
        [IO.File]::Replace($pending, $latest, $previous)
    } else {
        [IO.File]::Move($pending, $latest)
    }
    return $stamp
}

$lock = [IO.File]::Open((Join-Path $PSScriptRoot 'controller.lock'),'OpenOrCreate','ReadWrite','None')
try {
    $nextReview = 0
    $approved = $false
    $last = 0
    $failures = 0
    while (!(Test-Path -LiteralPath stop)) {
        $clock = [Diagnostics.Stopwatch]::StartNew()
        $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        $stage = 'collector'
        try {
            if (!$CheckOnly) { Start-CollectorIfMissing }
            if ($now -ge $nextReview) {
                $stage = 'review'
                $approved = $false
                $nextReview = $now + 900
                & $python -B -m lab.usage review.json current.json --wrangler $wrangler 2>$null | Out-Null
                if ($LASTEXITCODE -ne 0) { throw 'Forecast unavailable' }
                $approved = $true
                $nextReview = $now + 21600
            }
            if ($CheckOnly) { Write-Output 'Cloud checks passed'; break }
            $stage = 'sample'
            $checked = [long](Get-Content -LiteralPath $status -Raw | ConvertFrom-Json).checked
            if (!$approved) { Write-ControllerState 'review-required' $last }
            elseif (!(Test-Path -LiteralPath writer.dpapi)) { Write-ControllerState 'awaiting-key' $last }
            elseif (Test-Path -LiteralPath hold) { Write-ControllerState 'held' $last }
            elseif ($now -lt $checked -or ($now-$checked) -ge 120) { Write-ControllerState 'stale' $last }
            elseif ($checked -gt $last) {
                $stage = 'publish'
                $last = Send-StatusSample
                Write-ControllerState 'published' $last
                # Retire the one-time pilot only after the replacement has a receipt.
                if ($settings.pilot -and !(Test-Path -LiteralPath 'migrated')) {
                    $pilotStop = Join-Path $settings.pilot 'stop'
                    if (!(Test-Path -LiteralPath $pilotStop)) {
                        [IO.File]::Open($pilotStop,'CreateNew','Write','None').Dispose()
                    }
                    Set-Content -LiteralPath migrated -Value $last -Encoding Ascii
                }
            }
            $failures = 0
        } catch {
            Write-ControllerState ($stage+'-failed') $last
            if ($Once -or $CheckOnly) { throw "Controller failed at $stage" }
            $failures = [Math]::Min(4, [int]($failures+1))
        }
        if ($Once) { break }
        $delay = 60 * [Math]::Pow(2, $failures) - $clock.Elapsed.TotalSeconds
        Start-Sleep -Seconds ([Math]::Max(1, [int]$delay))
    }
} finally {
    $lock.Dispose()
}

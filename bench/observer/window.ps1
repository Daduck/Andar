# Run from a fresh job directory inside the household idle supervisor.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$ActivityScript,
    [Parameter(Mandatory)][ValidateRange(1,1440)][int]$IdleMinutes,
    [Parameter(Mandatory)][string]$Journal,
    [switch]$Probe
)
$ErrorActionPreference = 'Stop'
. $ActivityScript
Add-Type -Path "$PSScriptRoot/HostLoad.cs"
$duration = if ($Probe) { 6000 } else { 600000 }
$log = [IO.StreamWriter]::new([IO.File]::Open($Journal,'CreateNew','Write','Read'),[Text.Encoding]::ASCII)
$log.AutoFlush = $true
try {
    $log.WriteLine("window-v1 $duration $IdleMinutes")
    # Compile the desktop helper before starting the timed window.
    $null = Get-DesktopActivity
    $meter = [HostLoad]::new()
    $previous = $null
    while ($true) {
        $idle = Get-DesktopActivity
        if ($null -eq $idle -or $idle -lt 0 -or $idle -gt 2147483) { throw 'Unknown desktop activity' }
        $point = $meter.Read(0,0)
        $log.WriteLine("$idle $point")
        if ($log.BaseStream.Position -gt 4MB) { throw 'Journal limit' }
        if ($idle -lt 60*$IdleMinutes -or $point.Categories -ne '-' -or $point.MiB -lt 11776) { exit 2 }
        if (!$previous) {
            $first = $block = $point
        } elseif ($point.Ms-$previous.Ms -gt 500) { exit 2 }
        $elapsed = $point.Ms-$first.Ms
        if ($elapsed -ge $duration -or
            ($point.Ms-$block.Ms -ge 5000 -and $duration-$elapsed -ge 5000)) {
            $total = $point.Total-$block.Total
            $busy = $total-($point.Idle-$block.Idle)
            if ($total -le 0 -or $busy -lt 0 -or 4*$busy -ge $total) { exit 2 }
            $block = $point
        }
        if ($elapsed -ge $duration) {
            if ($point.CpuUs -gt 250*$elapsed) { exit 2 }
            break
        }
        $previous = $point
        [Threading.Thread]::Sleep(150)
    }
} finally { $log.Dispose() }

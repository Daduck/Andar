# Windows host end of guarded-stock. Run inside the existing idle supervisor.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$ActivityScript,
    [Parameter(Mandatory)][ValidateRange(1,1440)][int]$IdleMinutes,
    [Parameter(Mandatory)][string]$Journal,
    [Parameter(Mandatory)][string]$FilePath,
    [Parameter(Mandatory)][string]$ArgumentLine,
    [switch]$Probe
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
. $ActivityScript
Add-Type -TypeDefinition @"
using System.Runtime.InteropServices;
public static class HostClock {
    [DllImport("kernel32.dll")]
    public static extern bool GetSystemTimes(out long idle, out long kernel, out long user);
}
"@
$competing = @('Runner.Worker','cargo','rustc','andar-bench','cl','link','ninja',
               'cmake','msiexec','obs64','vlc','ffmpeg','UnrealEditor','python','python3')

function Read-HostSample {
    param([int]$ChildId)
    [long]$idle = [long]$kernel = [long]$user = 0
    try {
        $seconds = Get-DesktopActivity
        $other = @(Get-Process | Where-Object {
            $_.Id -ne $ChildId -and $_.ProcessName -in $competing
        })
        if ($null -eq $seconds -or $seconds -lt 0 -or
            ![HostClock]::GetSystemTimes([ref]$idle,[ref]$kernel,[ref]$user)) { throw 'unavailable' }
        $state = if ($seconds -lt 60*$IdleMinutes) {'active'} elseif ($other.Count) {'busy'} else {'clear'}
        return @{state=$state;idle=$idle;total=($kernel+$user)}
    } catch { return @{state='unknown';idle=0;total=0} }
}

$initial = Read-HostSample 0
if ($initial.state -ne 'clear') { throw "Host unavailable ($($initial.state))" }
$info = [Diagnostics.ProcessStartInfo]::new()
$info.FileName = $FilePath
$info.Arguments = $ArgumentLine
$info.UseShellExecute = $false
$info.RedirectStandardInput = $true
$info.RedirectStandardOutput = $true
$stream = [IO.File]::Open($Journal,'CreateNew','Write','Read')
$log = [IO.StreamWriter]::new($stream,[Text.Encoding]::ASCII)
$log.AutoFlush = $true
$clock = [Diagnostics.Stopwatch]::StartNew()
$child = $null
try {
    $child = [Diagnostics.Process]::Start($info)
    $child.StandardInput.NewLine = "`n"
    $state = 'clear'
    $inside = $false
    $seen = 0
    while ($true) {
        $next = $child.StandardOutput.ReadLineAsync()
        # A transport with buffered stdin can hang even after its peer exits.
        # The probe never runs a database. Real jobs also have a bounded
        # wait for width verification and for the next disposable cluster.
        $limit = if ($Probe) { 15000 } elseif (!$seen) { 4500000 } else { 930000 }
        if (!$inside -and !$next.Wait($limit)) { throw 'No activity request' }
        $start = if ($inside) { $now } else { $clock.ElapsedMilliseconds }
        $last = $start
        $gap = $count = 0
        if (!$inside) { $initial = Read-HostSample $child.Id }
        do {
            $ready = $next.Wait(150)
            $sample = Read-HostSample $child.Id
            $now = $clock.ElapsedMilliseconds
            if ($now-$start -gt $limit) { throw 'Host channel stalled' }
            $gap = [Math]::Max([long]$gap, [long]($now-$last))
            $last = $now
            $count++
            if ($initial.state -ne 'clear') { $state = $initial.state }
            if ($sample.state -ne 'clear') { $state = $sample.state }
            if ($gap -gt 500) { $state = 'gap' }
        } until ($ready)
        $key = $next.Result
        if ($null -eq $key) { break }
        if ($key -cnotmatch '^[a-f0-9]{32}:(sync|worker)-(8|16|24|128)-(stream|cold)-[0-2]-[01]:(open|begin|end)$') {
            throw 'Unexpected activity request'
        }
        if ([bool]$Probe -ne $key.StartsWith(('0'*32)+':')) { throw 'Wrong activity mode' }
        $total = $sample.total-$initial.total
        $cpu = if ($total -gt 0) {
            [int][Math]::Round(100*(1-($sample.idle-$initial.idle)/$total))
        } else { 0 }
        $line = "$key $state $count $gap $($now-$start) $cpu"
        $log.WriteLine($line)
        $child.StandardInput.WriteLine($line)
        $seen++
        $inside = !$key.EndsWith(':end')
        $initial = $sample
    }
    if (!$child.WaitForExit(5000)) { throw 'Child did not exit after closing its output' }
    if ($child.ExitCode -ne 0) { exit $child.ExitCode }
    if ($seen -ne 144 -or $state -ne 'clear') { throw 'Incomplete or rejected host evidence' }
} finally {
    $log.Dispose()
    if ($child) {
        $child.StandardInput.Close()
        if (!$child.HasExited -and !$child.WaitForExit(5000)) { $child.Kill() }
        $child.Dispose()
    }
}

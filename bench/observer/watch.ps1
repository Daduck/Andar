# Windows host end of guarded-stock. Run inside the existing idle supervisor.
[CmdletBinding()]
param(
    [Parameter(Mandatory,ParameterSetName='Remote')][string]$ActivityScript,
    [Parameter(Mandatory,ParameterSetName='Controller')][string]$ControllerLog,
    [Parameter(Mandatory)][ValidateRange(1,1440)][int]$IdleMinutes,
    [Parameter(Mandatory)][string]$Journal,
    [Parameter(Mandatory)][string]$FilePath,
    [Parameter(Mandatory)][string]$ArgumentLine,
    [switch]$Cost,
    [switch]$Frequency,
    [ValidateRange(1,2147483647)][int]$ObservedVm,
    [ValidateSet('sync-8','sync-128','worker-8','worker-128')][string]$Unit,
    [switch]$Probe
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if ($Unit -and !$Cost) { throw 'Unit requires Cost' }
if ($ControllerLog) {
    . "$PSScriptRoot/controller.ps1"
    Initialize-ControllerLoad $ControllerLog
} else {
    . $ActivityScript
}
Add-Type -TypeDefinition @"
using System.Runtime.InteropServices;
public static class HostClock {
    [DllImport("powrprof.dll")]
    private static extern uint CallNtPowerInformation(int level, System.IntPtr input,
        int length, [Out] uint[] output, int size);

    public static string Frequencies() {
        int n = System.Environment.ProcessorCount;
        uint[] values = new uint[6*n];
        if (CallNtPowerInformation(11, System.IntPtr.Zero, 0, values, values.Length*4) != 0)
            return "unknown";
        uint[] mhz = new uint[n];
        for (int i=0; i<n; i++) mhz[i] = values[6*i+2];
        return string.Join(",", mhz);
    }

    [DllImport("kernel32.dll")]
    public static extern bool GetSystemTimes(out long idle, out long kernel, out long user);
}
"@
$competing = @('Runner.Worker','cargo','rustc','andar-bench','cl','link','ninja',
               'cmake','msiexec','obs64','vlc','ffmpeg','UnrealEditor','python','python3')

if ($ObservedVm) {
    if ($ControllerLog -or !$Unit -or !$Frequency) { throw 'Observed VM needs a remote unit and frequencies' }
    Add-Type -Path "$PSScriptRoot/HostLoad.cs"
    $meter = [HostLoad]::new()
}

function Read-HostSample {
    param([int]$ChildId)
    [long]$idle = [long]$kernel = [long]$user = 0
    try {
        $seconds = Get-DesktopActivity
        if ($ObservedVm) {
            if ($null -eq $seconds -or $seconds -lt 0 -or $seconds -gt 2147483) { throw 'Unknown activity' }
            $point = $meter.Read($ChildId,$ObservedVm)
            $state = if ($seconds -lt 60*$IdleMinutes) {'active'}
                     elseif ($point.Categories -ne '-' -or $point.MiB -lt 3072) {'busy'}
                     else {'clear'}
            return @{state=$state;idle=$point.Idle;total=$point.Total;row="$seconds $point $($point.VmRead) $($point.VmWritten)"}
        }
        $other = @(Get-Process | Where-Object {
            $_.Id -ne $ChildId -and $_.ProcessName -in $competing
        })
        if ($ControllerLog) {
            $other = @($other | Where-Object { !(Test-ControllerHelper $_ $ChildId) })
        }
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
if ($Frequency) {
    $speeds = [IO.StreamWriter]::new([IO.File]::Open("$Journal.mhz",'CreateNew','Write','Read'),[Text.Encoding]::ASCII)
    $speeds.AutoFlush = $true
}
if ($ObservedVm) {
    $observations = [IO.StreamWriter]::new([IO.File]::Open("$Journal.load",'CreateNew','Write','Read'),[Text.Encoding]::ASCII)
    $observations.AutoFlush = $true
}
$clock = [Diagnostics.Stopwatch]::StartNew()
$child = $null
try {
    $child = [Diagnostics.Process]::Start($info)
    $child.StandardInput.NewLine = "`n"
    $state = 'clear'
    $inside = $false
    $seen = 0
    $expected = if ($Unit) { 72 } elseif ($Cost) { 288 } else { 144 }
    $ordinal = if ($Cost) { '[0-5]' } else { '[0-2]' }
    $pattern = '^[a-f0-9]{32}:(sync|worker)-(8|16|24|128)-(stream|cold)-'+$ordinal+'-[01]:(open|begin|end)$'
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
        if ($ObservedVm) {
            $batch = [Collections.Generic.List[string]]::new()
            $batch.Add($initial.row)
        }
        do {
            $ready = $next.Wait(150)
            $sample = Read-HostSample $child.Id
            if ($ObservedVm) { $batch.Add($sample.row) }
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
        if ($key -cnotmatch $pattern) {
            throw 'Unexpected activity request'
        }
        if ($Unit) {
            $parts = $key.Split(':')
            if (!$seen) { $nonce = $parts[0] }
            $scanProfile = if ($seen -lt 36) { 'stream' } else { 'cold' }
            $pair = [Math]::Floor(($seen%36)/6)
            $side = [Math]::Floor(($seen%6)/3)
            $edge = @('open','begin','end')[$seen%3]
            if ($seen -ge 72 -or $key -cne "${nonce}:$Unit-$scanProfile-$pair-${side}:$edge") {
                throw 'Unexpected unit sequence'
            }
        }
        if ([bool]$Probe -ne $key.StartsWith(('0'*32)+':')) { throw 'Wrong activity mode' }
        $total = $sample.total-$initial.total
        $cpu = if ($total -gt 0) {
            [int][Math]::Round(100*(1-($sample.idle-$initial.idle)/$total))
        } else { 0 }
        if ($ObservedVm -and $total -gt 0) {
            $cpu = [int][Math]::Round([decimal]100*($total-$sample.idle+$initial.idle)/$total)
        }
        # A pipe-only probe can finish within one Windows accounting tick.
        if (($ControllerLog -or $ObservedVm) -and !$Probe -and $key.EndsWith(':end') -and ($cpu -gt 40 -or $total -le 0)) {
            $state = 'busy'
        }
        $line = "$key $state $count $gap $($now-$start) $cpu"
        if ($Frequency) {
            try { $mhz = [HostClock]::Frequencies() } catch { $mhz = 'unknown' }
            $speeds.WriteLine("$key $mhz")
        }
        if ($ObservedVm) {
            $observations.WriteLine($line)
            foreach ($value in $batch) { $observations.WriteLine($value) }
            if ($observations.BaseStream.Position -gt 4MB) { throw 'Observation limit' }
        }
        $log.WriteLine($line)
        $child.StandardInput.WriteLine($line)
        $seen++
        $inside = !$key.EndsWith(':end')
        $initial = $sample
    }
    if (!$child.WaitForExit(5000)) { throw 'Child did not exit after closing its output' }
    if ($child.ExitCode -ne 0) { exit $child.ExitCode }
    if ($seen -ne $expected -or $state -ne 'clear') { throw 'Incomplete or rejected host evidence' }
} finally {
    $log.Dispose()
    if ($Frequency) { $speeds.Dispose() }
    if ($ObservedVm) { $observations.Dispose() }
    if ($ControllerLog) { $script:helperLog.Dispose() }
    if ($child) {
        $child.StandardInput.Close()
        if (!$child.HasExited -and !$child.WaitForExit(5000)) { $child.Kill() }
        $child.Dispose()
    }
}

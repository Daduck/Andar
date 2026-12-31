# Local interactive Windows controller only. Remote jobs use the household supervisor.
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class ControllerInput {
    [StructLayout(LayoutKind.Sequential)]
    struct Input { public uint Size, Last; }
    [DllImport("user32.dll")] static extern bool GetLastInputInfo(ref Input input);
    public static double Idle() {
        var input = new Input { Size = 8 };
        if (!GetLastInputInfo(ref input)) return -1;
        return unchecked((uint)Environment.TickCount - input.Last) / 1000.0;
    }
}
"@

function Get-DesktopActivity { [ControllerInput]::Idle() }

function Initialize-ControllerLoad {
    param([string]$Path)
    $script:helpers = @{}
    $script:helperLog = [IO.StreamWriter]::new([IO.File]::Open($Path,'CreateNew','Write','Read'))
    $script:helperLog.AutoFlush = $true
    foreach ($item in Get-CimInstance Win32_Process -Filter "Name='python.exe'") {
        $role = switch -Regex ($item.CommandLine) {
            '\\AndarDB\\Dashboard\\run\.py(?:"|\s|$)' {'dashboard'; break}
            '\\AndarDB\\E8\\[\w-]+\\writer\.py(?:"|\s|$)' {'export'; break}
            '\s-m\s+lab\.telemetry(\s|$)' {'telemetry'; break}
        }
        if ($role) {
            $process = Get-Process -Id $item.ProcessId
            $script:helpers[$process.Id] = @{role=$role; born=$process.StartTime; first=$process.CPU; previous=$process.CPU}
        }
    }
}

function Test-ControllerHelper {
    param($Process, [int]$ChildId)
    if ($Process.ProcessName -ne 'python' -or $null -eq $Process.CPU -or !$Process.StartTime) { return $false }
    $id = $Process.Id
    if (!$script:helpers.ContainsKey($id)) {
        if (!$ChildId) { return $false }
        $info = Get-CimInstance Win32_Process -Filter "ProcessId=$id"
        if ($info.ParentProcessId -ne $ChildId -or $info.CommandLine -notmatch 'andar-worker\.lock' -or
            $info.CommandLine -notmatch 'msvcrt\.locking') { return $false }
        $script:helpers[$id] = @{role='slot'; born=$Process.StartTime; first=0; previous=0}
    }
    $entry = $script:helpers[$id]
    $cpu = $Process.CPU
    if ($entry.born -ne $Process.StartTime -or $null -eq $entry.first -or $null -eq $cpu) { return $false }
    $delta = $cpu-$entry.previous
    $sum = $cpu-$entry.first
    $script:helperLog.WriteLine(('{0} {1} {2}' -f $entry.role,[int]($delta*1000000),[int]($sum*1000000)))
    $entry.previous = $cpu
    return ($delta -ge 0 -and $delta -le 0.05 -and $sum -le 2)
}

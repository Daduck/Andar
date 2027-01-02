// Windows PowerShell 5.1. Only aggregate observations leave this process.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.InteropServices;

public sealed class HostLoad {
    [StructLayout(LayoutKind.Sequential)]
    struct Memory {
        public uint Size, Load;
        public ulong Physical, Available, Page, AvailablePage, Virtual, AvailableVirtual, Extended;
    }
    [DllImport("kernel32.dll")]
    static extern bool GlobalMemoryStatusEx(ref Memory memory);
    [DllImport("kernel32.dll")]
    static extern bool GetSystemTimes(out long idle, out long kernel, out long user);

    public static string Category(string name) {
        switch (name.ToLowerInvariant()) {
            case "runner.worker": return "runner";
            case "andar-bench": return "andar";
            case "cargo": case "rustc": case "cl": case "link":
            case "ninja": case "cmake": case "unrealeditor": return "build";
            case "msiexec": return "install";
            case "obs64": case "vlc": case "ffmpeg": return "media";
            case "python": case "python3": return "python";
            case "qemu-system-x86_64": return "vm";
            default: return null;
        }
    }

    readonly Stopwatch clock = Stopwatch.StartNew();
    readonly Process self = Process.GetCurrentProcess();
    readonly long baseline;
    HashSet<int> previous;
    PerformanceCounter disk;
    public HostLoad() {
        try {
            disk = new PerformanceCounter("PhysicalDisk", "Disk Bytes/sec", "_Total", true);
            disk.NextValue();
        } catch { disk = null; }
        baseline = self.TotalProcessorTime.Ticks;
        clock.Restart();
    }

    public sealed class Point {
        public long Ms, Idle, Total, MiB, BytesPerSecond, CpuUs, SampleUs;
        public int Started, Exited;
        public string Categories;
        public override string ToString() {
            return String.Join(" ", Ms, Idle, Total, MiB, BytesPerSecond, Started, Exited,
                               CpuUs, SampleUs, Categories);
        }
    }

    public Point Read(int child, int expectedVm) {
        long start = clock.ElapsedTicks;
        var p = new Point();
        Memory m = new Memory();
        m.Size = (uint)Marshal.SizeOf(m);
        long kernel, user;
        if (!GlobalMemoryStatusEx(ref m) || !GetSystemTimes(out p.Idle, out kernel, out user))
            throw new InvalidOperationException("Host counters unavailable");
        p.Total = kernel + user;
        p.MiB = (long)(m.Available >> 20);
        var categories = new SortedSet<string>(StringComparer.Ordinal);
        var current = new HashSet<int>();
        foreach (Process proc in Process.GetProcesses()) {
            using (proc) {
                current.Add(proc.Id);
                string kind = Category(proc.ProcessName);
                if (kind != null && proc.Id != child && !(kind == "vm" && proc.Id == expectedVm))
                    categories.Add(kind);
            }
        }
        if (previous != null) {
            foreach (int id in current) if (!previous.Contains(id)) p.Started++;
            foreach (int id in previous) if (!current.Contains(id)) p.Exited++;
        }
        previous = current;
        p.Categories = categories.Count == 0 ? "-" : String.Join(",", categories);
        try {
            p.BytesPerSecond = disk == null ? -1 : (long)disk.NextValue();
        } catch { disk = null; p.BytesPerSecond = -1; }
        p.CpuUs = (self.TotalProcessorTime.Ticks - baseline) / 10;
        p.SampleUs = (clock.ElapsedTicks - start) * 1000000 / Stopwatch.Frequency;
        p.Ms = clock.ElapsedMilliseconds;
        return p;
    }
}

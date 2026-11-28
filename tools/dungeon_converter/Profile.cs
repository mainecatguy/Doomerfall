// Stage timer for load-time profiling (work/notes/20261128-092351.md). Off unless DD_PROFILE names a file; then each
// Mark appends "<pid> <stage> <wall ms since the last mark> <wall ms since start> <process CPU ms since the last mark>".
// Never writes to stdout or stderr, so converter output stays byte-identical. tools/loadprofile/profile_convert.py runs
// the cases and sums the stages.
using System;
using System.Diagnostics;
using System.IO;

static class Prof
{
    static readonly string path = Environment.GetEnvironmentVariable("DD_PROFILE");
    static readonly Stopwatch clock = Stopwatch.StartNew();
    // The first mark counts from process start, so it includes .NET startup and loading the program.
    static readonly double first = path == null ? 0 : -(DateTime.Now - Process.GetCurrentProcess().StartTime).TotalMilliseconds;
    static double last = first, lastCpu;

    public static void Mark(string stage)
    {
        if (path == null) return;
        double now = clock.Elapsed.TotalMilliseconds, cpu = Process.GetCurrentProcess().TotalProcessorTime.TotalMilliseconds;
        File.AppendAllText(path, FormattableString.Invariant($"{Environment.ProcessId} {stage} {now - last:F1} {now - first:F1} {cpu - lastCpu:F1}\n"));
        last = now;
        lastCpu = cpu;
    }
}

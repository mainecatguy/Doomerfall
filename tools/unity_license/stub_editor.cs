// Stand-in for ...\Editor\Unity.exe, used only by tools/unity_license/retry_test.py to drive quiet_run's license retry
// path end to end (a real license failure cannot be created safely; see work/notes/20261203-224201.md).
// Compile: csc.exe /out:<dir>\Editor\Unity.exe stub_editor.cs
// Mode file <exe dir>\stub_mode.txt: "fail-once" (first run fails, later runs succeed; counter in stub_count.txt),
// "fail-always", "ok", or "ok-hub" (succeeds, leaving a child "Unity Hub.exe" that waits 120 s in the lane's job;
// compile this file a second time as <dir>\Editor\Unity Hub.exe for it). A failing run writes the editor's failure line to -logFile and exits 21, like Unity 2019.4.
using System;
using System.IO;
using System.Threading;

class StubEditor
{
    static int Main(string[] args)
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        // Compiled as "Unity Hub.exe": a stand-in Hub that only waits (it is started by the "ok-hub" mode below).
        if (Path.GetFileName(System.Diagnostics.Process.GetCurrentProcess().MainModule.FileName)
                .Equals("Unity Hub.exe", StringComparison.OrdinalIgnoreCase))
        {
            Thread.Sleep(120000);
            return 0;
        }
        string log = null;
        for (int i = 0; i + 1 < args.Length; i++)
            if (args[i].Equals("-logFile", StringComparison.OrdinalIgnoreCase)) log = args[i + 1];
        string mode = File.Exists(Path.Combine(dir, "stub_mode.txt"))
            ? File.ReadAllText(Path.Combine(dir, "stub_mode.txt")).Trim() : "ok";
        string countFile = Path.Combine(dir, "stub_count.txt");
        int count = File.Exists(countFile) ? int.Parse(File.ReadAllText(countFile).Trim()) : 0;
        File.WriteAllText(countFile, (count + 1).ToString());
        // "fail-once-1": like fail-once, but exits 1, so only the log line shows the license failure.
        bool fail = mode == "fail-always" || ((mode == "fail-once" || mode == "fail-once-1") && count == 0);
        if (mode == "ok-hub")  // leave a Hub-named child in the lane's job, as an editor-started Hub would be
            System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(Path.Combine(dir, "Unity Hub.exe"))
                { UseShellExecute = false });
        Thread.Sleep(1500);
        string text = fail
            ? "[Licensing::Module] Channel doesn't exist: stub\nNo valid Unity Editor license found. Please activate your license.\n"
            : "[Licensing::Module] Serial number assigned to: \"STUB\"\nExiting batchmode successfully now!\n";
        if (log != null) File.WriteAllText(log, "stub editor run " + (count + 1) + "\n" + text);
        return fail ? (mode == "fail-once-1" ? 1 : 21) : 0;
    }
}

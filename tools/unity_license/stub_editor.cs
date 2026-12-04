// Stand-in for ...\Editor\Unity.exe, used only by tools/unity_license/retry_test.py to drive quiet_run's license retry
// path end to end (a real license failure cannot be created safely; see work/notes/20261203-224201.md).
// Compile: csc.exe /out:<dir>\Editor\Unity.exe stub_editor.cs
// Mode file <exe dir>\stub_mode.txt: "fail-once" (first run fails, later runs succeed; counter in stub_count.txt),
// "fail-always", or "ok". A failing run writes the editor's failure line to -logFile and exits 21, like Unity 2019.4.
using System;
using System.IO;
using System.Threading;

class StubEditor
{
    static int Main(string[] args)
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        string log = null;
        for (int i = 0; i + 1 < args.Length; i++)
            if (args[i].Equals("-logFile", StringComparison.OrdinalIgnoreCase)) log = args[i + 1];
        string mode = File.Exists(Path.Combine(dir, "stub_mode.txt"))
            ? File.ReadAllText(Path.Combine(dir, "stub_mode.txt")).Trim() : "ok";
        string countFile = Path.Combine(dir, "stub_count.txt");
        int count = File.Exists(countFile) ? int.Parse(File.ReadAllText(countFile).Trim()) : 0;
        File.WriteAllText(countFile, (count + 1).ToString());
        bool fail = mode == "fail-always" || (mode == "fail-once" && count == 0);
        Thread.Sleep(1500);
        string text = fail
            ? "[Licensing::Module] Channel doesn't exist: stub\nNo valid Unity Editor license found. Please activate your license.\n"
            : "[Licensing::Module] Serial number assigned to: \"STUB\"\nExiting batchmode successfully now!\n";
        if (log != null) File.WriteAllText(log, "stub editor run " + (count + 1) + "\n" + text);
        return fail ? 21 : 0;
    }
}

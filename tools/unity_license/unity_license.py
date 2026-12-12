"""Unity editor license preflight for scripts/overnight/quiet_run.py (work/notes/20261203-221301.md has the findings).

Unity 2019.4 asks a licensing helper for its license over the named pipe Unity-LicenseClient-<USERNAME>. Only one
process can serve that pipe. Two helpers can:
  - Hub's helper (Hub package, ...\\WindowsApps\\UnityTechnologies.UnityHub_*\\app\\UnityLicensingClient_V1\\). It finds
    the license only when it runs with the Hub package's identity, because the license file lives in the package's
    virtualized LocalAppData.
  - The editor's own old helper (...\\Editor\\Data\\Resources\\Licensing\\Client\\, 1.6.2). The editor starts it when
    nobody serves the pipe. Once it holds the pipe, Hub's helper cannot start.
So before an editor launch the preflight makes sure Hub's helper serves the pipe, started with package identity
(Invoke-CommandInDesktopPackage). Package activation puts it outside every quiet_run job and on the user's desktop,
so it outlives the lane; start_hub_helper keeps its console window from showing. A cross-process lock keeps two lanes
from racing. Processes are stopped only by pid, and only ones a quiet_run lane started (or the old helper when no
editor outside the lanes uses it). All output goes to stdout.
"""
import ctypes
import json
import msvcrt
import os
import re
import subprocess
import sys
import time
import traceback
from ctypes import wintypes

HUB_FAMILY = "UnityTechnologies.UnityHub_2vrhnee42bhxm"
HUB_APP_ID = "UnityHub"
HUB_HELPER_DEFAULT = (r"C:\Program Files\WindowsApps\UnityTechnologies.UnityHub_4.0.2.65535_x64__2vrhnee42bhxm"
                      r"\app\UnityLicensingClient_V1\Unity.Licensing.Client.exe")
HUB_HELPER_LOG = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Packages", HUB_FAMILY,
                              r"LocalCache\Local\Unity\Unity.Licensing.Client.log")
LOCK_PATH = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp", "doomerfall-unity-license.lock")
LOCK_WAIT = 120          # seconds to wait for another lane's preflight
CONNECT_HOLD = 30        # seconds to keep the lock after the launch, unless the editor log shows licensing sooner
OLD_HELPER_WAIT = 60     # seconds to let the editor's own helper exit by itself
START_WAIT = 60          # seconds to wait for Hub's helper to serve the pipe
LICENSE_FAILED = 21
FAILURE_LINES = ("No valid Unity Editor license found", "License is not active")
JOB_NAME = "Local\\quiet-run-job-{pid}-{n}"   # quiet_run names its jobs like this so lanes can be recognised
JOBS_PER_RUN = 4

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenJobObjectW.restype = wintypes.HANDLE
kernel32.OpenJobObjectW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.IsProcessInJob.argtypes = [wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
kernel32.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
DesktopEnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.LPWSTR, wintypes.LPARAM)
WindowEnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.GetProcessWindowStation.restype = wintypes.HANDLE
user32.EnumDesktopsW.argtypes = [wintypes.HANDLE, DesktopEnumProc, wintypes.LPARAM]
user32.OpenDesktopW.restype = wintypes.HANDLE
user32.OpenDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
user32.EnumDesktopWindows.argtypes = [wintypes.HANDLE, WindowEnumProc, wintypes.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.CloseDesktop.argtypes = [wintypes.HANDLE]
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
JOB_OBJECT_QUERY = 0x4
NO_WINDOW = subprocess.CREATE_NO_WINDOW
START_WITHOUT_WINDOW = "--start-without-window"


def say(message):
    print(f"quiet_run: license preflight: {message}", flush=True)


def channel():
    return f"Unity-LicenseClient-{os.environ.get('USERNAME', 'user')}"


def resolve_program(program):
    """The file CreateProcess (quiet_run passes no application name) will start for this program: '.exe' is added when
    there is no extension; a relative path is taken against quiet_run's own current directory (not --cwd, which only
    sets the child's); a bare name is looked up in quiet_run's exe folder, its current directory, the system folders,
    then PATH. Builds often run a plain `Unity.exe` found on PATH."""
    import shutil
    name = program if os.path.splitext(program)[1] else program + ".exe"
    if os.path.isabs(name):
        return name
    if os.path.dirname(name):
        return os.path.normpath(os.path.join(os.getcwd(), name))
    windows = os.environ.get("SystemRoot", r"C:\Windows")
    for folder in (os.path.dirname(sys.executable), os.getcwd(), os.path.join(windows, "System32"), windows):
        if os.path.isfile(os.path.join(folder, name)):
            return os.path.join(folder, name)
    return shutil.which(name) or name


def is_editor(command):
    """True for the Unity editor (...\\Editor\\Unity.exe, also when started as a bare name found on PATH), not for
    Unity-made games such as DaggerfallUnity.exe."""
    path = resolve_program(command[0]).replace("/", "\\").lower()
    return os.path.basename(path) == "unity.exe" and "\\editor\\unity.exe" in path


def log_file(command, cwd=None):
    """The editor's -logFile, made absolute against the directory the editor runs in."""
    for i, arg in enumerate(command[:-1]):
        if arg.lower() == "-logfile":
            return os.path.normpath(os.path.join(cwd or os.getcwd(), command[i + 1]))
    return None


def powershell(command):
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True,
                          text=True, creationflags=NO_WINDOW)


# --- processes -------------------------------------------------------------------------------------------------

def processes():
    """Unity, Hub, helper and python processes, with parent, path and command line (CIM)."""
    out = powershell("Get-CimInstance Win32_Process -Filter \"Name like 'Unity%' or Name like 'python%'\" | "
                     "Select-Object ProcessId,ParentProcessId,Name,ExecutablePath,CommandLine,"
                     "@{n='Created';e={$_.CreationDate.ToFileTimeUtc()}} | "
                     "ConvertTo-Json -Compress").stdout
    data = json.loads(out) if out.strip() else []
    rows = [data] if isinstance(data, dict) else data
    for row in rows:
        row["ExecutablePath"] = row.get("ExecutablePath") or ""
        row["CommandLine"] = row.get("CommandLine") or ""
    return rows


def is_hub_helper(p):
    return p["Name"].lower() == "unity.licensing.client.exe" and \
        "\\windowsapps\\unitytechnologies.unityhub_" in p["ExecutablePath"].lower()


def serves_channel(p):
    return f"--namedpipe {channel()}".lower() in p["CommandLine"].lower()


def is_old_helper(p):
    """The editor's own helper (it is an apphost exe next to Unity.Licensing.Client.dll in the editor's folder)."""
    return p["Name"].lower() == "unity.licensing.client.exe" and not is_hub_helper(p) and \
        ("\\editor\\data\\resources\\licensing\\" in p["ExecutablePath"].lower() or serves_channel(p))


def is_hub(p):
    return p["Name"].lower() == "unity hub.exe"


def is_running_editor(p):
    return is_editor([p["ExecutablePath"] or p["Name"]])


def pipe_exists():
    """True if some process serves the channel's pipe (os.path.exists does not see pipes; WaitNamedPipe fails with
    ERROR_FILE_NOT_FOUND only when no server exists, and times out when all instances are busy)."""
    if kernel32.WaitNamedPipeW(rf"\\.\pipe\{channel()}", 1):
        return True
    return ctypes.get_last_error() != 2


def in_any_job(pid):
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    result = wintypes.BOOL()
    ok = kernel32.IsProcessInJob(handle, None, ctypes.byref(result))
    kernel32.CloseHandle(handle)
    return bool(result.value) if ok else None


def private_desktop_pids():
    """Pids that own a window on a quiet_run private desktop (named quiet-run-*)."""
    names, pids = [], set()

    def desktop(name, _):
        if name.startswith("quiet-run-"):
            names.append(name)
        return True

    def window(hwnd, _):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        pids.add(pid.value)
        return True

    user32.EnumDesktopsW(user32.GetProcessWindowStation(), DesktopEnumProc(desktop), 0)
    for name in names:
        handle = user32.OpenDesktopW(name, 0, False, 0x0001 | 0x0040)  # DESKTOP_READOBJECTS | DESKTOP_ENUMERATE
        if handle:
            user32.EnumDesktopWindows(handle, WindowEnumProc(window), 0)
            user32.CloseDesktop(handle)
    return pids


def window_pids_on(desktop_name):
    """Pids that own a top-level window (hidden ones included) on the named desktop."""
    pids = set()

    def window(hwnd, _):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        pids.add(pid.value)
        return True

    handle = user32.OpenDesktopW(desktop_name, 0, False, 0x0001 | 0x0040)  # DESKTOP_READOBJECTS | DESKTOP_ENUMERATE
    if handle:
        user32.EnumDesktopWindows(handle, WindowEnumProc(window), 0)
        user32.CloseDesktop(handle)
    return pids


class PROCESS_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [("ExitStatus", ctypes.c_void_p), ("PebBaseAddress", ctypes.c_void_p),
                ("AffinityMask", ctypes.c_void_p), ("BasePriority", ctypes.c_void_p),
                ("UniqueProcessId", ctypes.c_void_p), ("InheritedFromUniqueProcessId", ctypes.c_void_p)]


ntdll = ctypes.WinDLL("ntdll")
ntdll.NtQueryInformationProcess.argtypes = [wintypes.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong,
                                            ctypes.c_void_p]
kernel32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                       ctypes.POINTER(ctypes.c_size_t)]


def startup_desktop(pid):
    """The desktop a process was started on (RTL_USER_PROCESS_PARAMETERS.DesktopInfo, x64 offsets), e.g.
    'WinSta0\\quiet-run-123', '' when it inherited its creator's, or None when it cannot be read."""
    handle = kernel32.OpenProcess(0x0400 | 0x0010, False, pid)  # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ
    if not handle:
        return None
    try:
        def read(address, size):
            buffer, done = ctypes.create_string_buffer(size), ctypes.c_size_t()
            if not kernel32.ReadProcessMemory(handle, address, buffer, size, ctypes.byref(done)) or done.value != size:
                raise OSError
            return buffer.raw

        info = PROCESS_BASIC_INFORMATION()
        if ntdll.NtQueryInformationProcess(handle, 0, ctypes.byref(info), ctypes.sizeof(info), None):
            return None
        params = int.from_bytes(read(info.PebBaseAddress + 0x20, 8), "little")
        desktop = read(params + 0xC0, 16)  # UNICODE_STRING DesktopInfo: USHORT Length, USHORT Max, pad, PWSTR Buffer
        length, address = int.from_bytes(desktop[:2], "little"), int.from_bytes(desktop[8:], "little")
        return read(address, length).decode("utf-16-le") if length else ""
    except OSError:
        return None
    finally:
        kernel32.CloseHandle(handle)


def on_desktop(pid, desktop_name):
    """True only with proof that the process lives on that desktop: it owns a window there, or it was started on it."""
    if not desktop_name:
        return False
    if pid in window_pids_on(desktop_name):
        return True
    started_on = startup_desktop(pid)
    return bool(started_on) and started_on.lower().split("\\")[-1] == desktop_name.lower()


class Lanes:
    """Tells which processes a quiet_run lane started: in a (named) quiet_run job, below a running quiet_run, or
    owning a window on a quiet_run private desktop."""

    def __init__(self, rows):
        self.rows = {p["ProcessId"]: p for p in rows}
        self.runners = {p["ProcessId"] for p in rows
                        if p["Name"].lower().startswith("python") and "quiet_run.py" in p["CommandLine"].lower()}
        self.jobs = []
        for pid in self.runners:
            for n in range(JOBS_PER_RUN):
                job = kernel32.OpenJobObjectW(JOB_OBJECT_QUERY, False, JOB_NAME.format(pid=pid, n=n))
                if job:
                    self.jobs.append(job)
        self.desktop_pids = private_desktop_pids()

    def close(self):
        for job in self.jobs:
            kernel32.CloseHandle(job)
        self.jobs = []

    def in_lane_job(self, pid):
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        try:
            for job in self.jobs:
                result = wintypes.BOOL()
                if kernel32.IsProcessInJob(handle, job, ctypes.byref(result)) and result.value:
                    return True
        finally:
            kernel32.CloseHandle(handle)
        return False

    def below_runner(self, pid):
        seen = set()
        while pid in self.rows and pid not in seen:
            seen.add(pid)
            pid = self.rows[pid]["ParentProcessId"]
            if pid in self.runners:
                return True
        return False

    def started_by_lane(self, pid):
        """The process or one of its living ancestors is in a lane job or owns a window on a private desktop (so a
        helper whose parent is a hidden Hub counts too), or it descends from a running quiet_run."""
        if self.below_runner(pid):
            return True
        seen = set()
        while pid in self.rows and pid not in seen:
            seen.add(pid)
            if pid in self.desktop_pids or self.in_lane_job(pid):
                return True
            pid = self.rows[pid]["ParentProcessId"]
        return False


def stop(pid, why):
    say(f"stopping pid {pid} and its children ({why})")
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, creationflags=NO_WINDOW)


def describe(p):
    return f"pid {p['ProcessId']} (parent {p['ParentProcessId']}, {p['ExecutablePath'] or p['Name']})"


# --- Hub's helper ----------------------------------------------------------------------------------------------

def hub_helper_path():
    for location in powershell(f"(Get-AppxPackage -Name {HUB_FAMILY.split('_')[0]}).InstallLocation"
                               ).stdout.strip().splitlines():
        path = os.path.join(location.strip(), r"app\UnityLicensingClient_V1\Unity.Licensing.Client.exe")
        if os.path.exists(path):
            return path
    return HUB_HELPER_DEFAULT


def start_hub_helper():
    """Starts Hub's helper with the Hub package's identity (method 1a in the notes)."""
    path = hub_helper_path()
    say(f"starting Hub's helper with package identity: {path} --namedPipe {channel()}")
    # The helper is a console program. Started directly, it gets a console window on the user's desktop ("Starting IPC
    # server", in Windows Terminal), because Invoke-CommandInDesktopPackage cannot hide it. So pythonw, which has no
    # console, runs in the package instead and starts the helper without a window (start_without_window).
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    arguments = subprocess.list2cmdline([os.path.abspath(__file__), START_WITHOUT_WINDOW, path, "--namedPipe",
                                         channel(), "--cloudEnvironment", "production"]).replace("'", "''")
    result = powershell(f"Invoke-CommandInDesktopPackage -PackageFamilyName {HUB_FAMILY} -AppId {HUB_APP_ID} "
                        f"-Command '{pythonw}' -Args '{arguments}'")
    if result.returncode:
        say(f"Invoke-CommandInDesktopPackage failed ({result.returncode}): {result.stderr.strip()[:300]}")
        return False
    return True


def start_without_window(command):
    """Runs in the Hub package (see start_hub_helper). The child inherits the package identity and outlives this."""
    subprocess.Popen(command, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL)


def start_hub():
    """Fallback (method 1b): start Hub through the shell, so Explorer is its parent; Hub then starts its helper."""
    say("starting Unity Hub through the shell as a fallback")
    subprocess.run(["explorer.exe", f"shell:AppsFolder\\{HUB_FAMILY}!{HUB_APP_ID}"], creationflags=NO_WINDOW)


def license_files_found(pid):
    """The last 'Processed N license files' count Hub's helper logged for this pid, or None."""
    found = None
    try:
        with open(HUB_HELPER_LOG, encoding="utf-8", errors="replace") as log:
            for line in log:
                if f"[{pid:>6}]" in line:
                    match = re.search(r"Processed (\d+) license files", line)
                    if match:
                        found = int(match.group(1))
    except OSError:
        pass
    return found


# --- preflight -------------------------------------------------------------------------------------------------

class Lock:
    """An exclusive lock on a file, shared by every quiet_run on this machine. Windows drops it if we die."""

    def __init__(self):
        os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
        self.file = open(LOCK_PATH, "a+")
        deadline = time.monotonic() + LOCK_WAIT
        waited = False
        while True:
            try:
                self.file.seek(0)
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
                say(f"took {LOCK_PATH}")
                return
            except OSError:
                if time.monotonic() >= deadline:
                    self.file.close()
                    self.file = None
                    raise TimeoutError(f"another quiet_run held {LOCK_PATH} for {LOCK_WAIT} s")
                if not waited:
                    say("waiting for another lane's preflight")
                    waited = True
                time.sleep(0.25)

    def release(self):
        if self.file:
            self.file.seek(0)
            try:
                msvcrt.locking(self.file.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
            self.file.close()
            self.file = None
            say("released the lock")


class OwnerEditorHolds(Exception):
    """Goal step 2d: the old helper serves an editor outside the lanes. Fail clearly; never launch over it."""


def preflight():
    """Makes sure Hub's helper serves the license pipe. Returns (ok, findings). Call it with the lock held."""
    findings = []

    def note(message):
        findings.append(message)
        say(message)

    # f. A Hub a lane started (in a quiet_run job, below a quiet_run, or on a private desktop) holds or blocks the
    # channel and dies with its lane. Stop it; a Hub outside the lanes is never touched.
    rows = processes()
    lanes = Lanes(rows)
    try:
        hub_pids = {p["ProcessId"] for p in rows if is_hub(p)}
        for p in rows:
            if is_hub(p) and p["ParentProcessId"] not in hub_pids and lanes.started_by_lane(p["ProcessId"]):
                stop(p["ProcessId"], f"Unity Hub started by a quiet_run lane, {describe(p)}")
                findings.append(f"stopped lane Hub {describe(p)}")
                time.sleep(1)
    finally:
        lanes.close()

    deadline = time.monotonic() + OLD_HELPER_WAIT
    waiting = False
    while True:
        rows = processes()
        hub_helpers = [p for p in rows if is_hub_helper(p) and serves_channel(p)]
        old_helpers = [p for p in rows if is_old_helper(p)]
        if hub_helpers and not old_helpers:
            # c. Hub's helper holds it.
            p = hub_helpers[0]
            lanes = Lanes(rows)
            try:
                lane_helper = lanes.started_by_lane(p["ProcessId"])
            finally:
                lanes.close()
            if not lane_helper:
                note(f"Hub's helper holds {channel()}: {describe(p)}, license files "
                     f"{license_files_found(p['ProcessId'])}")
                return wait_for_pipe(findings)
            stop(p["ProcessId"], f"Hub's helper started inside a quiet_run lane, {describe(p)}")
            findings.append(f"stopped lane helper {describe(p)}")
            time.sleep(1)
            continue
        if not old_helpers:
            break
        # d. The editor's own helper holds the channel. It normally exits ~13 s after its last editor quits.
        if time.monotonic() < deadline:
            if not waiting:
                note(f"the editor's own helper holds the channel: {', '.join(describe(p) for p in old_helpers)}; "
                     f"waiting up to {OLD_HELPER_WAIT} s for it to exit")
                waiting = True
            time.sleep(1)
            continue
        lanes = Lanes(rows)
        try:
            outside = [p for p in rows if is_running_editor(p) and not lanes.started_by_lane(p["ProcessId"])]
        finally:
            lanes.close()
        if outside:
            raise OwnerEditorHolds("the editor's own helper still holds the license channel and an editor outside the "
                                   f"lanes may use it: {', '.join(describe(p) for p in outside)}. Not stopping "
                                   "anything and not launching; close that editor and retry.")
        for p in old_helpers:
            stop(p["ProcessId"], f"the editor's own helper still held {channel()} after {OLD_HELPER_WAIT} s")
            findings.append(f"stopped old helper {describe(p)}")
        time.sleep(2)

    # e. Nobody holds the channel: start Hub's helper outside every job, with package identity.
    note(f"no helper holds {channel()}")
    started = start_hub_helper()
    hub_fallback = not started
    if hub_fallback:
        start_hub()
    deadline = time.monotonic() + START_WAIT
    while time.monotonic() < deadline:
        time.sleep(1)
        hub_helpers = [p for p in processes() if is_hub_helper(p) and serves_channel(p)]
        if hub_helpers and pipe_exists():
            p = hub_helpers[0]
            time.sleep(1)  # let it read its license files
            note(f"Hub's helper now holds {channel()}: {describe(p)}, in any job: {in_any_job(p['ProcessId'])}, "
                 f"license files {license_files_found(p['ProcessId'])}")
            return True, findings
        if not hub_fallback and time.monotonic() > deadline - START_WAIT / 2:
            start_hub()
            hub_fallback = True
    note(f"Hub's helper did not take {channel()} within {START_WAIT} s")
    return False, findings


def wait_for_pipe(findings, seconds=10):
    deadline = time.monotonic() + seconds
    while not pipe_exists() and time.monotonic() < deadline:
        time.sleep(0.25)
    return True, findings


def license_failed(code, log, since):
    if code == LICENSE_FAILED:
        return True
    if log and os.path.exists(log) and os.path.getmtime(log) >= since:
        with open(log, encoding="utf-8", errors="replace") as h:
            text = h.read()
        return any(line in text for line in FAILURE_LINES)
    return False


class EditorWatch:
    """quiet_run calls this while the editor runs. It keeps the preflight lock until the editor has talked to the
    helper (its log shows [Licensing::Module]), for at most CONNECT_HOLD seconds, then releases it. Once the editor
    has exited, it logs any Unity Hub left in the lane's job and ends the job, instead of waiting for the timeout."""

    def __init__(self, lock, command, cwd=None):
        self.lock, self.command, self.log = lock, command, log_file(command, cwd)
        self.started, self.since = time.monotonic(), time.time() - 2
        self.checked_hubs = False
        self.hubs_before = hub_snapshot()  # made before the launch: only Hubs that appear after it can be ours

    def after_exit(self):
        """run_editor calls this once quiet_run has returned. quiet_run calls the tick only while the job is alive, so
        when the editor is the last process in its job the loop can end without a tick after the editor exited."""
        if not self.checked_hubs:
            self.checked_hubs = True
            stop_editor_hubs(self.command, self.hubs_before, getattr(self, "desktop_name", None))

    def __call__(self, process):
        self.desktop_name = getattr(process, "name", None)
        if not process.main_running() and not self.checked_hubs:
            self.checked_hubs = True
            stop_editor_hubs(self.command, self.hubs_before, self.desktop_name)
            if report_job_hubs(process.job_pids()) and process.job:
                # End only what is left in the job (the editor has already exited). Not process.terminate(): that
                # closes the job without setting returncode, so quiet_run's next poll() would ask about a NULL job
                # (its own) and could wait for the timeout. Here the job empties and poll() returns the editor's code.
                kernel32.TerminateJobObject(process.job, 1)
        if not self.lock or not self.lock.file or time.monotonic() < getattr(self, "next_look", 0):
            return
        self.next_look = time.monotonic() + 0.5  # quiet_run polls every 10 ms; reading the log twice a second is plenty
        connected = False
        if self.log and os.path.exists(self.log) and os.path.getmtime(self.log) >= self.since:
            with open(self.log, encoding="utf-8", errors="replace") as h:
                connected = "[Licensing::Module]" in h.read()
        if connected or time.monotonic() - self.started > CONNECT_HOLD or not process.main_running():
            self.lock.release()


def run_editor(command, launch, use_preflight=True, cwd=None):
    """Preflight, launch the editor, and retry once on a license failure. launch(tick) runs the editor through
    quiet_run, calls tick(process) while it runs, and returns its exit code. cwd is the editor's working directory
    (quiet_run's --cwd), for a relative -logFile. use_preflight=False launches it exactly as before this module
    existed (no preflight, no hidden-Hub cleanup), for reproducing license failures."""
    log = log_file(command, cwd)
    if not use_preflight:
        say("skipped (--no-license-preflight)")
        return launch(None)
    code, findings = None, []
    for attempt in (1, 2):
        try:
            lock = Lock()
        except TimeoutError as error:
            say(str(error))
            return code if code is not None else LICENSE_FAILED
        try:
            ok, found = preflight()
            findings += found
        except OwnerEditorHolds as error:
            lock.release()
            say(str(error))
            return code if code is not None else LICENSE_FAILED
        except Exception as error:  # a preflight bug must not hide the editor's own result
            ok = False
            findings.append(f"preflight error: {error!r}")
            say(f"preflight error: {traceback.format_exc()}")
        if not ok:
            say("Hub's helper is not serving the license; launching anyway")
        since = time.time() - 2
        watch = EditorWatch(lock, command, cwd)
        try:
            result = launch(watch)
        finally:
            lock.release()
        watch.after_exit()
        if not license_failed(result, log, since):
            return result
        if code is None:
            code = result
        say(f"editor license failure (exit {result})"
            f"{'; running the preflight again and retrying once' if attempt == 1 else ''}")
    say("the editor is still unlicensed after the retry; exiting with the first exit code. Findings: "
        + " | ".join(findings))
    return code


def hub_snapshot(rows=None):
    """(pid, creation time) of every Unity Hub running now. Taken before the launch, it tells which Hubs are new."""
    return {(p["ProcessId"], p.get("Created")) for p in (processes() if rows is None else rows) if is_hub(p)}


def looks_like_editor_hub(p, command):
    """A hint, never proof: a `--silent` Hub whose command line carries this editor's -logFile/-projectPath values.
    A 2019.4 editor started without Hub launches `Unity Hub.exe -- --silent -- <the editor's own arguments>` through
    package activation, so that Hub escapes the lane's job and stays, windowless, on the lane's private desktop, where
    it takes over as the only Hub (the user's Start-menu launch then opens nothing). Other editors started with the
    same (for example relative) arguments produce the same line, so ownership is proven separately (owned_editor_hub)."""
    line = p["CommandLine"].lower().replace("/", "\\")  # the editor passes its paths on with backslashes
    if not is_hub(p) or "--silent" not in line:
        return False
    keys = [a.lower().replace("/", "\\") for i, a in enumerate(command[1:], 1)
            if command[i - 1].lower() in ("-logfile", "-projectpath")]
    return bool(keys) and all(k in line for k in keys)


def owned_editor_hub(p, before, desktop_name):
    """Proof that this run's editor started the Hub: it did not exist before this run's launch (pid and creation time
    not in the snapshot), and it lives on this run's own private desktop (a window there, or started on it)."""
    return (p["ProcessId"], p.get("Created")) not in before and on_desktop(p["ProcessId"], desktop_name)


def stop_editor_hubs(command, before, desktop_name):
    """After the editor exits: stops (by pid, with its children) the hidden Hub that this run's editor launched, only
    when owned_editor_hub proves it. A Hub that merely looks like it is logged and left alone. Looks twice, because
    package activation can start the Hub a moment after the editor asked for it."""
    logged = set()
    for attempt in range(2):
        if attempt:
            time.sleep(3)
        for p in processes():
            if not is_hub(p) or p["ProcessId"] in logged:
                continue
            new = (p["ProcessId"], p.get("Created")) not in before
            if new and owned_editor_hub(p, before, desktop_name):
                stop(p["ProcessId"], f"the hidden Unity Hub this editor launched on {desktop_name}, {describe(p)}")
                logged.add(p["ProcessId"])
            elif new and looks_like_editor_hub(p, command):
                say(f"a --silent Unity Hub like this editor's appeared, but it is not on {desktop_name or 'a private'} "
                    f"desktop, so it may belong to someone else; leaving it: {describe(p)}")
                logged.add(p["ProcessId"])


def report_job_hubs(job_pids):
    """Logs any Unity Hub inside the lane's job (started by the editor). Returns True if there was one."""
    if not job_pids:
        return False
    hubs = [p for p in processes() if p["ProcessId"] in job_pids and is_hub(p)]
    for p in hubs:
        say(f"Unity Hub started inside this lane's job: {describe(p)}. Closing the job ends it; the next preflight "
            "starts Hub's helper outside every job.")
    return bool(hubs)


if __name__ == "__main__" and sys.argv[1:2] == [START_WITHOUT_WINDOW]:
    start_without_window(sys.argv[2:])

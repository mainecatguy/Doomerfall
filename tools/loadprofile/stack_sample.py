"""Samples the main-thread call stack of one running process, by symbol (work/notes/20261128-113243.md).

Usage: stack_sample.py --exe PATH [--delay S] [--samples N] [--interval MS] [--out FILE]
Waits until a process whose image is exactly PATH runs (a private build, so it never touches another lane's or the
owner's game), waits --delay seconds, then suspends each thread briefly, walks its stack with dbghelp (symbols from the
.pdb next to the exe), and resumes it. Read only: it never stops or changes the process. Prints the busiest thread's
stacks, most common first, and how often each function is on the stack (inclusive).
"""
import argparse
import collections
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
dbg = ctypes.WinDLL(os.path.join(os.environ["SystemRoot"], "System32", "dbghelp.dll"), use_last_error=True)

TH32CS_SNAPPROCESS, TH32CS_SNAPTHREAD = 2, 4
PROCESS_ALL = 0x1F0FFF
THREAD_ALL = 0x1F03FF
CONTEXT_FULL = 0x10000B
IMAGE_FILE_MACHINE_AMD64 = 0x8664


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD), ("szExeFile", wt.WCHAR * 260)]


class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ThreadID", wt.DWORD), ("th32OwnerProcessID", wt.DWORD),
                ("tpBasePri", ctypes.c_long), ("tpDeltaPri", ctypes.c_long), ("dwFlags", wt.DWORD)]


class ADDRESS64(ctypes.Structure):
    _fields_ = [("Offset", ctypes.c_uint64), ("Segment", wt.WORD), ("Mode", ctypes.c_int)]


class STACKFRAME64(ctypes.Structure):
    _fields_ = [("AddrPC", ADDRESS64), ("AddrReturn", ADDRESS64), ("AddrFrame", ADDRESS64), ("AddrStack", ADDRESS64),
                ("AddrBStore", ADDRESS64), ("FuncTableEntry", ctypes.c_void_p), ("Params", ctypes.c_uint64 * 4), ("Far", wt.BOOL),
                ("Virtual", wt.BOOL), ("Reserved", ctypes.c_uint64 * 3), ("KdHelp", ctypes.c_uint64 * 17)]


class SYMBOL_INFOW(ctypes.Structure):
    _fields_ = [("SizeOfStruct", wt.ULONG), ("TypeIndex", wt.ULONG), ("Reserved", ctypes.c_uint64 * 2), ("Index", wt.ULONG),
                ("Size", wt.ULONG), ("ModBase", ctypes.c_uint64), ("Flags", wt.ULONG), ("Value", ctypes.c_uint64),
                ("Address", ctypes.c_uint64), ("Register", wt.ULONG), ("Scope", wt.ULONG), ("Tag", wt.ULONG),
                ("NameLen", wt.ULONG), ("MaxNameLen", wt.ULONG), ("Name", wt.WCHAR * 512)]


# x64 CONTEXT is 1232 bytes and must be 16-byte aligned; Rsp at 152, Rbp at 160, Rip at 248, ContextFlags at 48.
CTX_SIZE = 1232

k32.OpenProcess.restype = wt.HANDLE
k32.OpenThread.restype = wt.HANDLE
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
k32.GetThreadTimes.argtypes = [wt.HANDLE] + [ctypes.POINTER(ctypes.c_uint64)] * 4
FuncTableAccess = dbg.SymFunctionTableAccess64
GetModuleBase = dbg.SymGetModuleBase64
FuncTableAccess.restype = ctypes.c_void_p
FuncTableAccess.argtypes = [wt.HANDLE, ctypes.c_uint64]
GetModuleBase.restype = ctypes.c_uint64
GetModuleBase.argtypes = [wt.HANDLE, ctypes.c_uint64]
dbg.StackWalk64.argtypes = [wt.DWORD, wt.HANDLE, wt.HANDLE, ctypes.POINTER(STACKFRAME64), ctypes.c_void_p, ctypes.c_void_p,
                            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
dbg.SymInitializeW.argtypes = [wt.HANDLE, wt.LPCWSTR, wt.BOOL]
dbg.SymFromAddrW.argtypes = [wt.HANDLE, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(SYMBOL_INFOW)]


def find_process(exe):
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    entry = PROCESSENTRY32W(dwSize=ctypes.sizeof(PROCESSENTRY32W))
    ok = k32.Process32FirstW(snap, ctypes.byref(entry))
    found = None
    while ok:
        if entry.szExeFile.lower() == os.path.basename(exe).lower():
            h = k32.OpenProcess(0x1000, False, entry.th32ProcessID)  # PROCESS_QUERY_LIMITED_INFORMATION
            if h:
                buf, size = ctypes.create_unicode_buffer(1024), wt.DWORD(1024)
                if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)) and os.path.normcase(buf.value) == os.path.normcase(exe):
                    found = entry.th32ProcessID
                k32.CloseHandle(h)
        ok = k32.Process32NextW(snap, ctypes.byref(entry))
    k32.CloseHandle(snap)
    return found


def threads(pid):
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    entry = THREADENTRY32(dwSize=ctypes.sizeof(THREADENTRY32))
    ok, out = k32.Thread32First(snap, ctypes.byref(entry)), []
    while ok:
        if entry.th32OwnerProcessID == pid:
            out.append(entry.th32ThreadID)
        ok = k32.Thread32Next(snap, ctypes.byref(entry))
    k32.CloseHandle(snap)
    return out


def cpu_time(th):
    a, b, c, d = (ctypes.c_uint64() for _ in range(4))
    k32.GetThreadTimes(th, ctypes.byref(a), ctypes.byref(b), ctypes.byref(c), ctypes.byref(d))
    return c.value + d.value


def symbol(proc, addr, cache):
    if addr not in cache:
        info = SYMBOL_INFOW(SizeOfStruct=88, MaxNameLen=511)  # sizeof(SYMBOL_INFOW) with its one-character Name
        disp = ctypes.c_uint64()
        cache[addr] = info.Name if dbg.SymFromAddrW(proc, addr, ctypes.byref(disp), ctypes.byref(info)) else f"0x{addr:x}"
    return cache[addr]


def walk(proc, tid, cache):
    th = k32.OpenThread(THREAD_ALL, False, tid)
    if not th:
        return None
    raw = ctypes.create_string_buffer(CTX_SIZE + 16)
    base = (ctypes.addressof(raw) + 15) & ~15
    ctypes.c_uint32.from_address(base + 48).value = CONTEXT_FULL
    names = []
    if k32.SuspendThread(th) != 0xFFFFFFFF:
        try:
            if k32.GetThreadContext(th, ctypes.c_void_p(base)):
                frame = STACKFRAME64()
                frame.AddrPC.Offset = ctypes.c_uint64.from_address(base + 248).value
                frame.AddrFrame.Offset = ctypes.c_uint64.from_address(base + 160).value
                frame.AddrStack.Offset = ctypes.c_uint64.from_address(base + 152).value
                frame.AddrPC.Mode = frame.AddrFrame.Mode = frame.AddrStack.Mode = 3  # AddrModeFlat
                for _ in range(64):
                    if not dbg.StackWalk64(IMAGE_FILE_MACHINE_AMD64, proc, th, ctypes.byref(frame), ctypes.c_void_p(base), None,
                                           ctypes.cast(FuncTableAccess, ctypes.c_void_p), ctypes.cast(GetModuleBase, ctypes.c_void_p), None):
                        break
                    if frame.AddrPC.Offset == 0:
                        break
                    names.append(frame.AddrPC.Offset)  # named after sampling: the first lookup loads the .pdb, which takes seconds
        finally:
            k32.ResumeThread(th)
    used = cpu_time(th)
    k32.CloseHandle(th)
    return used, names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--delay", type=float, default=0)
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--interval", type=int, default=250)
    ap.add_argument("--wait", type=float, default=60, help="seconds to wait for the process to start")
    ap.add_argument("--out")
    args = ap.parse_args()
    exe = os.path.abspath(args.exe)
    t0, pid = time.time(), None
    while pid is None and time.time() - t0 < args.wait:
        pid = find_process(exe)
        time.sleep(0.2)
    if pid is None:
        sys.exit("process not found")
    seen = [pid]
    end = time.time() + args.delay
    while time.time() < end or not threads(pid):  # follow a restart: sample the instance alive after the delay
        now = find_process(exe)
        if now and now != seen[-1]:
            seen.append(now)
        pid = now or pid
        if time.time() - t0 > args.wait + args.delay:
            sys.exit(f"process gone (instances seen: {seen})")
        time.sleep(0.05)
    print(f"instances seen: {seen}", flush=True)
    proc = k32.OpenProcess(PROCESS_ALL, False, pid)
    dbg.SymSetOptions(0x2 | 0x4 | 0x10)  # undecorate, deferred loads, line numbers
    dbg.SymInitializeW(proc, os.path.dirname(exe), True)
    cache, stacks, last_cpu = {}, collections.defaultdict(list), {}
    for _ in range(args.samples):
        alive = threads(pid)
        if not alive:
            break
        for tid in alive:
            r = walk(proc, tid, cache)
            if r:
                used, names = r
                stacks[tid].append((used - last_cpu.get(tid, used), names))
                last_cpu[tid] = used
        time.sleep(args.interval / 1000)
    for tid in stacks:
        stacks[tid] = [(u, [symbol(proc, a, cache) for a in n]) for u, n in stacks[tid]]
    if not stacks:
        sys.exit("no thread could be sampled (the process had ended)")
    # The busiest thread is the one that used the most CPU while sampled.
    busiest = max(stacks, key=lambda t: sum(u for u, _ in stacks[t]))
    lines = [f"pid {pid}, {args.samples} samples every {args.interval} ms after {args.delay} s; busiest thread {busiest}, "
             f"cpu {sum(u for u, _ in stacks[busiest]) / 1e7:.2f} s while sampled"]
    whole = collections.Counter(" <- ".join(n[:12]) for _, n in stacks[busiest])
    lines.append("\nstacks (innermost first, 12 frames), by count:")
    lines += [f"{c:4d}  {s}" for s, c in whole.most_common(8)]
    lines.append("\ntimeline of the busiest thread (consecutive samples with the same 10 inner frames collapsed):")
    prev, run = None, 0
    for _, n in stacks[busiest] + [(0, None)]:
        key = " <- ".join(n[:10]) if n is not None else None
        if key == prev:
            run += 1
            continue
        if prev is not None:
            lines.append(f"  x{run:<4d} {prev}")
        prev, run = key, 1
    lines.append("\nlast stacks of every thread (innermost first, 16 frames):")
    for tid, samples in stacks.items():
        if samples and samples[-1][1]:
            lines.append(f"  thread {tid}: " + " <- ".join(samples[-1][1][:64 if tid == busiest else 16]))
    incl = collections.Counter()
    for _, n in stacks[busiest]:
        incl.update(set(n))
    lines.append("\nfunctions on the stack (inclusive), by count:")
    lines += [f"{c:4d}  {s}" for s, c in incl.most_common(40)]
    text = "\n".join(lines)
    print(text)
    if args.out:
        open(args.out, "w").write(text + "\n")


if __name__ == "__main__":
    main()

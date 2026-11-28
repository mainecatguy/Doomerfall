"""Names the faulting function of a UZDoom CrashReport.zip, offline, from the build's .pdb (work/notes/20261128-113243.md).

Usage: crash_symbol.py --exe PATH CrashReport.zip
PATH is the uzdoom.exe that crashed (its .pdb next to it). Reads report.txt for the fault address and the exe's load
address, and prints the function and source line. Then scans the faulting thread's saved stack in minidump.mdmp for
addresses inside uzdoom.exe and names them: a heuristic call chain (it can include stale values), innermost first.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import os
import re
import struct
import zipfile

dbg = ctypes.WinDLL(os.path.join(os.environ["SystemRoot"], "System32", "dbghelp.dll"))


class SYMBOL_INFOW(ctypes.Structure):
    _fields_ = [("SizeOfStruct", wt.ULONG), ("TypeIndex", wt.ULONG), ("Reserved", ctypes.c_uint64 * 2), ("Index", wt.ULONG),
                ("Size", wt.ULONG), ("ModBase", ctypes.c_uint64), ("Flags", wt.ULONG), ("Value", ctypes.c_uint64),
                ("Address", ctypes.c_uint64), ("Register", wt.ULONG), ("Scope", wt.ULONG), ("Tag", wt.ULONG),
                ("NameLen", wt.ULONG), ("MaxNameLen", wt.ULONG), ("Name", wt.WCHAR * 512)]


class LINE64(ctypes.Structure):
    _fields_ = [("SizeOfStruct", wt.DWORD), ("Key", ctypes.c_void_p), ("LineNumber", wt.DWORD), ("FileName", ctypes.c_char_p),
                ("Address", ctypes.c_uint64)]


dbg.SymInitializeW.argtypes = [wt.HANDLE, wt.LPCWSTR, wt.BOOL]
dbg.SymLoadModuleExW.argtypes = [wt.HANDLE, wt.HANDLE, wt.LPCWSTR, wt.LPCWSTR, ctypes.c_uint64, wt.DWORD, ctypes.c_void_p, wt.DWORD]
dbg.SymLoadModuleExW.restype = ctypes.c_uint64
dbg.SymFromAddrW.argtypes = [wt.HANDLE, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(SYMBOL_INFOW)]
dbg.SymGetLineFromAddr64.argtypes = [wt.HANDLE, ctypes.c_uint64, ctypes.POINTER(wt.DWORD), ctypes.POINTER(LINE64)]


def name(h, addr):
    info = SYMBOL_INFOW(SizeOfStruct=88, MaxNameLen=511)
    disp = ctypes.c_uint64()
    if not dbg.SymFromAddrW(h, addr, ctypes.byref(disp), ctypes.byref(info)):
        return None
    line, d32 = LINE64(SizeOfStruct=ctypes.sizeof(LINE64)), wt.DWORD()
    where = ""
    if dbg.SymGetLineFromAddr64(h, addr, ctypes.byref(d32), ctypes.byref(line)):
        where = f" ({os.path.basename(line.FileName.decode(errors='replace'))}:{line.LineNumber})"
    return f"{info.Name}+0x{disp.value:x}{where}"


def stack_memory(dump, rsp):
    """The memory range of the minidump that holds rsp (MINIDUMP_MEMORY_LIST, stream 5)."""
    sig, ver, nstreams, rva = struct.unpack_from("<IIII", dump, 0)
    for i in range(nstreams):
        stype, size, srva = struct.unpack_from("<III", dump, rva + 12 * i)
        if stype == 5:
            count = struct.unpack_from("<I", dump, srva)[0]
            for j in range(count):
                start, dsize, drva = struct.unpack_from("<QII", dump, srva + 4 + 16 * j)
                if start <= rsp < start + dsize:
                    return dump[drva + (rsp - start):drva + dsize]
    return b""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--frames", type=int, default=40)
    ap.add_argument("zip")
    args = ap.parse_args()
    z = zipfile.ZipFile(args.zip)
    report = z.read("report.txt").decode(errors="replace")
    rip = int(re.search(r"RIP=([0-9a-fA-F]+)", report).group(1), 16)
    rsp = int(re.search(r"RSP=([0-9a-fA-F]+)", report).group(1), 16)
    base, end = (int(v, 16) for v in re.search(r"([0-9a-fA-F]{16}) - ([0-9a-fA-F]{16}) \*?uzdoom\.exe", report).groups())
    print(report.splitlines()[0])
    h = wt.HANDLE(0x1234)
    dbg.SymSetOptions(0x2 | 0x10)
    dbg.SymInitializeW(h, os.path.dirname(os.path.abspath(args.exe)), False)
    dbg.SymLoadModuleExW(h, None, os.path.abspath(args.exe), None, base, end - base + 1, None, 0)
    print(f"fault at uzdoom.exe+0x{rip - base:x}: {name(h, rip)}")
    mem = stack_memory(z.read("minidump.mdmp"), rsp)
    print(f"\nreturn-address candidates on the faulting thread's stack ({len(mem)} bytes saved), innermost first:")
    shown = 0
    for off in range(0, len(mem) - 7, 8):
        v = struct.unpack_from("<Q", mem, off)[0]
        if base <= v <= end:
            n = name(h, v)
            if n:
                print(f"  rsp+0x{off:x}  {n}")
                shown += 1
                if shown >= args.frames:
                    break


if __name__ == "__main__":
    main()

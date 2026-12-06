"""Compiled ACS for Schism 0.97D's Lifeshield Sphere library (Acs/LFSHITEM).

Schism ships Acs/LFSHITEM as ACS source text instead of compiled bytecode, so UZDoom prints
"acs/lfshitem: invalid ACS module" on every map load and the Lifeshield Sphere never works: its Use state's
CallACS("Lifeshield Sphere - Activation check") finds no script and returns 0, so the sphere always says
"There is not enough armor to use the sphere."

patch_mods.py puts the module below in its place: the same two named scripts, assembled by hand into an ACSE
module (the format ACC writes), because ACC is not part of Doomerfall's tools. Source (Schism's, unchanged):

    Script "Lifeshield Sphere - Main" (int cons_rate, int cons_amount)
    {
      If(cons_rate <= 0) cons_rate = 1;
      If(cons_amount <= 0) cons_amount = 1;
      Do { Delay(cons_rate); TakeInventory("BasicArmor", cons_amount); }
      While(CheckInventory("BasicArmor") >= cons_amount);
      TakeInventory("PowerLifeshield", 1);
    }
    Script "Lifeshield Sphere - Activation check" (int cons_amount)
    {
      If(cons_amount <= 0) cons_amount = 1;
      SetResultValue(CheckInventory("BasicArmor"));
    }
"""
import hashlib
import struct

# p-code numbers (UZDoom src/playsim/p_acs.cpp, enum of PCD_*)
TERMINATE, PUSHNUMBER, LE, GE, ASSIGNSCRIPTVAR, PUSHSCRIPTVAR = 1, 3, 23, 24, 25, 28
IFGOTO, DELAY, IFNOTGOTO, TAKEINVENTORY, CHECKINVENTORY, TAGSTRING, SETRESULTVALUE = 53, 55, 79, 145, 147, 225, 257

NAMES = ["Lifeshield Sphere - Main", "Lifeshield Sphere - Activation check"]
STRINGS = ["BasicArmor", "PowerLifeshield"]
ARMOR, POWER = 0, 1


def matches(source):
    """True when this is Schism's uncompiled LFSHITEM source, which build() replaces."""
    text = source.decode("latin-1")
    return source.lstrip().startswith(b"#library") and all('Script "%s"' % n in text for n in NAMES)


class _Asm:
    def __init__(self, base):
        self.code, self.base, self.labels, self.fixups = [], base, {}, []

    def op(self, *words):
        self.code += words

    def jump(self, pcode, label):
        self.code.append(pcode); self.fixups.append((len(self.code), label)); self.code.append(0)

    def label(self, name):
        self.labels[name] = self.base + 4 * len(self.code)

    def here(self):
        return self.base + 4 * len(self.code)

    def clamp_min1(self, var, label):  # If(var <= 0) var = 1;
        self.op(PUSHSCRIPTVAR, var, PUSHNUMBER, 0, LE)
        self.jump(IFNOTGOTO, label)
        self.op(PUSHNUMBER, 1, ASSIGNSCRIPTVAR, var)
        self.label(label)

    def string(self, s):
        self.op(PUSHNUMBER, s, TAGSTRING)

    def finish(self):
        for at, label in self.fixups:
            self.code[at] = self.labels[label]
        return struct.pack("<%di" % len(self.code), *self.code)


def build():
    """The compiled ACSE module, as bytes."""
    a = _Asm(8)
    main = a.here()  # locals: 0 cons_rate, 1 cons_amount
    a.clamp_min1(0, "m1")
    a.clamp_min1(1, "m2")
    a.label("loop")
    a.op(PUSHSCRIPTVAR, 0, DELAY)
    a.string(ARMOR); a.op(PUSHSCRIPTVAR, 1, TAKEINVENTORY)
    a.string(ARMOR); a.op(CHECKINVENTORY, PUSHSCRIPTVAR, 1, GE)
    a.jump(IFGOTO, "loop")
    a.string(POWER); a.op(PUSHNUMBER, 1, TAKEINVENTORY, TERMINATE)
    check = a.here()  # locals: 0 cons_amount
    a.clamp_min1(0, "c1")
    a.string(ARMOR); a.op(CHECKINVENTORY, SETRESULTVALUE, TERMINATE)
    code = a.finish()

    def chunk(cid, data):
        return cid + struct.pack("<I", len(data)) + data

    def table(strings, head):
        blob, offs = b"", []
        start = len(head) + 4 * len(strings)
        for s in strings:
            offs.append(start + len(blob)); blob += s.encode("latin-1") + b"\0"
        data = head + struct.pack("<%dI" % len(offs), *offs) + blob
        return data + b"\0" * (-len(data) % 4)

    # SPTR (ACSE): int16 number, uint16 type (0 = closed), uint32 address, uint32 arg count. Named scripts are
    # numbered -1, -2, ... in SNAM order.
    sptr = struct.pack("<hHII", -1, 0, main, 2) + struct.pack("<hHII", -2, 0, check, 1)
    chunks = (chunk(b"SPTR", sptr)
              + chunk(b"SNAM", table(NAMES, struct.pack("<I", len(NAMES))))
              + chunk(b"STRL", table(STRINGS, struct.pack("<III", 0, len(STRINGS), 0))))
    return b"ACSE" + struct.pack("<I", 8 + len(code)) + code + chunks


if __name__ == "__main__":
    data = build()
    print(len(data), "bytes, md5", hashlib.md5(data).hexdigest())

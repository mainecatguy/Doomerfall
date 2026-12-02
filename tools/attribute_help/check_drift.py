"""Fails when the character sheet's attribute help no longer matches the rules. No game build and no game data.

Compiles the real DoomerfallAttributeHelp.cs against small stubs (stubs.cs) with the C# compiler Windows ships, prints
its lines for every attribute value, and compares them with numbers worked out from the rule sources themselves
(DoomerfallRules.zs, dd_bridge.cpp DD_BridgeWillpowerDamage, DoomerfallEndurance.MaxHealth). Each attribute lists the
phrases its text must contain, filled in from the rules; any digit left over after removing them also fails, so a new
number in the help needs a phrase here. It checks numbers, not wording about which weapons or deaths a rule covers.

    python tools/attribute_help/check_drift.py              check this tree
    python tools/attribute_help/check_drift.py --self-test  also show that deliberately wrong numbers fail
"""
import os
import re
import subprocess
import sys
import tempfile
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCES = {
    "help": "daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallAttributeHelp.cs",
    "rules": "mods/doomerfall/src/zscript/DoomerfallRules.zs",
    "bridge": "UZDoom/src/dd_bridge.cpp",
    "endurance": "daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallEndurance.cs",
}
CSC = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Microsoft.NET" / "Framework64" / "v4.0.30319" / "csc.exe"
STATS = ("Strength", "Intelligence", "Willpower", "Agility", "Endurance", "Personality", "Speed", "Luck")
LEVELS = (1, 5, 30)
VALUES = range(0, 131)


def need(pattern, text, what):
    m = re.search(pattern, text, re.S)
    if not m:
        raise LookupError(f"cannot find {what}; the rule moved or changed shape, so update check_drift.py")
    return m


# ---- The rules, read from their sources ----

def split_top(s, sep):
    depth, parts, last = 0, [], 0
    for i, c in enumerate(s):
        depth += (c == "(") - (c == ")")
        if c == sep and depth == 0:
            parts.append(s[last:i])
            last = i + 1
    return parts + [s[last:]]


def translate(expr):
    """A one-line ZScript expression (arithmetic, calls, &&, ?:) as Python."""
    out, i, groups = "", 0, []
    while i < len(expr):
        if expr[i] == "(":
            depth, j = 1, i + 1
            while depth:
                depth += (expr[j] == "(") - (expr[j] == ")")
                j += 1
            groups.append(",".join(translate(p) for p in split_top(expr[i + 1:j - 1], ",")))
            out += f"@{len(groups) - 1}@"
            i = j
        else:
            out += expr[i]
            i += 1
    out = out.replace("&&", " and ")
    if "?" in out:
        cond, rest = out.split("?", 1)
        yes, no = rest.split(":", 1)
        out = f"(({yes}) if ({cond}) else ({no}))"
    return re.sub(r"@(\d+)@", lambda m: "(" + groups[int(m[1])] + ")", out).strip()


def zs_function(zs, name, env):
    m = need(r"clearscope static \w+ " + name + r"\(([^)]*)\)\s*\{(.*?)\}", zs, name)
    params = [p.split()[-1] for p in m[1].split(",")]
    code = [f"def {name}({', '.join(params)}):"]
    for statement in filter(None, (s.strip() for s in re.sub(r"//[^\n]*", "", m[2]).split(";"))):
        guard = re.fullmatch(r"if \((.*)\) return (.*)", statement, re.S)
        if guard:
            code.append(f"    if {translate(guard[1])}: return {translate(guard[2])}")
        elif statement.startswith("return "):
            code.append(f"    return {translate(statement[7:])}")
        else:
            target, value = statement.split("=", 1)
            code.append(f"    {target.strip()} = {translate(value.strip())}")
    exec("\n".join(code), env)
    return env[name]


class Rules:
    def __init__(self, texts):
        zs = texts["rules"]
        env = {"clamp": lambda v, lo, hi: max(lo, min(v, hi))}
        for name, value in re.findall(r"const (\w+) = ([\d.]+);", zs):
            env[name] = float(value) if "." in value else int(value)
        for name in ("StrengthMeleeBp", "StrengthGunBp", "AgilityGunBp", "SpeedFactor", "AgilityHandlingBonus",
                     "LuckCritChance", "LuckAmmoDrop", "EnchantAttrFactor"):
            setattr(self, name, zs_function(zs, name, env))
        self.crit_factor = env["LuckCritFactor"]
        self.cap = int(need(r"static int Stat\(int stat\).*?min\(v, (\d+)\)", zs, "DoomerfallRules.Stat's cap")[1])
        w = need(r"int DD_BridgeWillpowerDamage\(.*?int64_t\(damage\) \* \((\d+) - std::min\(will, (\d+)\)\) \+ carry;"
                 r"\s*const int result = int\(units / (\d+)\);", texts["bridge"], "the Willpower formula")
        self.will_top, self.will_cap, self.will_div = int(w[1]), int(w[2]), int(w[3])
        m = need(r"(public static int MaxHealth\(int level, int endurance\)\s*\{\s*return \(int\)Math\.Round\("
                 r"(.*?), MidpointRounding\.AwayFromZero\);\s*\})", texts["endurance"], "DoomerfallEndurance.MaxHealth")
        self.max_health_cs, expr = m[1], m[2]
        self.health = eval("lambda level, endurance: " + expr.replace("Math.Max", "max"))

    def luck_drop_chance(self, luck):
        lo, hi = 0.0, 1.0  # LuckAmmoDrop(luck, roll) holds for rolls below the chance
        for _ in range(50):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.LuckAmmoDrop(luck, mid) else (lo, mid)
        return round(lo, 9)


# ---- What the help must say ----

def num(x):
    d = Decimal(repr(round(float(x), 9))).quantize(Decimal("0.01"), ROUND_HALF_UP)
    s = format(d, "f").rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def signed(x):
    s = num(x)
    return s if s == "0" or s.startswith("-") else "+" + s


def expected(r, stat, live, level):
    """The phrases the attribute's text must contain. A word such as "double" is emitted only while the rule gives it."""
    v = max(0, min(live, r.cap))
    yours = f"Yours ({live}): "
    over = f"Above {r.cap} counts as {r.cap}."

    def normal(value):
        return "normal at 50" if abs(value) < 1e-9 else f"{signed(value)}% at 50"

    if stat == "Strength":
        melee = lambda x: r.StrengthMeleeBp(x) / 100
        gun = lambda x: r.StrengthGunBp(x) / 100
        double = "double at 100" if melee(100) == 100 else f"{signed(melee(100))}% at 100"
        return [f"by {num(melee(1))}% per point,", double,
                f"{signed(gun(0))}% at 0, {normal(gun(50))}, {signed(gun(100))}% at 100.", over,
                f"{yours}{signed(melee(v))}% melee, {signed(gun(v))}% those guns."]
    if stat in ("Intelligence", "Personality"):
        e = r.EnchantAttrFactor
        return [f"x{num(e(0))} at 0, x{num(e(50))} at 50, x{num(e(100))} at 100,", over,
                "(shown at base value)", f"{yours}x{num(e(v))} enchantment damage."]
    if stat == "Willpower":
        f = lambda x: (r.will_top - min(x, r.will_cap)) / r.will_div
        return [f"damage x ({r.will_top} - Willpower) / {r.will_div},", f"x{num(f(0))} at 0, x{num(f(50))} at 50,",
                f"x{num(f(100))} at 100.", f"Above {r.will_cap} counts as {r.will_cap}.",
                f"Yours ({live}): {signed((f(max(0, live)) - 1) * 100)}% damage taken."]
    if stat == "Agility":
        gun = lambda x, rp: r.AgilityGunBp(x, rp) / 100
        handling = lambda x: r.AgilityHandlingBonus(x) * 100
        twice = "twice" if all(gun(x, True) == 2 * gun(x, False) for x in range(101)) else "(not twice any more)"
        return [f"{signed(gun(0, False))}% at 0, {normal(gun(50, False))}, {signed(gun(100, False))}% at 100.",
                f"get that {twice}: {signed(gun(0, True))}% to {signed(gun(100, True))}%.",
                f"up to {num(handling(100))}% faster at 100.", over,
                f"{yours}{signed(gun(v, False))}% guns, {signed(gun(v, True))}% rifles/pistols,",
                f"{signed(handling(v))}% reload and switch speed."]
    if stat == "Endurance":
        base = r.health(1, 0)
        divisor = 100 * 100 / (r.health(101, 100) - r.health(1, 100))  # 100 levels at Endurance 100
        return [f"{num(base)} + Endurance + (level - 1) x Endurance / {num(divisor)}.",
                # rounded away from zero, as the game does
                f"{yours}{int(r.health(level, live) + 0.5)} max HP at level {level}."]
    if stat == "Speed":
        f = r.SpeedFactor
        return [f"speed x ({num(f(0))} + Speed / {num(1 / (f(1) - f(0)))}).",
                f"x{num(f(0))} at 0, x{num(f(50))} at 50, x{num(f(100))} at 100.", over,
                f"{yours}{signed((f(v) - 1) * 100)}% move speed."]
    drop = lambda x: r.luck_drop_chance(x) * 100
    crit = lambda x: r.LuckCritChance(x) * 100
    start = max(x for x in range(101) if crit(x) == 0)
    return [f"a Luck / {num(1 / drop(1))} % chance", f"Above {start}, your hits",
            f"super crit for {r.crit_factor}x damage: a {num(crit(start + 1))}% chance",
            f"per point above {start}, {num(crit(100))}% at 100.", over,
            f"{yours}{num(drop(v))}% ammo drop, {num(crit(v))}% super crit."]


# ---- What the help says ----

def help_lines(texts, rules, work):
    work = Path(work)
    (work / "Help.cs").write_text(texts["help"], encoding="utf-8")
    stubs = (HERE / "stubs.cs").read_text(encoding="utf-8").replace("/*MaxHealth*/", rules.max_health_cs)
    stubs = stubs.replace("/*VALUES*/", str(VALUES.stop - 1)).replace("/*LEVELS*/", ", ".join(map(str, LEVELS)))
    (work / "Stubs.cs").write_text(stubs, encoding="utf-8")
    built = subprocess.run([str(CSC), "-nologo", "-out:help.exe", "Help.cs", "Stubs.cs"], cwd=work,
                           capture_output=True, text=True)
    if built.returncode:
        raise RuntimeError("the help no longer compiles against stubs.cs:\n" + built.stdout + built.stderr)
    out = subprocess.run([str(work / "help.exe")], capture_output=True, text=True, check=True).stdout
    for row in out.splitlines():
        stat, live, level, text = row.split("\t")
        yield stat, int(live), int(level), text


def check(texts):
    """The mismatches, one line per attribute at most. Empty means the help matches the rules."""
    try:
        rules = Rules(texts)
        failures, seen = {}, set()
        with tempfile.TemporaryDirectory() as work:
            for stat, live, level, text in help_lines(texts, rules, work):
                seen.add(stat)
                if stat in failures:
                    continue
                left = text
                missing = []
                for phrase in expected(rules, stat, live, level):
                    if phrase in left:
                        left = left.replace(phrase, " ", 1)
                    else:
                        missing.append(phrase)
                if missing or re.search(r"\d", left):
                    why = f"missing {missing}" if missing else "has a number the rules do not account for"
                    failures[stat] = f"{stat} at {live}, level {level}: {why}\n    help: {text}"
        if seen != set(STATS):
            failures["all"] = f"expected help for {STATS}, got {sorted(seen)}"
        return list(failures.values())
    except (LookupError, RuntimeError) as e:
        return [str(e)]


def read_sources():
    return {k: (REPO / p).read_text(encoding="utf-8-sig").replace("\r\n", "\n") for k, p in SOURCES.items()}


# Deliberately wrong numbers, each changed only in memory: (source, old, new).
WRONG = (
    ("help", "double at 100. Shotguns", "triple at 100. Shotguns"),
    ("help", "-20% at 0, normal at 50, +20% at 100.", "-20% at 0, normal at 50, +25% at 100."),
    ("help", "Signed(0.4 * v - 20)", "Signed(0.5 * v - 25)"),
    ("help", "may drop ammo: a Luck / 2 % chance", "may drop ammo: a Luck / 3 % chance"),
    ("rules", "clamp(v, 0, 100) * 40 - 2000", "clamp(v, 0, 100) * 50 - 2500"),
    ("rules", "const LuckCritFactor = 5;", "const LuckCritFactor = 4;"),
    ("rules", "const AgilityMaxHandling = 0.40;", "const AgilityMaxHandling = 0.30;"),
    ("rules", "0.75 + v / 200.0", "0.5 + v / 100.0"),
    ("rules", "v <= 50 ? 0.75 + v * 0.005", "v <= 50 ? 0.5 + v * 0.01"),
    ("bridge", "(300 - std::min(will, 100))", "(350 - std::min(will, 100))"),
    ("endurance", "endurance / 15.0", "endurance / 10.0"),
)


def main():
    texts = read_sources()
    failures = check(texts)
    for f in failures:
        print("DRIFT:", f)
    ok = not failures
    if ok and "--self-test" in sys.argv:
        for source, old, new in WRONG:
            if texts[source].count(old) < 1:
                print(f"self-test: '{old}' is not in {source}")
                ok = False
                continue
            caught = check(dict(texts, **{source: texts[source].replace(old, new, 1)}))
            print(f"{'caught' if caught else 'MISSED'}: {source}: {old!r} -> {new!r}")
            if caught:
                print("    " + caught[0].splitlines()[0][:200])
            ok = ok and bool(caught)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

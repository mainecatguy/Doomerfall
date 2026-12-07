"""Fails when the attribute descriptions no longer match the rules. No game build and no game data.

The descriptions (DoomerfallAttributeText.cs, shown on character creation's bonus points screen and the character
sheet's attribute popup) are fixed wording by the owner. This reads them from that file and checks their numbers against
numbers worked out from the rule sources themselves (DoomerfallRules.zs, dd_bridge.cpp DD_BridgeWillpowerDamage,
DoomerfallEndurance.MaxHealth, DoomerfallHauling.cs). Each attribute lists the phrases its text must contain, filled in
from the rules; any digit left over after removing them also fails, so a new number in the text needs a phrase here.
It checks numbers, not wording about which weapons or deaths a rule covers. It can't check "might do more...".

    python tools/attribute_help/check_drift.py              check this tree
    python tools/attribute_help/check_drift.py --self-test  also show that deliberately wrong numbers fail
"""
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCES = {
    "help": "daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallAttributeText.cs",
    "hauling": "daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallHauling.cs",
    "rules": "mods/doomerfall/src/zscript/DoomerfallRules.zs",
    "bridge": "UZDoom/src/dd_bridge.cpp",
    "endurance": "daggerfall-unity-master/Assets/Scripts/Doomerfall/DoomerfallEndurance.cs",
}
STATS = ("Strength", "Intelligence", "Willpower", "Agility", "Endurance", "Personality", "Speed", "Luck")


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
        expr = m[2]
        h = texts["hauling"]
        self.kg_per_strength = float(need(r"KgPerStrength = ([\d.]+);", h, "DoomerfallHauling.KgPerStrength")[1])
        self.will_span = float(need(r"WillpowerSpan = ([\d.]+);", h, "DoomerfallHauling.WillpowerSpan")[1])
        self.health = eval("lambda level, endurance: " + expr.replace("Math.Max", "max"))

    def luck_drop_chance(self, luck):
        lo, hi = 0.0, 1.0  # LuckAmmoDrop(luck, roll) holds for rolls below the chance
        for _ in range(50):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.LuckAmmoDrop(luck, mid) else (lo, mid)
        return round(lo, 9)


# ---- What the text must say ----

def num(x):
    d = Decimal(repr(round(float(x), 9))).quantize(Decimal("0.01"), ROUND_HALF_UP)
    s = format(d, "f").rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def signed(x):
    s = num(x)
    return s if s == "0" or s.startswith("-") else "+" + s


def less(factor):
    return f"{num((1 - factor) * 100)}% less"


def more(factor):
    return f"{num((factor - 1) * 100)}% more"


def expected(r, stat):
    """The phrases the attribute's text must contain, from the rules."""
    if stat == "Strength":
        melee = lambda x: r.StrengthMeleeBp(x) / 100
        gun = lambda x: r.StrengthGunBp(x) / 100
        return [f"(+{num(melee(0))}% to +{num(melee(100))}%)", f"({signed(gun(0))}% to {signed(gun(100))}%)",
                f"{num(r.kg_per_strength)} kg per point"]
    if stat in ("Intelligence", "Personality"):
        e = r.EnchantAttrFactor
        if stat == "Intelligence":
            normal = "normal (at 50)" if abs(e(50) - 1) < 1e-9 else "(not normal at 50 any more)"
            return [f"from {less(e(0))} (at 0) to {normal} to {more(e(100))} damage (at 100)"]
        return [f"from {less(e(0))} to {more(e(100))} damage"]
    if stat == "Willpower":
        f = lambda x: (r.will_top - min(x, r.will_cap)) / r.will_div
        span = num(r.will_span * 100)
        return [f"take {more(f(0))} (at 0) to {less(f(100))} damage (at {r.will_cap})",
                f"carry from {span}% less to {span}% more"]
    if stat == "Agility":
        gun = lambda x, rp: r.AgilityGunBp(x, rp) / 100
        handling = lambda x: r.AgilityHandlingBonus(x) * 100
        twice = "doubled" if all(gun(x, True) == 2 * gun(x, False) for x in range(101)) else "(not doubled any more)"
        return [f"from {num(-gun(0, False))}% less to {num(gun(100, False))}% more damage, {twice}",
                f"up to {num(handling(100))}% at 100"]
    if stat == "Endurance":
        per_point = (r.health(1, 100) - r.health(1, 0)) / 100
        divisor = 100 * 100 / (r.health(101, 100) - r.health(1, 100))  # 100 levels at Endurance 100
        return [f"HP by {num(per_point)}", f"{num(per_point)} more for every {num(divisor)} levels"]
    if stat == "Speed":
        f = r.SpeedFactor
        return [f"from {num((1 - f(0)) * 100)}% slower to {num((f(100) - 1) * 100)}% faster"]
    drop = lambda x: r.luck_drop_chance(x) * 100
    crit = lambda x: r.LuckCritChance(x) * 100
    start = max(x for x in range(101) if crit(x) == 0)
    return [f"up to {num(drop(100))}% chance", f"over {start} give a {num(crit(start + 1))}% chance of {r.crit_factor}x"]


# ---- What the text says ----

def descriptions(texts):
    found = dict(re.findall(r'case DFCareer\.Stats\.(\w+): return "([^"]*)";', texts["help"]))
    if set(found) != set(STATS):
        raise LookupError(f"expected descriptions for {STATS}, got {sorted(found)}")
    return found


def check(texts):
    """The mismatches, one line per attribute at most. Empty means the text matches the rules."""
    try:
        rules = Rules(texts)
        failures = []
        for stat, text in descriptions(texts).items():
            left = text
            missing = []
            for phrase in expected(rules, stat):
                if phrase in left:
                    left = left.replace(phrase, " ", 1)
                else:
                    missing.append(phrase)
            if missing or re.search(r"\d", left):
                why = f"missing {missing}" if missing else "has a number the rules do not account for"
                failures.append(f"{stat}: {why}\n    text: {text}")
        return failures
    except (LookupError, RuntimeError) as e:
        return [str(e)]


def read_sources():
    return {k: (REPO / p).read_text(encoding="utf-8-sig").replace("\r\n", "\n") for k, p in SOURCES.items()}


# Deliberately wrong numbers, each changed only in memory: (source, old, new).
WRONG = (
    ("help", "melee damage (+0% to +100%)", "melee damage (+0% to +150%)"),
    ("help", "(-20% to +20%)", "(-25% to +25%)"),
    ("help", "carry 2 kg per point", "carry 3 kg per point"),
    ("hauling", "KgPerStrength = 2.0", "KgPerStrength = 1.5"),
    ("hauling", "WillpowerSpan = 0.2", "WillpowerSpan = 0.3"),
    ("help", "carry from 20% less to 20% more", "carry from 10% less to 10% more"),
    ("help", "Luck gives up to 50% chance", "Luck gives up to 60% chance"),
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

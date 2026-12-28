"""Every index, conversion and division check a release build needs is a C
statement of its own, printed when it is due: the bounds check pass counts on
it for all that follows (implementation.md §3.15). A check inside the text of
a larger expression runs only where that text ends up, after statements that
needed it.

This reads src/codegen*.h for the places that write the name of such a check
into C, and reports each that does not give the text straight to what prints
it: as an argument of Check, Checked or NewV, or to L() as the start of the
line or right after the condition of an `if`. What IndexCheck returns has to
go straight to Check or Checked, but for the check that a `for` repeats with
its path (IndexLoc, `again ? IndexCheck(...)`). It goes by how the source is
written, so a detour through a variable is reported too.

It does not look into IndexCheck, DivX and FixedDivX, which return the text of
a check or, the last two, the C variable of a checked result: operand_order.py
and the fixtures test what comes of those, and the order of all checks."""
import glob
import os
import re
import sys

from emit_order import functions

NAMES = r"(?:GS_IDX\w*|gs_(?:idx|div)fail|gs_divovf|gs_(?:div|mod)_\w*|gs_vidx\w*|gs_v(?:div|mod)l)"
KINDS = (("LINE_CHECK", rf"(?:\(void\))?{NAMES}\("),     # A check first in it.
         ("IF_CHECK", rf".*\) {NAMES}\($"),             # One after a condition.
         ("TEXT_CHECK", rf".*{NAMES}"),
         ("IF", r"if \("))
PRINTERS = {"Check", "Checked", "NewV"}
TRUSTED = {"IndexCheck", "DivX", "FixedDivX"}
TOKEN = re.compile(r"""//[^\n]*|/\*.*?\*/|'(?:[^'\\\n]|\\.)*'|"((?:[^"\\\n]|\\.)*)\"""", re.S)


def mark(text):
    """text with its comments gone and its literals emptied, those of KINDS
    replaced by the name of their kind."""
    def token(m):
        if m.group(1) is None:
            return "\n" * m.group().count("\n") or '""'
        return next((k for k, r in KINDS if re.match(r, m.group(1))), '""')
    return TOKEN.sub(token, text)


def calls_around(s, at):
    """The calls that position at of s is an argument of: by name, where the
    arguments of each start."""
    calls, depth = {}, 0
    for i in range(at - 1, -1, -1):
        if s[i] in ";{}" and not depth:
            break
        if s[i] == ")":
            depth += 1
        elif s[i] == "(" and depth:
            depth -= 1
        elif s[i] == "(":
            for name in re.findall(r"(\w+)\s*$", s[:i]):
                calls.setdefault(name, i + 1)
    return calls


def printed(member, body, m):
    """Whether what m finds in the body of member goes to what prints it."""
    calls = calls_around(body, m.start())
    if PRINTERS & set(calls):
        return True
    if m.group() not in ("LINE_CHECK", "IF_CHECK"):
        return member == "IndexLoc" and body.endswith("again ? ", 0, m.start())
    before = body[calls["L"]:m.start()].strip() if "L" in calls else "no line"
    return not before if m.group() == "LINE_CHECK" else before.startswith("IF")


def check_statements(src):
    """Raises RuntimeError naming each place that makes a check and does not
    give it to what prints it; returns how many places make one."""
    seen, trusted, bad = 0, set(), []
    for f in sorted(glob.glob(os.path.join(src, "codegen*.h"))):
        with open(f, encoding="utf-8") as h:
            text = mark(h.read())
        found = 0
        for name, body, _ in functions(text):
            for m in re.finditer(r"\b(?:(?:LINE|IF|TEXT)_CHECK\b|IndexCheck\s*\()", body):
                made = m.group().endswith("_CHECK")
                found += made
                seen += 1
                if made and name in TRUSTED:
                    trusted.add(name)
                elif not printed(name, body, m):
                    bad.append(f"{os.path.basename(f)}: {name}")
        if found != len(re.findall(r"\b(?:LINE|IF|TEXT)_CHECK\b", text)):
            bad.append(f"{os.path.basename(f)}: a check outside the members this can read")
    bad += [f"{name} makes no check: is this list out of date?" for name in TRUSTED - trusted]
    if bad:
        raise RuntimeError("a check that is not given straight to what prints it:\n" +
                           "\n".join(bad))
    return seen


if __name__ == "__main__":
    try:
        n = check_statements(sys.argv[1] if len(sys.argv) > 1 else
                             os.path.join(os.path.dirname(__file__), "..", "src"))
        print(f"ok: {n} places make a check, each given straight to what prints it")
    except RuntimeError as e:
        print(e)
        sys.exit(1)

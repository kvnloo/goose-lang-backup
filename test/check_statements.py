"""Every index, conversion and division check a release build needs is a C
statement of its own, printed where the program's order makes it due:
everything after it may rely on it, as the bounds check pass does
(implementation.md §3.15). A check left in the text of a larger expression
would run only where that expression ends up, after statements that needed it.

This reads generated C and reports each such check that is neither a
statement -- the check alone, or the assignment of its result to a variable
of the generator's -- nor GS_IDX_AGAIN after a statement that is the same
check, which a `for` repeats with the path to its sequence (§6.5). It sees
where a check is, not whether one is missing or comes in the right order:
operand_order.py runs programs for that. Slice, capacity and relative
reference checks are `if (...) gs_abort(...)` statements and are not looked
at, nor is what a debug build adds.

    python test/check_statements.py file.c..."""
import re
import sys

# The checks, in scalar code and in a `simd for`'s lanes.
CHECK = re.compile(r"\b(GS_IDX|GS_IDX_AGAIN|gs_idxfail|gs_divfail|gs_divovf|"
                   r"gs_(?:div|mod)_[iu]\d+|gs_vidx(?:lin(?:_m)?)?|gs_v(?:div|mod)l)\(")
DIVISION = re.compile(r"gs_(?:div|mod)_[iu]\d+\(")
# Where the program's functions start, after the runtime, which defines the
# checks.
CODE = "/* ---- code ---- */"
# An assignment to one of the generator's variables: declared here, or at the
# top of the function (CodeGen::HoistAggregateDecls).
RESULT = re.compile(r"(?:(?:\w+|GS_V\(\w+, \w+\)) )?t\d+ = ")
# A division by a hoisted divisor, by its magic number where it has one, and
# one whose division by the divisor itself ran before that was known.
MAGIC = re.compile(r"\(\w+\)\(\w+ != GS_DIVU_NONE \? ")
EARLY = re.compile(r"!= GS_DIVU_NONE \? .* : t\d+\)")


def closing(text, start):
    """The index after the bracket that closes the first one from start on."""
    depth = 0
    for i in range(text.index("(", start), len(text)):
        depth += (text[i] == "(") - (text[i] == ")")
        if depth == 0:
            return i + 1
    raise ValueError(f"unbalanced brackets in {text}")


def split(text, sep):
    """text cut at each `sep` outside brackets."""
    out, depth, at, i = [], 0, 0, 0
    while i < len(text):
        depth += (text[i] == "(") - (text[i] == ")")
        if depth == 0 and text.startswith(sep, i):
            out.append(text[at:i])
            i = at = i + len(sep)
        else:
            i += 1
    return out + [text[at:]]


def inside(text):
    """What is between the brackets text starts and ends with, else None."""
    whole = text.startswith("(") and closing(text, 0) == len(text)
    return text[1:-1] if whole else None


def args(text, name):
    """The text of the arguments where text is one call of `name` (a regular
    expression that ends in its bracket), else None."""
    m = re.match(name, text)
    return text[m.end():-1] if m and closing(text, m.end() - 1) == len(text) else None


def cannot_fail(text, m):
    """Whether a check found in text is a division by a nonzero literal, which
    checks nothing in a release build."""
    if not DIVISION.match(text, m.start()):
        return False
    call = text[m.end():closing(text, m.end() - 1) - 1]
    divisor = split(call, ", ")[-3].strip("()")
    return bool(re.fullmatch(r"\d+[uUlL]*", divisor) and re.search(r"[1-9]", divisor))


def division(text):
    """The operands of a division by the divisor itself, in the GS_DIVQ that
    keeps it out of clang's vectorizer or not (CodeGen::DivQ), else None."""
    kept = args(text, r"GS_DIVQ\(")
    return args(text if kept is None else kept.split(", ", 1)[1], DIVISION.pattern)


def fails(text):
    """The rest of `(gs_divfail(...), 0)`, else None."""
    parts = split(inside(text) or "", ", ")
    return args(parts[0], r"gs_divfail\(") if parts[1:] == ["0"] else None


def magic(text):
    """The operands of a division by a hoisted divisor (CodeGen::FixedDivX):
    by its magic number, or where it has none a failure or the division
    itself, which must not have run before that is known."""
    if not MAGIC.match(text) or closing(text, text.index(")") + 1) != len(text):
        return None
    rest, slow = split(text[MAGIC.match(text).end():-1], " : ")
    alone = fails(slow)
    if alone is None and slow.startswith("(GS_HAVE_U128 ? "):
        fail, slow = split(slow[len("(GS_HAVE_U128 ? "):-1], " : ")
        if fails(fail) is None:
            return None
        rest += " " + fails(fail)
    # A name in the place of the division: it was computed earlier.
    if alone is None and re.fullmatch(r"\w+", slow):
        return None
    last = alone if alone is not None else division(slow)
    return rest + " " + (slow if last is None else last)


def bound(text):
    """The operands of the check of a bound type, which may equal the length
    (CodeGen::IndexTypeCheck), else None."""
    m = re.fullmatch(r"\(uint64_t\)\((.*)\) <= \(uint64_t\)\((.*)\) \? \((.*)\) : "
                     r"\(gs_idxfail\((.*)\), \(int64_t\)0\)", text)
    return " ".join(m.group(1, 2, 4)) if m and m.group(1) == m.group(3) else None


def statement(line):
    """What a line that is one check computes it from, else None."""
    if not line.endswith(";"):
        return None
    line = line[:-1]
    if line.startswith("if ("):     # A SIMD loop's, for all its lanes.
        end = closing(line, 3)
        fail = args(line[end + 1:], r"(?:gs_idxfail|gs_divfail|gs_divovf)\(")
        return None if fail is None else line[4:end - 1] + " " + fail
    m = RESULT.match(line)
    if not m:
        return args(line, r"\(void\)GS_IDX\(|gs_vidx\w*\(")
    value = line[m.end():]
    for form in (lambda v: args(v, r"GS_IDX\(|gs_v(?:div|mod)l\("), bound, division, magic):
        got = form(value)
        if got is not None:
            return got
    return None


def stray(line, done):
    """Whether the line has a check that is part of something else. `done`
    holds the index checks that were statements so far, and gets this one."""
    if not CHECK.search(line) and not EARLY.search(line):
        return False
    operands = statement(line)
    rest = line if operands is None else operands
    bad = operands is None and EARLY.search(line) is not None
    for m in CHECK.finditer(rest):
        again = m.group(1) == "GS_IDX_AGAIN" and \
            rest[m.end():closing(rest, m.end() - 1) - 1] in done
        bad = bad or not again and not cannot_fail(rest, m)
    if line.startswith("(void)GS_IDX("):
        done.add(line[len("(void)GS_IDX("):-2])
    return bad


def stray_checks(text):
    """The lines of generated C with a check that is part of something else."""
    start = text.find(CODE)
    if start < 0:
        raise RuntimeError(f"no {CODE} in the generated C")
    out, done = [], set()
    for line in text[start:].splitlines():
        if line.startswith("}"):    # The end of a function.
            done = set()
        line = line.strip()
        if not line.startswith("#") and stray(line, done):
            out.append(line)
    return out


AT = "gs_file0, 7"
SEPARATE = f"""\
(void)GS_IDX((int64_t)(t1), v_g.len, {AT});
x_g = GS_IDX_AGAIN((int64_t)(t1), v_g.len, {AT});
int64_t t2 = GS_IDX((int64_t)(t1), GS_GL->n_g.len, {AT});
t2 = GS_IDX((int64_t)(-1), n_g.len, {AT});
int64_t t3 = (uint64_t)(t1) <= (uint64_t)(n_g.len) ? (t1) : (gs_idxfail((int64_t)(t1), (n_g.len), {AT}), (int64_t)0);
int64_t t3 = (uint64_t)(-1) <= (uint64_t)(n_g.len) ? (-1) : (gs_idxfail((int64_t)(-1), (n_g.len), {AT}), (int64_t)0);
gs_i64 t4 = GS_DIVQ(gs_i64, gs_div_i64(t1, z_g, {AT}));
gs_u32 t4 = gs_mod_u32(t1, z_g, {AT});
x_g = gs_div_i64(t1, 10, gs_file0, 7) + gs_mod_i64(t5, t1, 8, gs_file0, 7);
t4 = (gs_u64)(t6 != GS_DIVU_NONE ? gs_divu_q((uint64_t)(t1), t5, t6) : (gs_divfail({AT}), 0));
t4 = (gs_u64)(t6 != GS_DIVU_NONE ? gs_divu_q((uint64_t)(t1), t5, t6) : (GS_HAVE_U128 ? (gs_divfail({AT}), 0) : GS_DIVQ(gs_u64, gs_div_u64(t1, z_g, {AT}))));
if (GS_V_ANY(t8) && t9 == 0) gs_divfail({AT});
if (GS_V_ANY(t8)) gs_divovf({AT});
gs_vidx(gs_i32, 8, t1, t2, t3, {AT});
GS_V(i32, 8) t9 = gs_vdivl(gs_i32, 8, t1, t2, t3, {AT});
""".splitlines()
STRAY = f"""\
x_g = v_g.data[GS_IDX((int64_t)(t1), v_g.len, {AT})];
x_g = v_g.data[GS_IDX_AGAIN((int64_t)(t9), v_g.len, {AT})];
x_g = GS_DIVQ(gs_i64, gs_div_i64(t1, z_g, {AT})) + 1;
gs_i64 t4 = GS_DIVQ(gs_i64, gs_div_i64(t1, z_g, {AT})) + 1;
(void)GS_IDX((int64_t)(a_g[GS_IDX((int64_t)(t1), n_g, {AT})]), n_g, {AT});
int64_t t1 = GS_DIVQ(int64_t, gs_div_i64(a_g[GS_IDX((int64_t)(t1), n_g, {AT})], z_g, {AT}));
t4 = (gs_u64)(t6 != GS_DIVU_NONE ? gs_divu_q((uint64_t)(t1), t5, t6) : t7);
t4 = (gs_u64)(t6 != GS_DIVU_NONE ? gs_divu_q((uint64_t)(t1), t5, t6) : (GS_HAVE_U128 ? (gs_divfail({AT}), 0) : t7));
x_g = (gs_u64)(t6 != GS_DIVU_NONE ? gs_divu_q((uint64_t)(t1), t5, t6) : (gs_divfail({AT}), 0));
int64_t t3 = (uint64_t)(t1) <= (uint64_t)(a_g[GS_IDX((int64_t)(t1), n_g, {AT})]) ? (t1) : (gs_idxfail((int64_t)(t1), (n_g), {AT}), (int64_t)0);
t4 = (gs_u64)(t6 != GS_DIVU_NONE ? gs_divu_q((uint64_t)(t1), t5, t6) : (GS_HAVE_U128 ? (gs_divfail(a_g[GS_IDX((int64_t)(t1), n_g, {AT})]), 0) : GS_DIVQ(gs_u64, gs_div_u64(t1, z_g, {AT}))));
x_g = GS_V_ANY(t8) ? (gs_divovf({AT}), 0) : 1;
f_g(gs_vdivl(gs_i32, 8, t1, t2, t3, {AT}));
if (gs_mod_i64(t2, t1, z_g, {AT}) == 0) {{
""".splitlines()


def self_test():
    """Raises RuntimeError where a line is judged wrong."""
    done = set()
    for want, lines in ((False, SEPARATE), (True, STRAY)):
        for line in lines:
            if stray(line, done) != want:
                raise RuntimeError(f"{'missed' if want else 'reported'}: {line}")


def main():
    self_test()
    bad = 0
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in stray_checks(f.read()):
                print(f"{path}: {line}")
                bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

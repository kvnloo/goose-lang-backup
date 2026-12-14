// xfail: typecheck cannot call transfer: it may shrink s2.a while S.a reached through v is still used, and S.a reached through v may refer into s2.a
// clear_len clears one S's b while s views another S's a, both reached
// through one struct of references: two fields of one root type (§5.1, §9.2,
// #464).
root struct S { a: u8[>..], b: u8[>..] }
struct View { x: S&, y: S& }

fn clear_len(dst: S&, s: const u8[:]) -> i64 {
    dst.b.clear();
    return s.len;
}

fn transfer(v: View&) -> i64 {
    return clear_len(v.x, v.y.a[..]);
}

fn main() {
    var s1 = S { a: [1], b: [2] };
    var s2 = S { a: [3], b: [4] };
    var v = View { x: s1, y: s2 };
    print(transfer(v), " ", s1.b.len);
}

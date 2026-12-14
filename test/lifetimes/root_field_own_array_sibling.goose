// clear shrinks w.both.own, an array of w's both field, while s views w.rows:
// another field. Both also holds a reference, but the shrink is of its own
// array, not of what the reference leads to (§5.1, §9.2).
struct Both { target: u8[>..]&, own: u8[>..] }
root struct W { next: W&?, both: Both, rows: u8[>..] }
fn step(w: W&) -> W& { let n = w.next; if n { return n; } return w; }
fn main() {
    var spare: u8[>..] = [9];
    var w = W { null, Both { spare, [2] }, [3] };
    let s = step(w).rows[..];
    w.both.own.clear();
    print(s[0]);
}

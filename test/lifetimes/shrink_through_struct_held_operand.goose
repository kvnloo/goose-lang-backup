// xfail: typecheck cannot call clear_dst, which may shrink Destination.text reached through v: v.src.text[..], evaluated earlier in the statement, may still refer into Destination.text reached through v
// first's first argument, a view of the Source's text, is evaluated before
// the second clears the Destination's text (§5.1, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn first(s: const u8[:], n: i64) -> u8 {
    return s[0];
}

fn clear_dst(d: Destination&) -> i64 {
    d.text.clear();
    return 0;
}

fn transfer(v: View&) -> u8 {
    return first(v.src.text[..], clear_dst(v.dst));
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

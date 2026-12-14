// xfail: typecheck cannot call clear_it, which may shrink Destination.text reached through v while s is still used: it may hold a reference or slice into it
// clear_it is called with the Destination's text and later with the Source's.
// Each call's shrink is judged by its own argument, so the first frees the
// Destination's text while s views the Source's, and the second comes after
// s's last use (§5.1, §9.2, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn clear_it(arr: u8[>..]&) {
    arr.clear();
}

fn transfer(v: View&) -> u8 {
    let s = v.src.text[..];
    clear_it(v.dst.text);
    let r = s[0];
    clear_it(v.src.text);
    return r;
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len, " ", source.text.len);
}

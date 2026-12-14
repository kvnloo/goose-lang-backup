// xfail: typecheck cannot clear Destination.text reached through v while r is still used: it may hold a reference or slice into it
// r is a view of the Source's left or of its right. Neither is the
// Destination's text, which the clear frees (§5.1, §9.2, #464).
root struct Source { left: u8[>..], right: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn transfer(v: View&) -> u8 {
    let r = if v.src.left.len > 1 { v.src.left[..] } else { v.src.right[..] };
    v.dst.text.clear();
    return r[0];
}

fn main() {
    var source = Source { left: [1], right: [3] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

// xfail: typecheck cannot clear Destination.text reached through v while r is still used: it may hold a reference or slice into it
// r is a view of the Source's text or of own, a local array. Neither is the
// Destination's text, which the clear frees (§5.1, §9.2, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn transfer(v: View&) -> u8 {
    var own: u8[>..] = [5];
    let r = if v.src.text.len > 1 { v.src.text[..] } else { own[..] };
    v.dst.text.clear();
    return r[0];
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

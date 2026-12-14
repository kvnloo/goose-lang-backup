// xfail: typecheck cannot clear Destination.text reached through v while r is still used: it may hold a reference or slice into it
// r refers to an element of the Source's text, or is null. Neither is in the
// Destination's text, which the clear frees (§3.9, §5.1, §9.2, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn transfer(v: View&) -> u8 {
    let r: const u8&? = if v.src.text.len > 0 { v.src.text[0] } else { null };
    v.dst.text.clear();
    if r { return r; }
    return 0;
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

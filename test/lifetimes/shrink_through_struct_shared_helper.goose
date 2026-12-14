// xfail: typecheck cannot clear Destination.text reached through v while a is still used: it may hold a reference or slice into it
// tail is called with a view of the Source's text and with one of the
// Destination's. a is judged by its own call's argument, so it views the
// Source's text, and the clear frees the Destination's (§5.1, §9.2, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn tail(s: const u8[:]) -> const u8[:] {
    return s[1..];
}

fn transfer(v: View&) -> u8 {
    let a = tail(v.src.text[..]);
    let b = tail(v.dst.text[..]);
    print(b.len);
    v.dst.text.clear();
    return a[0];
}

fn main() {
    var source = Source { text: [1, 2] };
    var dest = Destination { text: [3, 4] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

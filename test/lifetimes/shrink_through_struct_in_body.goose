// xfail: typecheck cannot clear Destination.text reached through v while s is still used: it may hold a reference or slice into it
// As shrink_through_struct_other_type, with transfer clearing the
// Destination's text itself while s views the Source's (§5.1, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn transfer(v: View&) -> u8 {
    let s = v.src.text[..];
    v.dst.text.clear();
    return s[0];
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

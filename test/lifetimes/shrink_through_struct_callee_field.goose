// xfail: typecheck cannot call clear_dst, which may shrink Destination.text reached through v while s is still used: it may hold a reference or slice into it
// As shrink_through_struct_in_body, with the clear in a callee taking v.dst
// (§5.1, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn clear_dst(d: Destination&) {
    d.text.clear();
}

fn transfer(v: View&) -> u8 {
    let s = v.src.text[..];
    clear_dst(v.dst);
    return s[0];
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

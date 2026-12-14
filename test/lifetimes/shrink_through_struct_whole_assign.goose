// xfail: typecheck cannot assign Destination.text reached through v while s is still used: it may hold a reference or slice into it
// As shrink_through_struct_in_body, with a whole assignment of the
// Destination's text, which starts by freeing its old contents (§4.4, §5.1,
// #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn transfer(v: View&) -> u8 {
    let s = v.src.text[..];
    v.dst.text = [9, 9];
    return s[0];
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

// xfail: typecheck cannot call transfer: it may shrink source.text while Source.text reached through v is still used, and Source.text reached through v may refer into source.text
// As shrink_through_struct_other_type, with a reference to an element of the
// Source's text (§5.1, §9.2, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn clear_get(dst: Destination&, r: u8&) -> u8 {
    dst.text.clear();
    return r;
}

fn transfer(v: View&) -> u8 {
    return clear_get(v.dst, v.src.text[0]);
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

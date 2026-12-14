// xfail: typecheck cannot call transfer: it may shrink source.text while Source.text reached through v is still used, and Source.text reached through v may refer into source.text
// As shrink_through_struct_other_type, with the view of the Source's text
// returned by a function: every return of src_text lies in that field (§5.1,
// §9.2, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn clear_len(dst: Destination&, s: const u8[:]) -> i64 {
    dst.text.clear();
    return s.len;
}

fn src_text(v: View&) -> const u8[:] {
    return v.src.text[..];
}

fn transfer(v: View&) -> i64 {
    return clear_len(v.dst, src_text(v));
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

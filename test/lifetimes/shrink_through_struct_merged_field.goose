// xfail: typecheck cannot call transfer: it may shrink b.text while Source.text reached through v is still used, and Source.text reached through v may refer into b.text
// As shrink_through_struct_other_type, with the view chosen between two
// Sources' texts: each branch lies in a Source's text (§5.1, §9.2, #464).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { a: Source&, b: Source&, dst: Destination& }

fn clear_len(dst: Destination&, s: const u8[:]) -> i64 {
    dst.text.clear();
    return s.len;
}

fn transfer(v: View&) -> i64 {
    return clear_len(v.dst, if v.a.text.len > 0 { v.a.text[..] } else { v.b.text[..] });
}

fn main() {
    var a = Source { text: [1] };
    var b = Source { text: [2, 3] };
    var dest = Destination { text: [4] };
    var v = View { a: a, b: b, dst: dest };
    print(transfer(v), " ", dest.text.len);
}

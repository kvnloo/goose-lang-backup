// The right-hand side of a whole assignment of the Destination's text reads
// the Source's text through a plain array reference, which is never the
// array being assigned (§4.4; field identity, §9.2).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn dup(t: const u8[>..]&) -> u8[>..] {
    return copy(t);
}

fn rebuild(v: View&) {
    v.dst.text = dup(v.src.text);
}

fn main() {
    var source = Source { text: [1, 5] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    rebuild(v);
    print(dest.text.len, " ", dest.text[1], " ", source.text.len);
}

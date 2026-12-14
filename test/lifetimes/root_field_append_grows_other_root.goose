// mk grows the Source's text through a plain array reference while its
// result is appended to the Destination's text, which is never the array
// mk grows (§4.2; field identity, §9.2).
root struct Source { text: u8[>..] }
root struct Destination { text: u8[>..] }
struct View { src: Source&, dst: Destination& }

fn mk(t: u8[>..]&) -> u8[>..] {
    t.push(7);
    return [3, 4];
}

fn f(v: View&) {
    v.dst.text.append(mk(v.src.text));
}

fn main() {
    var source = Source { text: [1] };
    var dest = Destination { text: [2] };
    var v = View { src: source, dst: dest };
    f(v);
    print(dest.text.len, " ", dest.text[2], " ", source.text[1]);
}

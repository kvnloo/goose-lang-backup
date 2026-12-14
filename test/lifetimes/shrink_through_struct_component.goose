// clear_len clears the array in a W's pair field, an ordinary struct, while s
// views a Source's text, both reached through one struct of references
// (§5.1, §9.2).
struct Pair { tag: u8, arr: u8[>..] }
root struct W { pair: Pair }
root struct Source { text: u8[>..] }
struct View { w: W&, src: Source& }

fn clear_len(w: W&, s: const u8[:]) -> i64 {
    w.pair.arr.clear();
    return s.len;
}

fn transfer(v: View&) -> i64 {
    return clear_len(v.w, v.src.text[..]);
}

fn main() {
    var w = W { Pair { 0, [1] } };
    var source = Source { text: [2] };
    var v = View { w: w, src: source };
    print(transfer(v), " ", w.pair.arr.len);
}

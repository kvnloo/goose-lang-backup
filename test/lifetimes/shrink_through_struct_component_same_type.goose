// xfail: typecheck cannot call transfer: it may shrink source.pair while Source.pair reached through v is still used, and Source.pair reached through v may refer into source.pair
// As shrink_through_struct_component, with the Source holding a Pair too: s
// views the Source's pair, and the clear frees W's (§5.1, §9.2, #464).
struct Pair { tag: u8, arr: u8[>..] }
root struct W { pair: Pair }
root struct Source { pair: Pair }
struct View { w: W&, src: Source& }

fn clear_len(w: W&, s: const u8[:]) -> i64 {
    w.pair.arr.clear();
    return s.len;
}

fn transfer(v: View&) -> i64 {
    return clear_len(v.w, v.src.pair.arr[..]);
}

fn main() {
    var w = W { Pair { 0, [1] } };
    var source = Source { Pair { 0, [2, 3] } };
    var v = View { w: w, src: source };
    print(transfer(v), " ", w.pair.arr.len);
}

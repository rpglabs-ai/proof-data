import base64, hashlib, json, os
P = b"topload/oripa/v2"
H = lambda b: hashlib.sha256(b).digest()
X = bytes.fromhex
def frame(tag, *parts):
    d = ("topload/oripa/v2/" + tag).encode(); o = len(d).to_bytes(2, "big") + d
    for p in parts: o += len(p).to_bytes(4, "big") + p
    return o
def T(tag, *parts): return H(frame(tag, *parts))
def leaf(b): return H(b"\x00" + b)
def node(a, b): return H(b"\x01" + a + b)
def u32(n): return n.to_bytes(4, "big")
def root(level):
    while len(level) > 1: level = [node(level[i], level[i + 1]) if i + 1 < len(level) else level[i] for i in range(0, len(level), 2)]
    return level[0]
here = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(here, "reshuffle.json"), encoding="utf-8"))
R = D["release_id"].encode(); sec = X(D["round_secret"]); inv = X(D["inventory_root"])
cards = []
for name in D["card_files"]:
    for line in open(os.path.join(here, name), encoding="ascii").read().split():
        b = base64.b64decode(line, validate=True); assert len(b) == 128, "카드 한 줄은 128바이트"
        cards.append((b[:32], b[32:64], b[64:96], b[96:]))
out = []
def chk(name, f):
    try: out.append((name, "PASS", f()))
    except Exception as e: out.append((name, "FAIL", f"{type(e).__name__}: {e}"))
def roster():
    assert len(cards) == D["card_count"] == D["slot_count"], "카드 수"
    assert all(cards[i][0] < cards[i + 1][0] for i in range(len(cards) - 1)), "card_uid 순서"
    assert root([leaf(T("card-leaf", P, R, *c)) for c in cards]) == inv, "카드 목록으로 만든 루트가 inventory_root와 다르다"
    assert T("seed-commit", P, R, inv, sec).hex() == D["seed_commit"], "seed"
    assert H(X(D["drand_signature"])).hex() == D["randomness"], "randomness"
    return f"카드 {len(cards)}장이 판매 전 inventory_root·seed_commit과 맞음"
def reshuffle():
    pairs = [(s, X(u)) for s, u in D["designated"]]; ds = dict(pairs)
    dh = T("designated-assignment", P, R, u32(len(pairs)), *[b for s, u in pairs for b in (u32(s), u)])
    if D["designated_assignment_hash"]: assert dh.hex() == D["designated_assignment_hash"], "지정 해시"
    else: assert D["designated_slot"] is not None and [s for s, _ in pairs] == [D["designated_slot"]], "지정 칸 번호"
    meta = {c[0]: c[1] for c in cards}; res = set(ds.values()); free = [c[0] for c in cards if c[0] not in res]
    xo = hashlib.shake_256(frame("shuffle", P, R, inv, dh, sec, X(D["randomness"]))); s = xo.digest(max(64, 16 * len(free) + 64)); pos = 0
    def below(n):
        nonlocal s, pos
        if n == 1: return 0
        b = (n - 1).bit_length(); w = (b + 7) // 8
        while True:
            while pos + w > len(s): s = xo.digest(len(s) * 2)
            v = int.from_bytes(s[pos:pos + w], "big") & ((1 << b) - 1); pos += w
            if v < n: return v
    for i in range(len(free) - 1, 0, -1):
        j = below(i + 1); free[i], free[j] = free[j], free[i]
    leaves, k = [], 0
    for n in range(1, len(cards) + 1):
        if n in ds: u = ds[n]
        else: u = free[k]; k += 1
        salt = T("assignment-salt", P, R, sec, u32(n))
        leaves.append(leaf(T("assignment-leaf-salted", P, R, u32(n), u, meta[u], salt)))
    assert root(leaves).hex() == D["assignment_root"], "다시 섞은 배정 루트가 assignment_root와 다르다"
    return f"{len(leaves)}칸 전체를 다시 섞은 배정 루트가 판매 전 assignment_root와 같음"
chk("roster", roster); chk("assignment.reshuffle", reshuffle)
for a, b, d in out: print(f"{b:5} {a}: {d}")
print("RESULT", "VERIFIED" if all(b == "PASS" for _, b, _ in out) else "FAILED")

import hashlib, json, os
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
def path_up(v, i, steps, width):
    for lv, st in enumerate(steps):
        side = "LEFT" if i % 2 else ("RIGHT" if i + 1 < width else "PROMOTE")
        assert st["side"] == side and st["level"] == lv, "경로 모양"
        if side == "LEFT": v = node(X(st["sibling"]), v)
        elif side == "RIGHT": v = node(v, X(st["sibling"]))
        i //= 2; width = (width + 1) // 2
    assert width == 1
    return v
def shuffle_idx(R, inv, dh, secret, rnd, m):
    xo = hashlib.shake_256(frame("shuffle", P, R, inv, dh, secret, rnd)); s = xo.digest(max(64, 16 * m + 64)); pos = 0
    def below(n):
        nonlocal s, pos
        if n == 1: return 0
        b = (n - 1).bit_length(); w = (b + 7) // 8
        while True:
            while pos + w > len(s): s = xo.digest(len(s) * 2)
            v = int.from_bytes(s[pos:pos + w], "big") & ((1 << b) - 1); pos += w
            if v < n: return v
    idx = list(range(m))
    for i in range(m - 1, 0, -1):
        j = below(i + 1); idx[i], idx[j] = idx[j], idx[i]
    return idx
here = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(here, "round.json"), encoding="utf-8"))
R = D["release_id"].encode(); inv = X(D["inventory_root"]); sec = None if D["round_secret"] is None else X(D["round_secret"])
pairs = D["designated"]; ds = dict(pairs)
dh = T("designated-assignment", P, R, u32(len(pairs)), *[b for s, u in pairs for b in (u32(s), X(u))])
out = []
class Pending(Exception): pass
def chk(name, f):
    try: out.append((name, "PASS", f()))
    except Pending as e: out.append((name, "PENDING", str(e)))
    except Exception as e: out.append((name, "FAIL", f"{type(e).__name__}: {e}"))
WAIT = "round_secret이 판매가 끝나 공개되면 확인된다"
def seed():
    if sec is None: raise Pending(WAIT)
    assert T("seed-commit", P, R, inv, sec).hex() == D["seed_commit"]
    return "round_secret이 판매 전 seed_commit과 맞음"
def designated():
    if D["designated_assignment_hash"]:
        assert dh.hex() == D["designated_assignment_hash"], "지정 해시"
        return f"지정 칸 {len(pairs)}개가 판매 전 designatedAssignmentHash와 맞음"
    if D["designated_slot"] is None: raise Pending("판매 전 기록에 지정 칸 값이 없다")
    assert [s for s, _ in pairs] == [D["designated_slot"]], "지정 칸 번호"
    return f"지정 칸 {D['designated_slot']}번이 판매 전 designatedSlot과 맞음"
def rnd():
    assert H(X(D["drand_signature"])).hex() == D["randomness"]
    return f"drand {D['drand_round']} randomness = SHA-256(서명)"
def slot(pf):
    n = pf["slot_no"]; c = pf["card_record"]
    def run():
        cl = leaf(T("card-leaf", P, R, X(c["card_uid"]), X(c["metadata_hash"]), X(c["image_hash"]), X(c["custodian_receipt_hash"])))
        k = sum(1 << s["level"] for s in pf["inventory_proof"] if s["side"] == "LEFT")
        assert path_up(cl, k, pf["inventory_proof"], D["card_count"]) == inv, "카드 봉인"
        al = leaf(T("assignment-leaf-salted", P, R, u32(n), X(c["card_uid"]), X(c["metadata_hash"]), X(pf["leaf_salt"])))
        assert path_up(al, n - 1, pf["assignment_proof"], D["slot_count"]).hex() == D["assignment_root"], "칸 봉인"
        if sec is None: raise Pending(f"{n}번 칸 카드 {c['card_uid'][:12]}가 판매 전 봉인에 있음. 섞기 위치는 " + WAIT)
        assert T("assignment-salt", P, R, sec, u32(n)).hex() == pf["leaf_salt"], "칸 salt"
        if n in ds: assert ds[n] == c["card_uid"], "지정 칸 카드"
        else:
            idx = shuffle_idx(R, inv, dh, sec, X(D["randomness"]), D["card_count"] - len(pairs))
            t = n - 1 - sum(1 for s in ds if s < n); k2 = k - sum(1 for u in ds.values() if X(u) < X(c["card_uid"]))
            assert idx[t] == k2, "섞기 결과와 칸 카드가 다르다"
        return f"{n}번 칸 카드 {c['card_uid'][:12]}: 섞기 위치 {k}, 배정 루트 일치"
    return run
chk("seed_commit", seed); chk("designated", designated); chk("drand.randomness", rnd)
for name in D["slot_files"]:
    pf = json.load(open(os.path.join(here, name), encoding="utf-8"))
    chk(f"assignment.slot {pf['slot_no']}", slot(pf))
for a, b, d in out: print(f"{b:7} {a}: {d}")
st = [b for _, b, _ in out]
print("RESULT", "FAILED" if "FAIL" in st else "PENDING" if "PENDING" in st else "VERIFIED")

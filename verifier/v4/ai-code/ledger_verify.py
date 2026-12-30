import hashlib, json, base64, datetime as dt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes
from cryptography import x509
P = b"topload/oripa/v2"
DRAND_PK = "83cf0f2896adee7eb8b5f01fcad3912212c437e0073e911fb90022d3e760183c8c4b450b6a0a6c3ac6a5776a2d1064510d1fec758c921cc22b0e17e63aaf4bcb5ed66304de9cf809bd274ca73bab4af5a6e9c76a4bc09e76eae8991ef5ece45a"
TSA_ROOT_SHA256 = "2aca8fea5d3ce48b01cc77076293c280e6c23ffe44034757ee7833ca9f45d633"
H = lambda b: hashlib.sha256(b).digest()
X = bytes.fromhex
def b64(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
def jcs(v):
    if v is None or isinstance(v, bool): return json.dumps(v)
    if isinstance(v, int): return str(v)
    if isinstance(v, str): return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list): return "[" + ",".join(jcs(i) for i in v) + "]"
    return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + jcs(v[k]) for k in sorted(v, key=lambda k: k.encode("utf-16-be"))) + "}"
def C(v): return jcs(v).encode()
def frame(tag, *parts):
    d = ("topload/oripa/v2/" + tag).encode(); o = len(d).to_bytes(2, "big") + d
    for p in parts: o += len(p).to_bytes(4, "big") + p
    return o
def T(tag, *parts): return H(frame(tag, *parts))
def leaf(b): return H(b"\x00" + b)
def node(a, b): return H(b"\x01" + a + b)
def u32(n): return n.to_bytes(4, "big")
def incl(lh, i, n, path):
    fn, sn, r = i, n - 1, lh
    for s in path:
        assert sn > 0
        if fn & 1 or fn == sn:
            r = node(s, r)
            while not fn & 1 and fn: fn >>= 1; sn >>= 1
        else: r = node(r, s)
        fn >>= 1; sn >>= 1
    assert sn == 0
    return r
def consist(n1, n2, r1, r2, path):
    if n1 == n2: assert r1 == r2 and not path; return
    path = list(path)
    if n1 & (n1 - 1) == 0: path.insert(0, r1)
    fn, sn = n1 - 1, n2 - 1
    while fn & 1: fn >>= 1; sn >>= 1
    fr = sr = path[0]
    for c in path[1:]:
        assert sn > 0
        if fn & 1 or fn == sn:
            fr = node(c, fr); sr = node(c, sr)
            while not fn & 1 and fn: fn >>= 1; sn >>= 1
        else: sr = node(sr, c)
        fn >>= 1; sn >>= 1
    assert sn == 0 and fr == r1 and sr == r2
def ed(pub, msg, sig):
    try: Ed25519PublicKey.from_public_bytes(pub).verify(sig, msg); return True
    except Exception: return False
def checkpoint(D, s):
    h = T("log-checkpoint-v1", P, C(s["checkpoint"]))
    assert ed(b64(D["log_public_key"]), h, b64(s["signature"])), "장부 서명"
    w = D["witness_set"]; keys = {m["witness_id"]: X(m["public_key"]) for m in w["members"]}
    cs = T("checkpoint-cosign", P, h)
    ok = {c["witness_id"] for c in s["witness_cosignatures"] if c["witness_id"] in keys and ed(keys[c["witness_id"]], cs, b64(c["signature"]))}
    assert len(ok) >= w["threshold"], "witness"
    return h
def der(b, i=0):
    t = b[i]; l = b[i + 1]; j = i + 2
    if l & 0x80:
        n = l & 0x7f; l = int.from_bytes(b[j:j + n], "big"); j += n
    return t, b[j:j + l], b[i:j + l], j + l
def kids(v):
    out, i = [], 0
    while i < len(v):
        t, c, raw, i = der(v, i); out.append((t, c, raw))
    return out
OID_SHA = {"608648016503040201": "sha256", "608648016503040202": "sha384", "608648016503040203": "sha512"}
def tsa(tok, imprint, root_der):
    assert H(root_der).hex() == TSA_ROOT_SHA256, "TSA 루트 해시"
    ci = kids(der(tok)[1]); sd = kids(kids(ci[1][1])[0][1])
    encap = kids(sd[2][1]); tst_der = der(kids(encap[1][1])[0][2])[1]
    rest = sd[3:]; certs = []
    if rest[0][0] == 0xA0: certs = [x509.load_der_x509_certificate(r) for _, _, r in kids(rest[0][1])]; rest = rest[1:]
    if rest[0][0] == 0xA1: rest = rest[1:]
    si = kids(kids(rest[0][1])[0][1])
    sid = kids(si[1][1]); serial = int.from_bytes(sid[1][1], "big")
    dig = OID_SHA[kids(si[2][1])[0][1].hex()]
    assert si[3][0] == 0xA0; attrs_raw = b"\x31" + si[3][2][1:]
    md = [kids(kids(a)[1][1])[0][1] for a in [c for _, c, _ in kids(si[3][1])] if kids(a)[0][1].hex() == "2a864886f70d010904"][0]
    assert md == hashlib.new(dig, tst_der).digest(), "messageDigest"
    sigalg = {"2a8648ce3d040302": hashes.SHA256(), "2a8648ce3d040303": hashes.SHA384(), "2a8648ce3d040304": hashes.SHA512()}[kids(si[4][1])[0][1].hex()]
    signer = [c for c in certs if c.serial_number == serial][0]
    signer.public_key().verify(si[5][1], attrs_raw, ec.ECDSA(sigalg))
    root = x509.load_der_x509_certificate(root_der)
    root.public_key().verify(signer.signature, signer.tbs_certificate_bytes, ec.ECDSA(signer.signature_hash_algorithm))
    tst = kids(der(tst_der)[1]); mi = kids(tst[2][1])
    assert OID_SHA[kids(mi[0][1])[0][1].hex()] == "sha256" and mi[1][1] == imprint, "imprint"
    g = tst[4][1].decode(); gen = dt.datetime.strptime(g[:14], "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc); frac = "." in g
    acc = {}
    for t, c, _ in tst[5:]:
        if t == 0x30:
            for t2, c2, _ in kids(c): acc[t2] = int.from_bytes(c2, "big")
    up = int(gen.timestamp()) + (1 if frac else 0) + acc.get(0x02, 0) + (1 if (0x80 in acc or 0x81 in acc) else 0)
    return gen, up * 1000

import os
here = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(here, "ledger.json"), encoding="utf-8"))
out = []
class Pending(Exception): pass
def chk(name, f):
    try: out.append((name, "PASS", f()))
    except Pending as e: out.append((name, "PENDING", str(e)))
    except Exception as e: out.append((name, "FAIL", f"{type(e).__name__}: {e}"))
def sigstore(ts):
    if ts["kind"] != "sigstore-tsa-v1": raise Pending(f"시각 토큰 종류 {ts['kind']}는 Sigstore TSA가 아니어서 판매 전 시각의 독립 증명이 없다(운영 회차라면 약속한 시각 증명이 빠진 것이다)")
    return b64(ts["value"])
S = {}
def sealed():
    S["h"] = checkpoint(D, D["sealed"]); cp = D["sealed"]["checkpoint"]
    for seq, lh in D["leaf_hashes"].items():
        assert incl(X(lh), int(seq), cp["tree_size"], [X(x) for x in D["inclusion"][seq]]).hex() == cp["root_hash"], "포함 증명"
    return f"항목 {', '.join(D['leaf_hashes'])}의 leaf가 서명·witness 맞는 크기 {cp['tree_size']} 체크포인트에 포함"
def sale():
    assert D["sealed"]["checkpoint"]["issued_at_unix_ms"] < D["open_time_ms"], "판매 시작보다 늦다"
    gen, up = tsa(sigstore(D["sealed"]["timestamp"]), S["h"], b64(D["tsa_root_der"]))
    assert up < D["open_time_ms"], "판매 시작보다 늦다"
    return f"Sigstore TSA {gen.isoformat()}(상한 {up}) < 판매 시작 {D['open_time_ms']}"
def precommit():
    f = D["precommit_first"]; h = checkpoint(D, f); cp = f["checkpoint"]; seq = D["precommit_seq"]
    assert incl(X(D["leaf_hashes"][str(seq)]), seq, cp["tree_size"], [X(x) for x in D["inclusion_first"]]).hex() == cp["root_hash"]
    consist(cp["tree_size"], D["sealed"]["checkpoint"]["tree_size"], X(cp["root_hash"]), X(D["sealed"]["checkpoint"]["root_hash"]), [X(x) for x in D["consistency"]])
    dl = (1692803367 + (D["drand_round"] - 1) * 3) * 1000
    assert cp["issued_at_unix_ms"] < dl, "drand 공개보다 늦다"
    gen, up = tsa(sigstore(f["timestamp"]), h, b64(D["tsa_root_der"]))
    assert up < dl, "drand 공개보다 늦다"
    return f"precommit Sigstore TSA {gen.isoformat()} < drand {D['drand_round']} 공개 {dl}"
chk("log.sealed(leaf)", sealed); chk("tsa.sale_before", sale); chk("tsa.precommit_before_drand", precommit)
for a, b, d in out: print(f"{b:7} {a}: {d}")
print("RESULT", "FAILED" if any(b == "FAIL" for _, b, _ in out) else "VERIFIED" if all(b == "PASS" for _, b, _ in out) else "PENDING")

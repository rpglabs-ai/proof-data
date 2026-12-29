OID_SHA = {"608648016503040201": "sha256",
           "608648016503040202": "sha384",
           "608648016503040203": "sha512"}
SIG_HASH = {"2a8648ce3d040302": "sha256",
            "2a8648ce3d040303": "sha384",
            "2a8648ce3d040304": "sha512"}
OID_MESSAGE_DIGEST = "2a864886f70d010904"


def tsa(tok, imprint, root_der):
    assert H(root_der).hex() == TSA_ROOT_SHA256, "TSA 루트 해시"
    ci = _kids(der(tok)[1])
    sd = _kids(_kids(ci[1][1])[0][1])
    encap = _kids(sd[2][1])
    tst_der = der(_kids(encap[1][1])[0][2])[1]
    rest = sd[3:]
    certs = []
    if rest[0][0] == 0xA0:
        certs = [Cert(raw) for _, _, raw in _kids(rest[0][1])]
        rest = rest[1:]
    if rest[0][0] == 0xA1:
        rest = rest[1:]
    si = _kids(_kids(rest[0][1])[0][1])
    sid = _kids(si[1][1])
    serial = int.from_bytes(sid[1][1], "big")
    dig = OID_SHA[_kids(si[2][1])[0][1].hex()]
    assert si[3][0] == 0xA0
    attrs_raw = b"\x31" + si[3][2][1:]
    md = [_kids(_kids(a)[1][1])[0][1]
          for a in (c for _, c, _ in _kids(si[3][1]))
          if _kids(a)[0][1].hex() == OID_MESSAGE_DIGEST][0]
    assert md == hashlib.new(dig, tst_der).digest(), "messageDigest"
    sig_hash = SIG_HASH[_kids(si[4][1])[0][1].hex()]
    signer = [c for c in certs if c.serial == serial][0]
    assert ecdsa(signer.spki, hashlib.new(sig_hash, attrs_raw).digest(), si[5][1]), "서명"
    root = Cert(root_der)
    assert ecdsa(root.spki, hashlib.new(SIG_HASH[signer.sig_alg], signer.tbs).digest(), signer.sig), "체인"
    tst = _kids(der(tst_der)[1])
    mi = _kids(tst[2][1])
    assert OID_SHA[_kids(mi[0][1])[0][1].hex()] == "sha256" and mi[1][1] == imprint, "imprint"
    g = tst[4][1].decode()
    gen = dt.datetime.strptime(g[:14], "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)
    frac = "." in g
    acc = {}
    for t, c, _ in tst[5:]:
        if t == 0x30:
            for t2, c2, _ in _kids(c):
                acc[t2] = int.from_bytes(c2, "big")
    up = int(gen.timestamp()) + (1 if frac else 0) + acc.get(0x02, 0)
    up += 1 if (0x80 in acc or 0x81 in acc) else 0
    return gen, up * 1000


# ---- 검사 ------------------------------------------------------------------
import os

here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()
with open(os.path.join(here, "ledger.json"), encoding="utf-8") as f:
    D = json.load(f)
out = []


class Pending(Exception):
    pass


def chk(name, f):
    try:
        out.append((name, "PASS", f()))
    except Pending as e:
        out.append((name, "PENDING", str(e)))
    except Exception as e:
        out.append((name, "FAIL", f"{type(e).__name__}: {e}"))


def sigstore(ts):
    if ts["kind"] != "sigstore-tsa-v1":
        raise Pending(f"시각 토큰 종류 {ts['kind']}는 Sigstore TSA가 아니어서 판매 전 시각의 독립 증명이 없다(운영 회차라면 약속한 시각 증명이 빠진 것이다)")
    return b64(ts["value"])


S = {}


def checkpoint(D, s):
    h = T("log-checkpoint-v1", P, C(s["checkpoint"]))
    assert ed(b64(D["log_public_key"]), h, b64(s["signature"])), "장부 서명"
    w = D["witness_set"]
    keys = {m["witness_id"]: X(m["public_key"]) for m in w["members"]}
    cs = T("checkpoint-cosign", P, h)
    ok = {c["witness_id"] for c in s["witness_cosignatures"]
          if c["witness_id"] in keys and ed(keys[c["witness_id"]], cs, b64(c["signature"]))}
    assert len(ok) >= w["threshold"], "witness"
    return h


def sealed():
    S["h"] = checkpoint(D, D["sealed"])
    cp = D["sealed"]["checkpoint"]
    for seq, lh in D["leaf_hashes"].items():
        assert incl(X(lh), int(seq), cp["tree_size"], [X(x) for x in D["inclusion"][seq]]).hex() == cp["root_hash"], "포함 증명"
    return f"항목 {', '.join(D['leaf_hashes'])}의 leaf가 서명·witness 맞는 크기 {cp['tree_size']} 체크포인트에 포함"


def sale():
    assert D["sealed"]["checkpoint"]["issued_at_unix_ms"] < D["open_time_ms"], "판매 시작보다 늦다"
    gen, up = tsa(sigstore(D["sealed"]["timestamp"]), S["h"], b64(D["tsa_root_der"]))
    assert up < D["open_time_ms"], "판매 시작보다 늦다"
    return f"Sigstore TSA {gen.isoformat()}(상한 {up}) < 판매 시작 {D['open_time_ms']}"


def precommit():
    f = D["precommit_first"]
    h = checkpoint(D, f)
    cp = f["checkpoint"]
    seq = D["precommit_seq"]
    assert incl(X(D["leaf_hashes"][str(seq)]), seq, cp["tree_size"], [X(x) for x in D["inclusion_first"]]).hex() == cp["root_hash"]
    consist(cp["tree_size"], D["sealed"]["checkpoint"]["tree_size"], X(cp["root_hash"]), X(D["sealed"]["checkpoint"]["root_hash"]), [X(x) for x in D["consistency"]])
    dl = (1692803367 + (D["drand_round"] - 1) * 3) * 1000
    assert cp["issued_at_unix_ms"] < dl, "drand 공개보다 늦다"
    gen, up = tsa(sigstore(f["timestamp"]), h, b64(D["tsa_root_der"]))
    assert up < dl, "drand 공개보다 늦다"
    return f"precommit Sigstore TSA {gen.isoformat()} < drand {D['drand_round']} 공개 {dl}"


chk("log.sealed(leaf)", sealed)
chk("tsa.sale_before", sale)
chk("tsa.precommit_before_drand", precommit)
for a, b, d in out:
    print(f"{b:7} {a}: {d}")
print("RESULT", "FAILED" if any(b == "FAIL" for _, b, _ in out) else "VERIFIED" if all(b == "PASS" for _, b, _ in out) else "PENDING")

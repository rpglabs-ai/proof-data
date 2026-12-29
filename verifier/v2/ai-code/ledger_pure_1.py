"""장부·TSA 증명 검증기 — 표준 라이브러리만 쓴다.

참조 구현(ledger_verify.py)과 같은 검사, 같은 출력을 낸다. cryptography 대신
Ed25519(RFC 8032) 검증, ECDSA P-256/P-384(SEC 1) 검증, X.509(RFC 5280) 최소
파싱을 직접 구현했다. pure-1.py·pure-2.py·pure-3.py를 이어 붙인 결과다.
"""
import base64
import datetime as dt
import hashlib
import json

P = b"topload/oripa/v2"
TSA_ROOT_SHA256 = "2aca8fea5d3ce48b01cc77076293c280e6c23ffe44034757ee7833ca9f45d633"
H = lambda b: hashlib.sha256(b).digest()
X = bytes.fromhex


def b64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def jcs(v):
    if v is None or isinstance(v, bool):
        return json.dumps(v)
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return "[" + ",".join(jcs(i) for i in v) + "]"
    return "{" + ",".join(
        json.dumps(k, ensure_ascii=False) + ":" + jcs(v[k])
        for k in sorted(v, key=lambda k: k.encode("utf-16-be"))) + "}"


def C(v):
    return jcs(v).encode()


def frame(tag, *parts):
    d = P + b"/" + tag.encode()
    o = len(d).to_bytes(2, "big") + d
    for p in parts:
        o += len(p).to_bytes(4, "big") + p
    return o


def T(tag, *parts):
    return H(frame(tag, *parts))


def leaf(b):
    return H(b"\x00" + b)


def node(a, b):
    return H(b"\x01" + a + b)


def incl(lh, i, n, path):
    fn, sn, r = i, n - 1, lh
    for s in path:
        assert sn > 0
        if fn & 1 or fn == sn:
            r = node(s, r)
            while not fn & 1 and fn:
                fn >>= 1
                sn >>= 1
        else:
            r = node(r, s)
        fn >>= 1
        sn >>= 1
    assert sn == 0
    return r


def consist(n1, n2, r1, r2, path):
    if n1 == n2:
        assert r1 == r2 and not path
        return
    path = list(path)
    if n1 & (n1 - 1) == 0:
        path.insert(0, r1)
    fn, sn = n1 - 1, n2 - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1
    fr = sr = path[0]
    for c in path[1:]:
        assert sn > 0
        if fn & 1 or fn == sn:
            fr = node(c, fr)
            sr = node(c, sr)
            while not fn & 1 and fn:
                fn >>= 1
                sn >>= 1
        else:
            sr = node(sr, c)
        fn >>= 1
        sn >>= 1
    assert sn == 0 and fr == r1 and sr == r2


# ---- Ed25519 (RFC 8032), strict: S < L, canonical points, no small order ----
_EP = 2 ** 255 - 19
_EL = 2 ** 252 + 27742317777372353535851937790883648493
_ED = -121665 * pow(121666, -1, _EP) % _EP
_ESQRT_M1 = pow(2, (_EP - 1) // 4, _EP)


def _eadd(a, b):
    X1, Y1, Z1, T1 = a
    X2, Y2, Z2, T2 = b
    p = _EP
    A = (Y1 - X1) * (Y2 - X2) % p
    B = (Y1 + X1) * (Y2 + X2) % p
    C = 2 * _ED * T1 * T2 % p
    D = 2 * Z1 * Z2 % p
    E, F, G, Hh = B - A, D - C, D + C, B + A
    return (E * F % p, G * Hh % p, F * G % p, E * Hh % p)


def _emul(a, k):
    R = (0, 1, 1, 0)
    for bit in bin(k)[2:]:
        R = _eadd(R, R)
        if bit == "1":
            R = _eadd(R, a)
    return R


def _eidentity(a):
    x, y, z, _ = a
    return x % _EP == 0 and (y - z) % _EP == 0


def _edecode(b):
    if len(b) != 32:
        return None
    v = int.from_bytes(b, "little")
    sign = v >> 255
    y = v & ((1 << 255) - 1)
    if y >= _EP:
        return None
    p = _EP
    u = (y * y - 1) % p
    w = (_ED * y * y + 1) % p
    x2 = u * pow(w, -1, p) % p
    x = pow(x2, (p + 3) // 8, p)
    if x * x % p != x2:
        x = x * _ESQRT_M1 % p
        if x * x % p != x2:
            return None
    if x == 0 and sign:
        return None
    if x & 1 != sign:
        x = p - x
    return (x, y, 1, x * y % p)


def _eencode(a):
    x, y, z, _ = a
    zi = pow(z, -1, _EP)
    x = x * zi % _EP
    y = y * zi % _EP
    return (y | (x & 1) << 255).to_bytes(32, "little")


_EB = _edecode((4 * pow(5, -1, _EP) % _EP).to_bytes(32, "little"))


def ed(pub, msg, sig):
    try:
        pub, msg, sig = bytes(pub), bytes(msg), bytes(sig)
        if len(pub) != 32 or len(sig) != 64:
            return False
        rb = sig[:32]
        s = int.from_bytes(sig[32:], "little")
        if s >= _EL:
            return False
        A, R = _edecode(pub), _edecode(rb)
        if A is None or R is None:
            return False
        if _eidentity(_emul(A, 8)) or _eidentity(_emul(R, 8)):
            return False
        h = int.from_bytes(hashlib.sha512(rb + pub + msg).digest(), "little") % _EL
        neg = (-A[0] % _EP, A[1], A[2], -A[3] % _EP)
        return _eencode(_eadd(_emul(_EB, s), _emul(neg, h))) == rb
    except (ValueError, TypeError):
        return False


# ---- DER reader ------------------------------------------------------------
class DERError(ValueError):
    pass


def der(b, i=0):
    """한 요소를 (tag, value, raw, next)로 읽는다(확정 길이 DER)."""
    n = len(b)
    if i + 2 > n:
        raise DERError("truncated header")
    t, l = b[i], b[i + 1]
    j = i + 2
    if l & 0x80:
        k = l & 0x7F
        if k > 4 or j + k > n:
            raise DERError("bad length")
        l = int.from_bytes(b[j:j + k], "big")
        j += k
    if j + l > n:
        raise DERError("truncated value")
    return t, b[j:j + l], b[i:j + l], j + l


def _kids(v):
    out, i = [], 0
    while i < len(v):
        t, c, raw, i = der(v, i)
        out.append((t, c, raw))
    return out


# ---- X.509 최소 파싱 -------------------------------------------------------
class Cert:
    def __init__(self, data):
        cert = _kids(der(data)[1])
        if len(cert) != 3:
            raise DERError("bad certificate")
        tbs, alg, sig = cert
        self.tbs = tbs[2]
        if not sig[1] or sig[1][0] != 0:
            raise DERError("bad signature BIT STRING")
        self.sig = sig[1][1:]
        self.sig_alg = _kids(alg[1])[0][1].hex()
        f = _kids(tbs[1])
        i = 1 if f[0][0] == 0xA0 else 0
        self.serial = int.from_bytes(f[i][1], "big")
        self.spki = f[i + 5][2]


# ---- ECDSA P-256 / P-384 (SEC 1) ------------------------------------------

_CURVES = {
    "2a8648ce3d030107": dict(  # prime256v1
        p=2 ** 256 - 2 ** 224 + 2 ** 192 + 2 ** 96 - 1,
        b=0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B,
        gx=0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
        gy=0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
        n=0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551),
    "2b81040022": dict(  # secp384r1
        p=2 ** 384 - 2 ** 128 - 2 ** 96 + 2 ** 32 - 1,
        b=0xB3312FA7E23EE7E4988E056BE3F82D19181D9C6EFE8141120314088F5013875AC656398D8A2ED19D2A85C8EDD3EC2AEF,
        gx=0xAA87CA22BE8B05378EB1C71EF320AD746E1D3B628BA79B9859F741E082542A385502F25DBF55296C3A545E3872760AB7,
        gy=0x3617DE4A96262C6F5D9E98BF9292DC29F8F41DBD289A147CE9DA3113B5F0B8C00A60B1CE1D7E819D7A431D7C90EA0E5F,
        n=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFC7634D81F4372DDF581A0DB248B0A77AECEC196ACCC52973),
}


def _ec_key(spki):
    alg, key = _kids(der(spki)[1])
    ch = _kids(alg[1])
    if len(ch) != 2 or ch[0][1] != bytes.fromhex("2a8648ce3d0201"):
        raise DERError("not an EC public key")
    bits = key[1]
    if not bits or bits[0] != 0:
        raise DERError("bad BIT STRING")
    return _CURVES[ch[1][1].hex()], bits[1:]


def _dbl(p, a, P):
    x, y, z = P
    if z == 0 or y == 0:
        return (1, 1, 0)
    yy = y * y % p
    s = 4 * x * yy % p
    m = (3 * x * x + a * (z * z % p) ** 2) % p
    x3 = (m * m - 2 * s) % p
    return (x3, (m * (s - x3) - 8 * yy * yy) % p, 2 * y * z % p)


def _add(p, a, P, Q):
    x1, y1, z1 = P
    x2, y2, z2 = Q
    if z1 == 0:
        return Q
    if z2 == 0:
        return P
    z1z1 = z1 * z1 % p
    z2z2 = z2 * z2 % p
    u1 = x1 * z2z2 % p
    u2 = x2 * z1z1 % p
    s1 = y1 * z2 * z2z2 % p
    s2 = y2 * z1 * z1z1 % p
    h = (u2 - u1) % p
    r = (s2 - s1) % p
    if h == 0:
        return _dbl(p, a, P) if r == 0 else (1, 1, 0)
    hh = h * h % p
    hhh = h * hh % p
    v = u1 * hh % p
    x3 = (r * r - hhh - 2 * v) % p
    return (x3, (r * (v - x3) - s1 * hhh) % p, h * z1 * z2 % p)


def _mul(p, a, P, k):
    R = (1, 1, 0)
    for bit in bin(k)[2:]:
        R = _dbl(p, a, R)
        if bit == "1":
            R = _add(p, a, R, P)
    return R


def _affine(p, P):
    x, y, z = P
    if z == 0:
        return None
    zi = pow(z, -1, p)
    zi2 = zi * zi % p
    return (x * zi2 % p, y * zi2 * zi % p)


def ecdsa(spki, digest, sig_der):
    try:
        c, point = _ec_key(spki)
        p, n = c["p"], c["n"]
        size = (p.bit_length() + 7) // 8
        if len(point) != 1 + 2 * size or point[0] != 4:
            return False
        qx = int.from_bytes(point[1:1 + size], "big")
        qy = int.from_bytes(point[1 + size:], "big")
        a = p - 3
        if qx >= p or qy >= p or (qy * qy - (qx ** 3 + a * qx + c["b"])) % p:
            return False
        rs = _kids(der(sig_der)[1])
        if len(rs) != 2:
            return False
        r = int.from_bytes(rs[0][1], "big")
        s = int.from_bytes(rs[1][1], "big")
        if not (1 <= r < n and 1 <= s < n):
            return False
        digest = bytes(digest)
        e = int.from_bytes(digest, "big")
        excess = 8 * len(digest) - n.bit_length()
        if excess > 0:
            e >>= excess
        w = pow(s, -1, n)
        X = _add(p, a, _mul(p, a, (c["gx"], c["gy"], 1), e * w % n),
                 _mul(p, a, (qx, qy, 1), r * w % n))
        aff = _affine(p, X)
        return aff is not None and aff[0] % n == r
    except (DERError, ValueError, TypeError, IndexError, UnicodeDecodeError):
        return False


# ---- RFC 3161 시각 토큰 ----------------------------------------------

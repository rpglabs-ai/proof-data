def _g1_in_subgroup(pt):
    return _FP.is_zero(_jac_mul(_FP, None, (pt[0], pt[1], 1), _R)[2])
def _g2_in_subgroup(pt):
    return _FP2.is_zero(_jac_mul(_FP2, None, (pt[0], pt[1], (1, 0)), _R)[2])
def _expand_message_xmd(msg, dst, length):
    if len(dst) > 255:
        raise ValueError('dst too long')
    ell = -(-length // 32)
    dst_prime = dst + bytes([len(dst)])
    b0 = hashlib.sha256(b'\x00' * 64 + msg + length.to_bytes(2, 'big') + b'\x00' + dst_prime).digest()
    b = hashlib.sha256(b0 + b'\x01' + dst_prime).digest()
    out = b
    for i in range(2, ell + 1):
        b = hashlib.sha256(bytes((x ^ y for x, y in zip(b0, b))) + bytes([i]) + dst_prime).digest()
        out += b
    return out[:length]
def _poly(coeffs, x):
    acc = 0
    for c in reversed(coeffs):
        acc = (acc * x + c) % _P
    return acc
def _map_to_g1(u):
    A, B, Z = (_ISO_A, _ISO_B, 11)
    zu2 = Z * u * u % _P
    tv1 = (zu2 * zu2 + zu2) % _P
    if tv1 == 0:
        x1 = B * pow(Z * A, -1, _P) % _P
    else:
        x1 = -B * pow(A, -1, _P) * (1 + pow(tv1, -1, _P)) % _P
    gx1 = (x1 * x1 * x1 + A * x1 + B) % _P
    y = _fp_sqrt(gx1)
    if y is not None:
        x = x1
    else:
        x = zu2 * x1 % _P
        y = _fp_sqrt((x * x * x + A * x + B) % _P)
    if u & 1 != y & 1:
        y = _P - y
    xn = _poly(_ISO_X_NUMERATOR, x)
    xd = _poly(_ISO_X_DENOMINATOR, x)
    yn = _poly(_ISO_Y_NUMERATOR, x)
    yd = _poly(_ISO_Y_DENOMINATOR, x)
    return (xn * pow(xd, -1, _P) % _P, y * yn * pow(yd, -1, _P) % _P, 1)
_QUICKNET_DST = b'BLS_SIG_BLS12381G1_XMD:SHA-256_SSWU_RO_NUL_'
def _hash_to_g1(msg, dst=_QUICKNET_DST):
    uniform = _expand_message_xmd(msg, dst, 128)
    u0 = int.from_bytes(uniform[:64], 'big') % _P
    u1 = int.from_bytes(uniform[64:], 'big') % _P
    q = _jac_add(_FP, None, _map_to_g1(u0), _map_to_g1(u1))
    return _jac_to_affine(_FP, _jac_mul(_FP, None, q, _H_EFF_G1))
def _line(lam, xt, yt, xp, yp):
    c0 = (_fp2_sub(_fp2_mul(lam, xt), yt), _fp2_scale(_fp2_neg(lam), xp), _FP2_ZERO)
    c1 = (_FP2_ZERO, (yp, 0), _FP2_ZERO)
    return (c0, c1)
def _miller_loop(pairs):
    f = _FP12_ONE
    ts = [q for _, q in pairs]
    for bit in bin(_X_ABS)[3:]:
        f = _fp12_sqr(f)
        for i, (p, _) in enumerate(pairs):
            xt, yt = ts[i]
            lam = _fp2_mul(_fp2_scale(_fp2_sqr(xt), 3), _fp2_inv(_fp2_scale(yt, 2)))
            f = _fp12_mul(f, _line(lam, xt, yt, p[0], p[1]))
            x3 = _fp2_sub(_fp2_sqr(lam), _fp2_scale(xt, 2))
            ts[i] = (x3, _fp2_sub(_fp2_mul(lam, _fp2_sub(xt, x3)), yt))
        if bit == '1':
            for i, (p, q) in enumerate(pairs):
                xt, yt = ts[i]
                lam = _fp2_mul(_fp2_sub(q[1], yt), _fp2_inv(_fp2_sub(q[0], xt)))
                f = _fp12_mul(f, _line(lam, xt, yt, p[0], p[1]))
                x3 = _fp2_sub(_fp2_sub(_fp2_sqr(lam), xt), q[0])
                ts[i] = (x3, _fp2_sub(_fp2_mul(lam, _fp2_sub(xt, x3)), yt))
    return f
def _final_exp_is_one(f):
    g = _fp12_mul(_fp12_conj(f), _fp12_inv(f))
    return _fp12_pow(g, _FINAL_EXP_HARD) == _FP12_ONE
_NEG_G2_GEN = (_G2_GEN[0], _fp2_neg(_G2_GEN[1]))
def bls_quicknet_verify(public_key: bytes, round_no: int, signature: bytes) -> bool:
    try:
        if not isinstance(round_no, int) or isinstance(round_no, bool) or (not 0 <= round_no < 1 << 64):
            return False
        pk = _g2_decompress(public_key)
        sig = _g1_decompress(signature)
        if pk is None or sig is None:
            return False
        if not _g2_in_subgroup(pk) or not _g1_in_subgroup(sig):
            return False
        msg = hashlib.sha256(round_no.to_bytes(8, 'big')).digest()
        h = _hash_to_g1(msg)
        if h is None:
            return False
        return _final_exp_is_one(_miller_loop([(sig, _NEG_G2_GEN), (h, pk)]))
    except (ValueError, TypeError, ZeroDivisionError):
        return False
import json, os
here = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(here, "drand.json"), encoding="utf-8"))
PK = "83cf0f2896adee7eb8b5f01fcad3912212c437e0073e911fb90022d3e760183c8c4b450b6a0a6c3ac6a5776a2d1064510d1fec758c921cc22b0e17e63aaf4bcb5ed66304de9cf809bd274ca73bab4af5a6e9c76a4bc09e76eae8991ef5ece45a"
sig = bytes.fromhex(D["signature"])
ok = bls_quicknet_verify(bytes.fromhex(PK), D["round"], sig) and hashlib.sha256(sig).hexdigest() == D["randomness"]
print(("PASS " if ok else "FAIL ") + f" drand.signature: 라운드 {D['round']} BLS 서명(quicknet 공개키 PK)" + (" 맞음, randomness = SHA-256(서명)" if ok else " 불일치"))
print("RESULT", "VERIFIED" if ok else "FAILED")

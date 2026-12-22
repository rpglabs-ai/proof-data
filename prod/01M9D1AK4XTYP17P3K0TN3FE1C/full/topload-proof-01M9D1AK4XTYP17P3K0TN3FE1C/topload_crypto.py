"""Standard-library-only signature verification primitives.

- bls_quicknet_verify: drand quicknet (bls-unchained-g1-rfc9380, BLS12-381 min-signature)
- ed25519_verify: RFC 8032, strict (S < L, canonical encodings, no small-order A/R)
- ecdsa_verify: ECDSA P-256 / P-384 over a precomputed digest
- DER reader, X.509 and CMS parsing, verify_rfc3161
- nitro_attestation: AWS Nitro Enclaves attestation document (CBOR, COSE_Sign1 ES384)

The BLS12-381 11-isogeny coefficients and the G2 generator are copied from
py_ecc (https://github.com/ethereum/py_ecc, MIT License, Copyright (c) 2015
Vitalik Buterin), py_ecc/optimized_bls12_381/constants.py and optimized_curve.py.
The algorithms follow RFC 9380, RFC 8032, SEC 1, RFC 5280, RFC 5652, RFC 3161,
RFC 8949 (CBOR) and RFC 9052 (COSE_Sign1).
"""

from __future__ import annotations

import base64
import datetime as _dt
import hashlib

__all__ = [
    "bls_quicknet_verify",
    "ed25519_verify",
    "ecdsa_verify",
    "DERError",
    "DERNode",
    "der_parse",
    "X509Certificate",
    "parse_certificate",
    "pem_to_der",
    "TimestampError",
    "verify_rfc3161",
    "AttestationError",
    "cbor_decode",
    "nitro_attestation",
]


# ---------------------------------------------------------------------------
# Generic short-Weierstrass Jacobian arithmetic
# ---------------------------------------------------------------------------

class _PrimeField:
    __slots__ = ("p",)

    def __init__(self, p):
        self.p = p

    def add(self, a, b):
        return (a + b) % self.p

    def sub(self, a, b):
        return (a - b) % self.p

    def mul(self, a, b):
        return a * b % self.p

    def sqr(self, a):
        return a * a % self.p

    def inv(self, a):
        return pow(a, -1, self.p)

    def small(self, k):
        return k % self.p

    def is_zero(self, a):
        return a == 0

    zero = 0
    one = 1


def _jac_double(F, a, P):
    X, Y, Z = P
    if F.is_zero(Z) or F.is_zero(Y):
        return (F.one, F.one, F.zero)
    YY = F.sqr(Y)
    S = F.mul(F.small(4), F.mul(X, YY))
    M = F.mul(F.small(3), F.sqr(X))
    if a is not None:
        M = F.add(M, F.mul(a, F.sqr(F.sqr(Z))))
    X3 = F.sub(F.sqr(M), F.add(S, S))
    Y3 = F.sub(F.mul(M, F.sub(S, X3)), F.mul(F.small(8), F.sqr(YY)))
    Z3 = F.mul(F.small(2), F.mul(Y, Z))
    return (X3, Y3, Z3)


def _jac_add(F, a, P, Q):
    X1, Y1, Z1 = P
    X2, Y2, Z2 = Q
    if F.is_zero(Z1):
        return Q
    if F.is_zero(Z2):
        return P
    Z1Z1 = F.sqr(Z1)
    Z2Z2 = F.sqr(Z2)
    U1 = F.mul(X1, Z2Z2)
    U2 = F.mul(X2, Z1Z1)
    S1 = F.mul(Y1, F.mul(Z2, Z2Z2))
    S2 = F.mul(Y2, F.mul(Z1, Z1Z1))
    H = F.sub(U2, U1)
    R = F.sub(S2, S1)
    if F.is_zero(H):
        if F.is_zero(R):
            return _jac_double(F, a, P)
        return (F.one, F.one, F.zero)
    HH = F.sqr(H)
    HHH = F.mul(H, HH)
    V = F.mul(U1, HH)
    X3 = F.sub(F.sub(F.sqr(R), HHH), F.add(V, V))
    Y3 = F.sub(F.mul(R, F.sub(V, X3)), F.mul(S1, HHH))
    Z3 = F.mul(H, F.mul(Z1, Z2))
    return (X3, Y3, Z3)


def _jac_mul(F, a, P, k):
    R = (F.one, F.one, F.zero)
    for bit in bin(k)[2:]:
        R = _jac_double(F, a, R)
        if bit == "1":
            R = _jac_add(F, a, R, P)
    return R


def _jac_to_affine(F, P):
    X, Y, Z = P
    if F.is_zero(Z):
        return None
    zi = F.inv(Z)
    zi2 = F.sqr(zi)
    return (F.mul(X, zi2), F.mul(Y, F.mul(zi2, zi)))


# ---------------------------------------------------------------------------
# BLS12-381
# ---------------------------------------------------------------------------

_P = 0x1A0111EA397FE69A4B1BA7B6434BACD764774B84F38512BF6730D2A0F6B0F6241EABFFFEB153FFFFB9FEFFFFFFFFAAAB
_R = 0x73EDA753299D7D483339D80809A1D80553BDA402FFFE5BFEFFFFFFFF00000001
_X_ABS = 0xD201000000010000  # |x|, x is negative
_H_EFF_G1 = 0xD201000000010001
_HALF_P = (_P - 1) // 2
_FP = _PrimeField(_P)


def _fp2_add(a, b):
    return ((a[0] + b[0]) % _P, (a[1] + b[1]) % _P)


def _fp2_sub(a, b):
    return ((a[0] - b[0]) % _P, (a[1] - b[1]) % _P)


def _fp2_neg(a):
    return (-a[0] % _P, -a[1] % _P)


def _fp2_mul(a, b):
    a0, a1 = a
    b0, b1 = b
    t0 = a0 * b0
    t1 = a1 * b1
    return ((t0 - t1) % _P, ((a0 + a1) * (b0 + b1) - t0 - t1) % _P)


def _fp2_sqr(a):
    a0, a1 = a
    return ((a0 + a1) * (a0 - a1) % _P, 2 * a0 * a1 % _P)


def _fp2_inv(a):
    a0, a1 = a
    t = pow((a0 * a0 + a1 * a1) % _P, -1, _P)
    return (a0 * t % _P, -a1 * t % _P)


def _fp2_mul_xi(a):  # * (1 + u)
    a0, a1 = a
    return ((a0 - a1) % _P, (a0 + a1) % _P)


def _fp2_scale(a, k):
    return (a[0] * k % _P, a[1] * k % _P)


def _fp2_pow(a, e):
    r = (1, 0)
    for bit in bin(e)[2:]:
        r = _fp2_sqr(r)
        if bit == "1":
            r = _fp2_mul(r, a)
    return r


class _Fp2Field:
    zero = (0, 0)
    one = (1, 0)
    add = staticmethod(_fp2_add)
    sub = staticmethod(_fp2_sub)
    mul = staticmethod(_fp2_mul)
    sqr = staticmethod(_fp2_sqr)
    inv = staticmethod(_fp2_inv)

    @staticmethod
    def small(k):
        return (k % _P, 0)

    @staticmethod
    def is_zero(a):
        return a == (0, 0)


_FP2 = _Fp2Field()

# Fp6 = Fp2[v]/(v^3 - (1+u)), Fp12 = Fp6[w]/(w^2 - v)
_FP2_ZERO = (0, 0)
_FP6_ZERO = (_FP2_ZERO, _FP2_ZERO, _FP2_ZERO)
_FP6_ONE = ((1, 0), _FP2_ZERO, _FP2_ZERO)
_FP12_ONE = (_FP6_ONE, _FP6_ZERO)


def _fp6_add(a, b):
    return (_fp2_add(a[0], b[0]), _fp2_add(a[1], b[1]), _fp2_add(a[2], b[2]))


def _fp6_sub(a, b):
    return (_fp2_sub(a[0], b[0]), _fp2_sub(a[1], b[1]), _fp2_sub(a[2], b[2]))


def _fp6_neg(a):
    return (_fp2_neg(a[0]), _fp2_neg(a[1]), _fp2_neg(a[2]))


def _fp6_mul(a, b):
    a0, a1, a2 = a
    b0, b1, b2 = b
    t0 = _fp2_mul(a0, b0)
    t1 = _fp2_mul(a1, b1)
    t2 = _fp2_mul(a2, b2)
    c0 = _fp2_add(t0, _fp2_mul_xi(_fp2_sub(_fp2_sub(_fp2_mul(_fp2_add(a1, a2), _fp2_add(b1, b2)), t1), t2)))
    c1 = _fp2_add(_fp2_sub(_fp2_sub(_fp2_mul(_fp2_add(a0, a1), _fp2_add(b0, b1)), t0), t1), _fp2_mul_xi(t2))
    c2 = _fp2_add(_fp2_sub(_fp2_sub(_fp2_mul(_fp2_add(a0, a2), _fp2_add(b0, b2)), t0), t2), t1)
    return (c0, c1, c2)


def _fp6_mul_v(a):
    return (_fp2_mul_xi(a[2]), a[0], a[1])


def _fp6_inv(a):
    c0, c1, c2 = a
    A = _fp2_sub(_fp2_sqr(c0), _fp2_mul_xi(_fp2_mul(c1, c2)))
    B = _fp2_sub(_fp2_mul_xi(_fp2_sqr(c2)), _fp2_mul(c0, c1))
    C = _fp2_sub(_fp2_sqr(c1), _fp2_mul(c0, c2))
    F = _fp2_add(_fp2_mul(c0, A), _fp2_mul_xi(_fp2_add(_fp2_mul(c2, B), _fp2_mul(c1, C))))
    Fi = _fp2_inv(F)
    return (_fp2_mul(A, Fi), _fp2_mul(B, Fi), _fp2_mul(C, Fi))


def _fp12_mul(a, b):
    a0, a1 = a
    b0, b1 = b
    t0 = _fp6_mul(a0, b0)
    t1 = _fp6_mul(a1, b1)
    c1 = _fp6_sub(_fp6_sub(_fp6_mul(_fp6_add(a0, a1), _fp6_add(b0, b1)), t0), t1)
    return (_fp6_add(t0, _fp6_mul_v(t1)), c1)


def _fp12_sqr(a):
    a0, a1 = a
    t = _fp6_mul(a0, a1)
    c0 = _fp6_sub(_fp6_sub(_fp6_mul(_fp6_add(a0, a1), _fp6_add(a0, _fp6_mul_v(a1))), t), _fp6_mul_v(t))
    return (c0, _fp6_add(t, t))


def _fp12_conj(a):
    return (a[0], _fp6_neg(a[1]))


def _fp12_inv(a):
    a0, a1 = a
    t = _fp6_inv(_fp6_sub(_fp6_mul(a0, a0), _fp6_mul_v(_fp6_mul(a1, a1))))
    return (_fp6_mul(a0, t), _fp6_neg(_fp6_mul(a1, t)))


def _fp12_pow(a, e):
    r = _FP12_ONE
    for bit in bin(e)[2:]:
        r = _fp12_sqr(r)
        if bit == "1":
            r = _fp12_mul(r, a)
    return r


# (p^12 - 1)/r = (p^6 - 1) * ((p^6 + 1)/r)
_FINAL_EXP_HARD = (_P ** 6 + 1) // _R

# 11-isogeny E' -> E (RFC 9380 section 8.8.1, 'ISO_11' constants from py_ecc), index = degree
_ISO_A = 0x144698a3b8e9433d693a02c96d4982b0ea985383ee66a8d8e8981aefd881ac98936f8da0e0f97f5cf428082d584c1d
_ISO_B = 0x12e2908d11688030018b12e8753eee3b2016c1f0f24f4070a0b9c14fcef35ef55a23215a316ceaa5d1cc48e98e172be0
_ISO_X_NUMERATOR = (
    0x11a05f2b1e833340b809101dd99815856b303e88a2d7005ff2627b56cdb4e2c85610c2d5f2e62d6eaeac1662734649b7,
    0x17294ed3e943ab2f0588bab22147a81c7c17e75b2f6a8417f565e33c70d1e86b4838f2a6f318c356e834eef1b3cb83bb,
    0xd54005db97678ec1d1048c5d10a9a1bce032473295983e56878e501ec68e25c958c3e3d2a09729fe0179f9dac9edcb0,
    0x1778e7166fcc6db74e0609d307e55412d7f5e4656a8dbf25f1b33289f1b330835336e25ce3107193c5b388641d9b6861,
    0xe99726a3199f4436642b4b3e4118e5499db995a1257fb3f086eeb65982fac18985a286f301e77c451154ce9ac8895d9,
    0x1630c3250d7313ff01d1201bf7a74ab5db3cb17dd952799b9ed3ab9097e68f90a0870d2dcae73d19cd13c1c66f652983,
    0xd6ed6553fe44d296a3726c38ae652bfb11586264f0f8ce19008e218f9c86b2a8da25128c1052ecaddd7f225a139ed84,
    0x17b81e7701abdbe2e8743884d1117e53356de5ab275b4db1a682c62ef0f2753339b7c8f8c8f475af9ccb5618e3f0c88e,
    0x80d3cf1f9a78fc47b90b33563be990dc43b756ce79f5574a2c596c928c5d1de4fa295f296b74e956d71986a8497e317,
    0x169b1f8e1bcfa7c42e0c37515d138f22dd2ecb803a0c5c99676314baf4bb1b7fa3190b2edc0327797f241067be390c9e,
    0x10321da079ce07e272d8ec09d2565b0dfa7dccdde6787f96d50af36003b14866f69b771f8c285decca67df3f1605fb7b,
    0x6e08c248e260e70bd1e962381edee3d31d79d7e22c837bc23c0bf1bc24c6b68c24b1b80b64d391fa9c8ba2e8ba2d229,
)
_ISO_X_DENOMINATOR = (
    0x8ca8d548cff19ae18b2e62f4bd3fa6f01d5ef4ba35b48ba9c9588617fc8ac62b558d681be343df8993cf9fa40d21b1c,
    0x12561a5deb559c4348b4711298e536367041e8ca0cf0800c0126c2588c48bf5713daa8846cb026e9e5c8276ec82b3bff,
    0xb2962fe57a3225e8137e629bff2991f6f89416f5a718cd1fca64e00b11aceacd6a3d0967c94fedcfcc239ba5cb83e19,
    0x3425581a58ae2fec83aafef7c40eb545b08243f16b1655154cca8abc28d6fd04976d5243eecf5c4130de8938dc62cd8,
    0x13a8e162022914a80a6f1d5f43e7a07dffdfc759a12062bb8d6b44e833b306da9bd29ba81f35781d539d395b3532a21e,
    0xe7355f8e4e667b955390f7f0506c6e9395735e9ce9cad4d0a43bcef24b8982f7400d24bc4228f11c02df9a29f6304a5,
    0x772caacf16936190f3e0c63e0596721570f5799af53a1894e2e073062aede9cea73b3538f0de06cec2574496ee84a3a,
    0x14a7ac2a9d64a8b230b3f5b074cf01996e7f63c21bca68a81996e1cdf9822c580fa5b9489d11e2d311f7d99bbdcc5a5e,
    0xa10ecf6ada54f825e920b3dafc7a3cce07f8d1d7161366b74100da67f39883503826692abba43704776ec3a79a1d641,
    0x95fc13ab9e92ad4476d6e3eb3a56680f682b4ee96f7d03776df533978f31c1593174e4b4b7865002d6384d168ecdd0a,
    0x1,
)
_ISO_Y_NUMERATOR = (
    0x90d97c81ba24ee0259d1f094980dcfa11ad138e48a869522b52af6c956543d3cd0c7aee9b3ba3c2be9845719707bb33,
    0x134996a104ee5811d51036d776fb46831223e96c254f383d0f906343eb67ad34d6c56711962fa8bfe097e75a2e41c696,
    0xcc786baa966e66f4a384c86a3b49942552e2d658a31ce2c344be4b91400da7d26d521628b00523b8dfe240c72de1f6,
    0x1f86376e8981c217898751ad8746757d42aa7b90eeb791c09e4a3ec03251cf9de405aba9ec61deca6355c77b0e5f4cb,
    0x8cc03fdefe0ff135caf4fe2a21529c4195536fbe3ce50b879833fd221351adc2ee7f8dc099040a841b6daecf2e8fedb,
    0x16603fca40634b6a2211e11db8f0a6a074a7d0d4afadb7bd76505c3d3ad5544e203f6326c95a807299b23ab13633a5f0,
    0x4ab0b9bcfac1bbcb2c977d027796b3ce75bb8ca2be184cb5231413c4d634f3747a87ac2460f415ec961f8855fe9d6f2,
    0x987c8d5333ab86fde9926bd2ca6c674170a05bfe3bdd81ffd038da6c26c842642f64550fedfe935a15e4ca31870fb29,
    0x9fc4018bd96684be88c9e221e4da1bb8f3abd16679dc26c1e8b6e6a1f20cabe69d65201c78607a360370e577bdba587,
    0xe1bba7a1186bdb5223abde7ada14a23c42a0ca7915af6fe06985e7ed1e4d43b9b3f7055dd4eba6f2bafaaebca731c30,
    0x19713e47937cd1be0dfd0b8f1d43fb93cd2fcbcb6caf493fd1183e416389e61031bf3a5cce3fbafce813711ad011c132,
    0x18b46a908f36f6deb918c143fed2edcc523559b8aaf0c2462e6bfe7f911f643249d9cdf41b44d606ce07c8a4d0074d8e,
    0xb182cac101b9399d155096004f53f447aa7b12a3426b08ec02710e807b4633f06c851c1919211f20d4c04f00b971ef8,
    0x245a394ad1eca9b72fc00ae7be315dc757b3b080d4c158013e6632d3c40659cc6cf90ad1c232a6442d9d3f5db980133,
    0x5c129645e44cf1102a159f748c4a3fc5e673d81d7e86568d9ab0f5d396a7ce46ba1049b6579afb7866b1e715475224b,
    0x15e6be4e990f03ce4ea50b3b42df2eb5cb181d8f84965a3957add4fa95af01b2b665027efec01c7704b456be69c8b604,
)
_ISO_Y_DENOMINATOR = (
    0x16112c4c3a9c98b252181140fad0eae9601a6de578980be6eec3232b5be72e7a07f3688ef60c206d01479253b03663c1,
    0x1962d75c2381201e1a0cbd6c43c348b885c84ff731c4d59ca4a10356f453e01f78a4260763529e3532f6102c2e49a03d,
    0x58df3306640da276faaae7d6e8eb15778c4855551ae7f310c35a5dd279cd2eca6757cd636f96f891e2538b53dbf67f2,
    0x16b7d288798e5395f20d23bf89edb4d1d115c5dbddbcd30e123da489e726af41727364f2c28297ada8d26d98445f5416,
    0xbe0e079545f43e4b00cc912f8228ddcc6d19c9f0f69bbb0542eda0fc9dec916a20b15dc0fd2ededda39142311a5001d,
    0x8d9e5297186db2d9fb266eaac783182b70152c65550d881c5ecd87b6f0f5a6449f38db9dfa9cce202c6477faaf9b7ac,
    0x166007c08a99db2fc3ba8734ace9824b5eecfdfa8d0cf8ef5dd365bc400a0051d5fa9c01a58b1fb93d1a1399126a775c,
    0x16a3ef08be3ea7ea03bcddfabba6ff6ee5a4375efa1f4fd7feb34fd206357132b920f5b00801dee460ee415a15812ed9,
    0x1866c8ed336c61231a1be54fd1d74cc4f9fb0ce4c6af5920abc5750c4bf39b4852cfe2f7bb9248836b233d9d55535d4a,
    0x167a55cda70a6e1cea820597d94a84903216f763e13d87bb5308592e7ea7d4fbc7385ea3d529b35e346ef48bb8913f55,
    0x4d2f259eea405bd48f010a01ad2911d9c6dd039bb61a6290e591b36e636a5c871a5c29f4f83060400f8b49cba8f6aa8,
    0xaccbb67481d033ff5852c1e48c50c477f94ff8aefce42d28c0f9a88cea7913516f968986f7ebbea9684b529e2561092,
    0xad6b9514c767fe3c3613144b45f1496543346d98adf02267d5ceef9a00d9b8693000763e3b90ac11e99b138573345cc,
    0x2660400eb2e4f3b628bdd0d53cd76f2bf565b94e72927c1cb748df27942480e420517bd8714cc80d1fadc1326ed06f7,
    0xe0fa1d816ddc03e6b24255e0d7819c171c40f65e273b853324efcd6356caa205ca2f570f13497804415473a1d634b8f,
    0x1,
)

# G2 generator (x = x0 + x1*u, y = y0 + y1*u)
_G2_GEN = (
    (0x24aa2b2f08f0a91260805272dc51051c6e47ad4fa403b02b4510b647ae3d1770bac0326a805bbefd48056c8c121bdb8,
     0x13e02b6052719f607dacd3a088274f65596bd0d09920b61ab5da61bbdc7f5049334cf11213945d57e5ac7d055d042b7e),
    (0xce5d527727d6e118cc9cdc6da2e351aadfd9baa8cbdd3a76d429a695160d12c923ac9cc3baca289e193548608b82801,
     0x606c4a02ea734cc32acd2b02bc28b99cb3e287e85a763af267492ab572e99ab3f370d275cec1da1aaa9075ff05f79be),
)


def _fp_sqrt(a):
    y = pow(a, (_P + 1) // 4, _P)
    return y if y * y % _P == a % _P else None


def _fp2_sqrt(a):
    # p = 3 mod 4: Algorithm 9 of eprint 2012/685, result checked by squaring
    a1 = _fp2_pow(a, (_P - 3) // 4)
    alpha = _fp2_mul(_fp2_sqr(a1), a)
    x0 = _fp2_mul(a1, a)
    if alpha == (_P - 1, 0):
        x = _fp2_mul((0, 1), x0)
    else:
        b = _fp2_pow(_fp2_add((1, 0), alpha), (_P - 1) // 2)
        x = _fp2_mul(b, x0)
    return x if _fp2_sqr(x) == a else None


def _g1_decompress(data):
    if not isinstance(data, (bytes, bytearray)) or len(data) != 48:
        return None
    flags = data[0] >> 5
    if not flags & 4 or flags & 2:  # must be compressed, infinity rejected
        return None
    x = int.from_bytes(bytes([data[0] & 0x1F]) + bytes(data[1:]), "big")
    if x >= _P:
        return None
    y = _fp_sqrt((x * x * x + 4) % _P)
    if y is None:
        return None
    if (y > _HALF_P) != bool(flags & 1):
        y = _P - y
    return (x, y)


def _g2_decompress(data):
    if not isinstance(data, (bytes, bytearray)) or len(data) != 96:
        return None
    flags = data[0] >> 5
    if not flags & 4 or flags & 2:
        return None
    x1 = int.from_bytes(bytes([data[0] & 0x1F]) + bytes(data[1:48]), "big")
    x0 = int.from_bytes(bytes(data[48:96]), "big")
    if x0 >= _P or x1 >= _P:
        return None
    x = (x0, x1)
    y = _fp2_sqrt(_fp2_add(_fp2_mul(_fp2_sqr(x), x), (4, 4)))
    if y is None:
        return None
    larger = y[1] > _HALF_P if y[1] != 0 else y[0] > _HALF_P
    if larger != bool(flags & 1):
        y = _fp2_neg(y)
    return (x, y)


def _g1_in_subgroup(pt):
    return _FP.is_zero(_jac_mul(_FP, None, (pt[0], pt[1], 1), _R)[2])


def _g2_in_subgroup(pt):
    return _FP2.is_zero(_jac_mul(_FP2, None, (pt[0], pt[1], (1, 0)), _R)[2])


def _expand_message_xmd(msg, dst, length):
    if len(dst) > 255:
        raise ValueError("dst too long")
    ell = -(-length // 32)
    dst_prime = dst + bytes([len(dst)])
    b0 = hashlib.sha256(b"\x00" * 64 + msg + length.to_bytes(2, "big") + b"\x00" + dst_prime).digest()
    b = hashlib.sha256(b0 + b"\x01" + dst_prime).digest()
    out = b
    for i in range(2, ell + 1):
        b = hashlib.sha256(bytes(x ^ y for x, y in zip(b0, b)) + bytes([i]) + dst_prime).digest()
        out += b
    return out[:length]


def _poly(coeffs, x):
    acc = 0
    for c in reversed(coeffs):
        acc = (acc * x + c) % _P
    return acc


def _map_to_g1(u):
    # simplified SWU onto E': y^2 = x^3 + A'x + B', then the 11-isogeny to E
    A, B, Z = _ISO_A, _ISO_B, 11
    zu2 = Z * u * u % _P
    tv1 = (zu2 * zu2 + zu2) % _P
    if tv1 == 0:
        x1 = B * pow(Z * A, -1, _P) % _P
    else:
        x1 = (-B) * pow(A, -1, _P) * (1 + pow(tv1, -1, _P)) % _P
    gx1 = (x1 * x1 * x1 + A * x1 + B) % _P
    y = _fp_sqrt(gx1)
    if y is not None:
        x = x1
    else:
        x = zu2 * x1 % _P
        y = _fp_sqrt((x * x * x + A * x + B) % _P)
    if (u & 1) != (y & 1):
        y = _P - y
    xn = _poly(_ISO_X_NUMERATOR, x)
    xd = _poly(_ISO_X_DENOMINATOR, x)
    yn = _poly(_ISO_Y_NUMERATOR, x)
    yd = _poly(_ISO_Y_DENOMINATOR, x)
    return (xn * pow(xd, -1, _P) % _P, y * yn * pow(yd, -1, _P) % _P, 1)


_QUICKNET_DST = b"BLS_SIG_BLS12381G1_XMD:SHA-256_SSWU_RO_NUL_"


def _hash_to_g1(msg, dst=_QUICKNET_DST):
    uniform = _expand_message_xmd(msg, dst, 128)
    u0 = int.from_bytes(uniform[:64], "big") % _P
    u1 = int.from_bytes(uniform[64:], "big") % _P
    q = _jac_add(_FP, None, _map_to_g1(u0), _map_to_g1(u1))
    return _jac_to_affine(_FP, _jac_mul(_FP, None, q, _H_EFF_G1))


def _line(lam, xt, yt, xp, yp):
    # line through T on the twist, untwisted (x/w^2, y/w^3), evaluated at P, times w^3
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
        if bit == "1":
            for i, (p, q) in enumerate(pairs):
                xt, yt = ts[i]
                lam = _fp2_mul(_fp2_sub(q[1], yt), _fp2_inv(_fp2_sub(q[0], xt)))
                f = _fp12_mul(f, _line(lam, xt, yt, p[0], p[1]))
                x3 = _fp2_sub(_fp2_sub(_fp2_sqr(lam), xt), q[0])
                ts[i] = (x3, _fp2_sub(_fp2_mul(lam, _fp2_sub(xt, x3)), yt))
    # x < 0 would conjugate f; irrelevant because only "== 1" is tested
    return f


def _final_exp_is_one(f):
    g = _fp12_mul(_fp12_conj(f), _fp12_inv(f))
    return _fp12_pow(g, _FINAL_EXP_HARD) == _FP12_ONE


_NEG_G2_GEN = (_G2_GEN[0], _fp2_neg(_G2_GEN[1]))


def bls_quicknet_verify(public_key: bytes, round_no: int, signature: bytes) -> bool:
    """drand quicknet: e(sig, g2) == e(H(sha256(round_be8)), pk)."""
    try:
        if not isinstance(round_no, int) or isinstance(round_no, bool) or not 0 <= round_no < 1 << 64:
            return False
        pk = _g2_decompress(public_key)
        sig = _g1_decompress(signature)
        if pk is None or sig is None:
            return False
        if not _g2_in_subgroup(pk) or not _g1_in_subgroup(sig):
            return False
        msg = hashlib.sha256(round_no.to_bytes(8, "big")).digest()
        h = _hash_to_g1(msg)
        if h is None:
            return False
        return _final_exp_is_one(_miller_loop([(sig, _NEG_G2_GEN), (h, pk)]))
    except (ValueError, TypeError, ZeroDivisionError):
        return False


# ---------------------------------------------------------------------------
# Ed25519 (RFC 8032), strict
# ---------------------------------------------------------------------------

_ED_P = 2 ** 255 - 19
_ED_L = 2 ** 252 + 27742317777372353535851937790883648493
_ED_D = -121665 * pow(121666, -1, _ED_P) % _ED_P
_ED_SQRT_M1 = pow(2, (_ED_P - 1) // 4, _ED_P)


def _ed_add(P, Q):
    X1, Y1, Z1, T1 = P
    X2, Y2, Z2, T2 = Q
    p = _ED_P
    A = (Y1 - X1) * (Y2 - X2) % p
    B = (Y1 + X1) * (Y2 + X2) % p
    C = 2 * _ED_D * T1 * T2 % p
    D = 2 * Z1 * Z2 % p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % p, G * H % p, F * G % p, E * H % p)


def _ed_mul(P, k):
    R = (0, 1, 1, 0)
    for bit in bin(k)[2:]:
        R = _ed_add(R, R)
        if bit == "1":
            R = _ed_add(R, P)
    return R


def _ed_is_identity(P):
    X, Y, Z, _ = P
    return X % _ED_P == 0 and (Y - Z) % _ED_P == 0


def _ed_decode(b):
    if len(b) != 32:
        return None
    v = int.from_bytes(b, "little")
    sign = v >> 255
    y = v & ((1 << 255) - 1)
    if y >= _ED_P:
        return None
    p = _ED_P
    u = (y * y - 1) % p
    w = (_ED_D * y * y + 1) % p
    x2 = u * pow(w, -1, p) % p
    x = pow(x2, (p + 3) // 8, p)
    if x * x % p != x2:
        x = x * _ED_SQRT_M1 % p
        if x * x % p != x2:
            return None
    if x == 0 and sign:
        return None
    if x & 1 != sign:
        x = p - x
    return (x, y, 1, x * y % p)


def _ed_encode(P):
    X, Y, Z, _ = P
    zi = pow(Z, -1, _ED_P)
    x = X * zi % _ED_P
    y = Y * zi % _ED_P
    return (y | (x & 1) << 255).to_bytes(32, "little")


_ED_BY = 4 * pow(5, -1, _ED_P) % _ED_P
_ED_B = _ed_decode(_ED_BY.to_bytes(32, "little"))


def _ed_small_order(P):
    return _ed_is_identity(_ed_mul(P, 8))


def ed25519_verify(public_key: bytes, message: bytes, signature: bytes) -> bool:
    try:
        public_key = bytes(public_key)
        signature = bytes(signature)
        message = bytes(message)
        if len(public_key) != 32 or len(signature) != 64:
            return False
        r_bytes = signature[:32]
        s = int.from_bytes(signature[32:], "little")
        if s >= _ED_L:
            return False
        A = _ed_decode(public_key)
        R = _ed_decode(r_bytes)
        if A is None or R is None:
            return False
        if _ed_small_order(A) or _ed_small_order(R):
            return False
        h = int.from_bytes(hashlib.sha512(r_bytes + public_key + message).digest(), "little") % _ED_L
        neg_a = (-A[0] % _ED_P, A[1], A[2], -A[3] % _ED_P)
        check = _ed_add(_ed_mul(_ED_B, s), _ed_mul(neg_a, h))
        return _ed_encode(check) == r_bytes
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# DER reader
# ---------------------------------------------------------------------------

class DERError(ValueError):
    pass


class DERNode:
    __slots__ = ("tag", "raw", "value")

    def __init__(self, tag, raw, value):
        self.tag = tag
        self.raw = raw
        self.value = value

    @property
    def constructed(self):
        return bool(self.tag & 0x20)

    def children(self):
        if not self.constructed:
            raise DERError("primitive element has no children")
        out = []
        pos = 0
        while pos < len(self.value):
            node, pos = _der_read(self.value, pos)
            out.append(node)
        return out

    def expect(self, tag):
        if self.tag != tag:
            raise DERError(f"expected tag 0x{tag:02x}, got 0x{self.tag:02x}")
        return self

    def as_int(self):
        self.expect(0x02)
        v = self.value
        if not v:
            raise DERError("empty INTEGER")
        if len(v) > 1 and ((v[0] == 0 and v[1] < 0x80) or (v[0] == 0xFF and v[1] >= 0x80)):
            raise DERError("non-minimal INTEGER")
        return int.from_bytes(v, "big", signed=True)

    def as_oid(self):
        self.expect(0x06)
        v = self.value
        if not v or v[-1] & 0x80:
            raise DERError("bad OID")
        arcs = []
        acc = 0
        start = True
        for b in v:
            if start and b == 0x80:
                raise DERError("non-minimal OID arc")
            acc = (acc << 7) | (b & 0x7F)
            start = not b & 0x80
            if start:
                arcs.append(acc)
                acc = 0
        first = arcs[0]
        head = [0, first] if first < 40 else [1, first - 40] if first < 80 else [2, first - 80]
        return ".".join(str(a) for a in head + arcs[1:])

    def as_octets(self):
        return self.expect(0x04).value

    def as_bits(self):
        v = self.expect(0x03).value
        if not v or v[0] != 0:
            raise DERError("BIT STRING with unused bits")
        return v[1:]

    def as_bool(self):
        v = self.expect(0x01).value
        if v not in (b"\x00", b"\xff"):
            raise DERError("bad BOOLEAN")
        return v == b"\xff"


def _der_read(data, pos):
    n = len(data)
    if pos + 2 > n:
        raise DERError("truncated header")
    tag = data[pos]
    if tag & 0x1F == 0x1F:
        raise DERError("high tag numbers unsupported")
    l0 = data[pos + 1]
    hdr = pos + 2
    if l0 < 0x80:
        length = l0
    elif l0 == 0x80:
        raise DERError("indefinite length")
    else:
        k = l0 & 0x7F
        if k > 4 or hdr + k > n:
            raise DERError("bad length")
        lb = data[hdr:hdr + k]
        if lb[0] == 0:
            raise DERError("non-minimal length")
        length = int.from_bytes(lb, "big")
        if length < 0x80:
            raise DERError("non-minimal length")
        hdr += k
    end = hdr + length
    if end > n:
        raise DERError("truncated value")
    return DERNode(tag, bytes(data[pos:end]), bytes(data[hdr:end])), end


def der_parse(data: bytes) -> DERNode:
    node, end = _der_read(bytes(data), 0)
    if end != len(data):
        raise DERError("trailing data")
    return node


def _parse_time(node):
    s = node.value.decode("ascii")
    if node.tag == 0x17:
        if len(s) != 13 or not s.endswith("Z") or not s[:12].isdigit():
            raise DERError("bad UTCTime")
        yy = int(s[:2])
        s = ("19" if yy >= 50 else "20") + s
        frac = ""
    elif node.tag == 0x18:
        if not s.endswith("Z") or len(s) < 15 or not s[:14].isdigit():
            raise DERError("bad GeneralizedTime")
        frac = s[14:-1]
        if frac:
            if frac[0] != "." or len(frac) < 2 or not frac[1:].isdigit() or frac[-1] == "0":
                raise DERError("bad fractional seconds")
            frac = frac[1:]
    else:
        raise DERError("not a time")
    base = _dt.datetime(int(s[0:4]), int(s[4:6]), int(s[6:8]), int(s[8:10]), int(s[10:12]),
                        int(s[12:14]), tzinfo=_dt.timezone.utc)
    return base, frac


_NAME_OIDS = {"2.5.4.3": "CN", "2.5.4.6": "C", "2.5.4.7": "L", "2.5.4.8": "ST",
              "2.5.4.10": "O", "2.5.4.11": "OU", "2.5.4.5": "serialNumber"}


def _name_to_str(name_node):
    parts = []
    for rdn in name_node.expect(0x30).children():
        for atv in rdn.expect(0x31).children():
            oid_node, val = atv.expect(0x30).children()
            oid = oid_node.as_oid()
            enc = "utf-16-be" if val.tag == 0x1E else "utf-8"
            parts.append(f"{_NAME_OIDS.get(oid, oid)}={val.value.decode(enc, 'replace')}")
    return ", ".join(parts)


# ---------------------------------------------------------------------------
# ECDSA P-256 / P-384
# ---------------------------------------------------------------------------

_EC_CURVES = {
    "P-256": dict(
        oid="1.2.840.10045.3.1.7",
        p=2 ** 256 - 2 ** 224 + 2 ** 192 + 2 ** 96 - 1,
        b=0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B,
        gx=0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
        gy=0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5,
        n=0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551,
    ),
    "P-384": dict(
        oid="1.3.132.0.34",
        p=2 ** 384 - 2 ** 128 - 2 ** 96 + 2 ** 32 - 1,
        b=0xB3312FA7E23EE7E4988E056BE3F82D19181D9C6EFE8141120314088F5013875AC656398D8A2ED19D2A85C8EDD3EC2AEF,
        gx=0xAA87CA22BE8B05378EB1C71EF320AD746E1D3B628BA79B9859F741E082542A385502F25DBF55296C3A545E3872760AB7,
        gy=0x3617DE4A96262C6F5D9E98BF9292DC29F8F41DBD289A147CE9DA3113B5F0B8C00A60B1CE1D7E819D7A431D7C90EA0E5F,
        n=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFC7634D81F4372DDF581A0DB248B0A77AECEC196ACCC52973,
    ),
}
_OID_EC_PUBLIC_KEY = "1.2.840.10045.2.1"


def _spki_ec_point(spki_der):
    spki = der_parse(spki_der).expect(0x30)
    alg, key = spki.children()
    alg_children = alg.expect(0x30).children()
    if len(alg_children) != 2 or alg_children[0].as_oid() != _OID_EC_PUBLIC_KEY:
        raise DERError("not an EC public key")
    curve_oid = alg_children[1].as_oid()
    curve = next((name for name, c in _EC_CURVES.items() if c["oid"] == curve_oid), None)
    if curve is None:
        raise DERError("unsupported curve")
    return curve, key.as_bits()


def _parse_ecdsa_sig(sig_der):
    seq = der_parse(sig_der).expect(0x30).children()
    if len(seq) != 2:
        raise DERError("bad ECDSA signature")
    return seq[0].as_int(), seq[1].as_int()


def ecdsa_verify(curve: str, public_key_spki_der: bytes, digest: bytes, signature_der: bytes) -> bool:
    try:
        c = _EC_CURVES.get(curve)
        if c is None:
            return False
        spki_curve, point = _spki_ec_point(bytes(public_key_spki_der))
        if spki_curve != curve:
            return False
        p, n = c["p"], c["n"]
        size = (p.bit_length() + 7) // 8
        if len(point) != 1 + 2 * size or point[0] != 4:
            return False
        qx = int.from_bytes(point[1:1 + size], "big")
        qy = int.from_bytes(point[1 + size:], "big")
        a = p - 3
        if qx >= p or qy >= p or (qy * qy - (qx * qx * qx + a * qx + c["b"])) % p != 0:
            return False
        r, s = _parse_ecdsa_sig(bytes(signature_der))
        if not (1 <= r < n and 1 <= s < n):
            return False
        digest = bytes(digest)
        e = int.from_bytes(digest, "big")
        excess = 8 * len(digest) - n.bit_length()
        if excess > 0:
            e >>= excess
        F = _PrimeField(p)
        w = pow(s, -1, n)
        u1 = e * w % n
        u2 = r * w % n
        X = _jac_add(F, a, _jac_mul(F, a, (c["gx"], c["gy"], 1), u1), _jac_mul(F, a, (qx, qy, 1), u2))
        aff = _jac_to_affine(F, X)
        return aff is not None and aff[0] % n == r
    except (DERError, ValueError, TypeError, UnicodeDecodeError):
        return False


# ---------------------------------------------------------------------------
# X.509
# ---------------------------------------------------------------------------

_OID_EKU = "2.5.29.37"
_OID_SKI = "2.5.29.14"
_OID_TIMESTAMPING = "1.3.6.1.5.5.7.3.8"
_SIG_ALG_HASH = {
    "1.2.840.10045.4.3.2": "sha256",
    "1.2.840.10045.4.3.3": "sha384",
    "1.2.840.10045.4.3.4": "sha512",
}
_DIGEST_OIDS = {
    "2.16.840.1.101.3.4.2.1": "sha256",
    "2.16.840.1.101.3.4.2.2": "sha384",
    "2.16.840.1.101.3.4.2.3": "sha512",
}


def pem_to_der(pem: str) -> list:
    out = []
    body = None
    for line in pem.splitlines():
        line = line.strip()
        if line == "-----BEGIN CERTIFICATE-----":
            body = []
        elif line == "-----END CERTIFICATE-----" and body is not None:
            out.append(base64.b64decode("".join(body), validate=True))
            body = None
        elif body is not None:
            body.append(line)
    return out


def _alg_oid(node):
    ch = node.expect(0x30).children()
    if not ch or len(ch) > 2 or (len(ch) == 2 and ch[1].tag != 0x05):
        raise DERError("bad AlgorithmIdentifier")
    if len(ch) == 2 and ch[1].value:
        raise DERError("bad NULL")
    return ch[0].as_oid()


class X509Certificate:
    def __init__(self, der: bytes):
        self.der = bytes(der)
        cert = der_parse(self.der).expect(0x30).children()
        if len(cert) != 3:
            raise DERError("bad Certificate")
        tbs, sig_alg, sig = cert
        self.tbs_raw = tbs.expect(0x30).raw
        self.signature_algorithm = _alg_oid(sig_alg)
        self.signature = sig.as_bits()
        f = tbs.children()
        i = 0
        self.version = 1
        if f[i].tag == 0xA0:
            (v,) = f[i].children()
            self.version = v.as_int() + 1
            i += 1
        self.serial = f[i].as_int()
        if _alg_oid(f[i + 1]) != self.signature_algorithm:
            raise DERError("signature algorithm mismatch")
        self.issuer_raw = f[i + 2].expect(0x30).raw
        nb, na = f[i + 3].expect(0x30).children()
        self.not_before = _parse_time(nb)[0]
        self.not_after = _parse_time(na)[0]
        self.subject_raw = f[i + 4].expect(0x30).raw
        self.subject = _name_to_str(f[i + 4])
        self.spki_der = f[i + 5].expect(0x30).raw
        self.extensions = {}
        for node in f[i + 6:]:
            if node.tag != 0xA3:
                continue
            (exts,) = node.children()
            for ext in exts.expect(0x30).children():
                ech = ext.expect(0x30).children()
                oid = ech[0].as_oid()
                critical = ech[1].as_bool() if len(ech) == 3 else False
                if oid in self.extensions:
                    raise DERError("duplicate extension")
                self.extensions[oid] = (critical, ech[-1].as_octets())

    @property
    def extended_key_usage(self):
        ext = self.extensions.get(_OID_EKU)
        if ext is None:
            return []
        return [n.as_oid() for n in der_parse(ext[1]).expect(0x30).children()]

    @property
    def extended_key_usage_critical(self):
        ext = self.extensions.get(_OID_EKU)
        return ext is not None and ext[0]

    @property
    def subject_key_identifier(self):
        ext = self.extensions.get(_OID_SKI)
        return None if ext is None else der_parse(ext[1]).as_octets()

    def curve(self):
        return _spki_ec_point(self.spki_der)[0]

    def verify_signed_by(self, issuer: "X509Certificate") -> bool:
        h = _SIG_ALG_HASH.get(self.signature_algorithm)
        if h is None or self.issuer_raw != issuer.subject_raw:
            return False
        digest = hashlib.new(h, self.tbs_raw).digest()
        return ecdsa_verify(issuer.curve(), issuer.spki_der, digest, self.signature)


def parse_certificate(der: bytes) -> X509Certificate:
    return X509Certificate(der)


# ---------------------------------------------------------------------------
# RFC 3161
# ---------------------------------------------------------------------------

class TimestampError(Exception):
    pass


_OID_SIGNED_DATA = "1.2.840.113549.1.7.2"
_OID_TST_INFO = "1.2.840.113549.1.9.16.1.4"
_OID_CONTENT_TYPE = "1.2.840.113549.1.9.3"
_OID_MESSAGE_DIGEST = "1.2.840.113549.1.9.4"
_OID_SIGSTORE_TSA_POLICY = "1.3.6.1.4.1.57264.2"


def _single_attr(attrs, oid):
    found = [a for a in attrs if a[0] == oid]
    if len(found) != 1 or len(found[0][1]) != 1:
        raise TimestampError(f"signed attribute {oid} missing or repeated")
    return found[0][1][0]


def _parse_accuracy(node):
    seconds = millis = micros = None
    for ch in node.expect(0x30).children():
        if ch.tag == 0x02 and seconds is None and millis is None and micros is None:
            seconds = ch.as_int()
        elif ch.tag == 0x80 and millis is None and micros is None:
            millis = DERNode(0x02, ch.raw, ch.value).as_int()
        elif ch.tag == 0x81 and micros is None:
            micros = DERNode(0x02, ch.raw, ch.value).as_int()
        else:
            raise TimestampError("bad Accuracy")
    for v, hi in ((seconds, None), (millis, 999), (micros, 999)):
        if v is not None and (v < (0 if hi is None else 1) or (hi is not None and v > hi)):
            raise TimestampError("Accuracy out of range")
    return {"seconds": seconds, "millis": millis, "micros": micros}


def verify_rfc3161(token_der: bytes, expected_imprint_sha256: bytes, trusted_root_der: bytes) -> dict:
    try:
        return _verify_rfc3161(bytes(token_der), bytes(expected_imprint_sha256), bytes(trusted_root_der))
    except TimestampError:
        raise
    except (DERError, ValueError, TypeError, IndexError, UnicodeDecodeError) as exc:
        raise TimestampError(f"malformed input: {exc}") from None


def _verify_rfc3161(token_der, expected, root_der):
    ci = der_parse(token_der).expect(0x30).children()
    if len(ci) != 2 or ci[0].as_oid() != _OID_SIGNED_DATA:
        raise TimestampError("not a SignedData ContentInfo")
    (sd_node,) = ci[1].expect(0xA0).children()
    sd = sd_node.expect(0x30).children()
    i = 1  # version
    sd[0].as_int()
    sd[i].expect(0x31)
    encap = sd[i + 1].expect(0x30).children()
    if len(encap) != 2 or encap[0].as_oid() != _OID_TST_INFO:
        raise TimestampError("eContentType is not id-ct-TSTInfo")
    (econtent_node,) = encap[1].expect(0xA0).children()
    econtent = econtent_node.as_octets()
    rest = sd[i + 2:]
    certs = []
    if rest and rest[0].tag == 0xA0:
        certs = [X509Certificate(c.expect(0x30).raw) for c in rest[0].children()]
        rest = rest[1:]
    if rest and rest[0].tag == 0xA1:
        rest = rest[1:]
    if len(rest) != 1:
        raise TimestampError("bad SignedData")
    signer_infos = rest[0].expect(0x31).children()
    if len(signer_infos) != 1:
        raise TimestampError("expected exactly one SignerInfo")
    si = signer_infos[0].expect(0x30).children()
    si[0].as_int()
    sid = si[1]
    digest_alg = _DIGEST_OIDS.get(_alg_oid(si[2]))
    if digest_alg is None:
        raise TimestampError("unsupported digestAlgorithm")
    if si[3].tag != 0xA0:
        raise TimestampError("signedAttrs missing")
    signed_attrs_der = b"\x31" + si[3].raw[1:]
    attrs = []
    for a in si[3].children():
        ach = a.expect(0x30).children()
        attrs.append((ach[0].as_oid(), ach[1].expect(0x31).children()))
    if _single_attr(attrs, _OID_CONTENT_TYPE).as_oid() != _OID_TST_INFO:
        raise TimestampError("contentType attribute mismatch")
    if _single_attr(attrs, _OID_MESSAGE_DIGEST).as_octets() != hashlib.new(digest_alg, econtent).digest():
        raise TimestampError("messageDigest mismatch")
    sig_hash = _SIG_ALG_HASH.get(_alg_oid(si[4]))
    if sig_hash is None:
        raise TimestampError("unsupported signatureAlgorithm")
    signature = si[5].as_octets()

    if sid.tag == 0x30:
        iss, serial = sid.children()
        matches = [c for c in certs if c.issuer_raw == iss.expect(0x30).raw and c.serial == serial.as_int()]
    elif sid.tag == 0x80:
        matches = [c for c in certs if c.subject_key_identifier == sid.value]
    else:
        raise TimestampError("bad SignerIdentifier")
    if len(matches) != 1:
        raise TimestampError("signer certificate not found")
    signer = matches[0]
    if signer.extended_key_usage != [_OID_TIMESTAMPING] or not signer.extended_key_usage_critical:
        raise TimestampError("signer EKU must be critical and only timeStamping")
    if not ecdsa_verify(signer.curve(), signer.spki_der, hashlib.new(sig_hash, signed_attrs_der).digest(), signature):
        raise TimestampError("SignerInfo signature invalid")

    # the leaf must be issued directly by the caller-supplied root; no intermediates
    root = X509Certificate(root_der)
    if not root.verify_signed_by(root):
        raise TimestampError("trusted root is not a valid self-signed certificate")
    if not signer.verify_signed_by(root):
        raise TimestampError("signer certificate not issued by trusted root")

    tst = der_parse(econtent).expect(0x30).children()
    if tst[0].as_int() != 1:
        raise TimestampError("bad TSTInfo version")
    policy = tst[1].as_oid()
    if policy != _OID_SIGSTORE_TSA_POLICY:
        raise TimestampError("unexpected TSA policy")
    mi = tst[2].expect(0x30).children()
    if len(mi) != 2 or _DIGEST_OIDS.get(_alg_oid(mi[0])) != "sha256":
        raise TimestampError("messageImprint is not sha256")
    if mi[1].as_octets() != expected:
        raise TimestampError("messageImprint mismatch")
    tst[3].as_int()
    gen, frac = _parse_time(tst[4].expect(0x18))
    accuracy = None
    for node in tst[5:]:
        if node.tag == 0x30:
            if accuracy is not None:
                raise TimestampError("duplicate Accuracy")
            accuracy = _parse_accuracy(node)
    for cert in (signer, root):
        if not cert.not_before <= gen <= cert.not_after:
            raise TimestampError("genTime outside certificate validity")

    epoch = _dt.datetime(1970, 1, 1, tzinfo=_dt.timezone.utc)
    sec = (gen - epoch) // _dt.timedelta(seconds=1)
    ms_floor = sec * 1000 + (int(frac[:3].ljust(3, "0")) if frac else 0)
    upper = None
    if accuracy is not None:
        up = sec + (1 if frac else 0) + (accuracy["seconds"] or 0)
        up += 1 if accuracy["millis"] is not None or accuracy["micros"] is not None else 0
        upper = up * 1000
    return {
        "gen_time": gen.strftime("%Y-%m-%dT%H:%M:%S") + ("." + frac if frac else "") + "Z",
        "gen_time_unix_ms_floor": ms_floor,
        "upper_bound_unix_ms": upper,
        "accuracy": accuracy,
        "signer_subject": signer.subject,
        "policy": policy,
    }


# ---------------------------------------------------------------------------
# AWS Nitro Enclaves attestation document (CBOR RFC 8949, COSE_Sign1 RFC 9052)
# ---------------------------------------------------------------------------

class AttestationError(ValueError):
    pass


_CBOR_MAX_DEPTH = 8
_OID_BASIC_CONSTRAINTS = "2.5.29.19"
_NITRO_PCR_LEN = 48
_OID_ECDSA_SHA384 = "1.2.840.10045.4.3.3"


def _cbor_map(keys, values):
    out = {}
    for key, value in zip(keys, values):
        if not isinstance(key, (int, str)) or isinstance(key, bool) or key in out:
            raise AttestationError("bad or duplicate CBOR map key")
        out[key] = value
    return out


def _cbor_read(data, pos, depth):
    if depth > _CBOR_MAX_DEPTH:
        raise AttestationError("CBOR nesting too deep")
    if pos >= len(data):
        raise AttestationError("truncated CBOR")
    major, info = data[pos] >> 5, data[pos] & 0x1F
    pos += 1
    if major == 7:
        simple = {20: False, 21: True, 22: None}
        if info not in simple:
            raise AttestationError("unsupported CBOR simple value")
        return simple[info], pos
    if info == 31:
        if major in (2, 3):
            chunks = []
            while True:
                if pos >= len(data):
                    raise AttestationError("truncated CBOR")
                if data[pos] == 0xFF:
                    pos += 1
                    break
                if data[pos] >> 5 != major or data[pos] & 0x1F == 31:
                    raise AttestationError("bad indefinite string chunk")
                chunk, pos = _cbor_read(data, pos, depth + 1)
                chunks.append(chunk)
            return (b"".join(chunks), pos) if major == 2 else ("".join(chunks), pos)
        if major not in (4, 5):
            raise AttestationError("indefinite length is not allowed here")
        items = []
        while True:
            if pos >= len(data):
                raise AttestationError("truncated CBOR")
            if data[pos] == 0xFF:
                pos += 1
                break
            item, pos = _cbor_read(data, pos, depth + 1)
            items.append(item)
        if major == 4:
            return items, pos
        if len(items) % 2:
            raise AttestationError("odd CBOR map")
        return _cbor_map(items[0::2], items[1::2]), pos
    if info < 24:
        n = info
    elif info <= 27:
        size = 1 << (info - 24)
        if pos + size > len(data):
            raise AttestationError("truncated CBOR")
        n = int.from_bytes(data[pos:pos + size], "big")
        pos += size
    else:
        raise AttestationError("reserved CBOR length")
    if major == 0:
        return n, pos
    if major == 1:
        return -1 - n, pos
    if major in (2, 3):
        if pos + n > len(data):
            raise AttestationError("truncated CBOR")
        raw = bytes(data[pos:pos + n])
        if major == 2:
            return raw, pos + n
        try:
            return raw.decode("utf-8"), pos + n
        except UnicodeDecodeError as error:
            raise AttestationError("bad CBOR text") from error
    if major == 6:
        raise AttestationError("CBOR tags are not accepted")
    count = n * (2 if major == 5 else 1)
    if count > len(data) - pos:
        raise AttestationError("CBOR length exceeds input")
    items = []
    for _ in range(count):
        item, pos = _cbor_read(data, pos, depth + 1)
        items.append(item)
    if major == 4:
        return items, pos
    return _cbor_map(items[0::2], items[1::2]), pos


def cbor_decode(data: bytes):
    value, end = _cbor_read(bytes(data), 0, 0)
    if end != len(data):
        raise AttestationError("trailing CBOR data")
    return value


def _cbor_head(major, n):
    if n < 24:
        return bytes([major << 5 | n])
    for info, size in ((24, 1), (25, 2), (26, 4), (27, 8)):
        if n < 1 << (8 * size):
            return bytes([major << 5 | info]) + n.to_bytes(size, "big")
    raise AttestationError("CBOR length too large")


def _cbor_bytes(value):
    return _cbor_head(2, len(value)) + value


def _is_ca(cert):
    ext = cert.extensions.get(_OID_BASIC_CONSTRAINTS)
    if ext is None:
        return False
    fields = der_parse(ext[1]).expect(0x30).children()
    return bool(fields) and fields[0].tag == 0x01 and fields[0].as_bool()


def _raw_to_der_signature(raw):
    def integer(value):
        body = value.to_bytes(value.bit_length() // 8 + 1, "big")
        return b"\x02" + bytes([len(body)]) + body
    body = integer(int.from_bytes(raw[:48], "big")) + integer(int.from_bytes(raw[48:], "big"))
    return b"\x30" + bytes([len(body)]) + body


def nitro_attestation(document: bytes, root_sha256: str) -> dict:
    """Verify an AWS Nitro attestation document and return its signed fields.

    Checks that the COSE_Sign1 signature is ES384 by the leaf certificate, that the
    cabundle starts at the root whose DER SHA-256 is root_sha256, that every issuer is a CA
    and signs the next certificate, and that every certificate is valid at the document's
    own signed timestamp. The caller compares PCRs, nonce, user_data and time.
    """
    value = cbor_decode(document)
    if not isinstance(value, list) or len(value) != 4:
        raise AttestationError("not a COSE_Sign1 structure")
    protected, unprotected, payload, signature = value
    if not isinstance(protected, bytes) or not isinstance(unprotected, dict) \
            or not isinstance(payload, bytes) or not isinstance(signature, bytes):
        raise AttestationError("bad COSE_Sign1 field types")
    header = cbor_decode(protected)
    if not isinstance(header, dict) or header.get(1) != -35:
        raise AttestationError("COSE algorithm is not ES384")
    if len(signature) != 96:
        raise AttestationError("ES384 signature must be 96 bytes")
    doc = cbor_decode(payload)
    if not isinstance(doc, dict) or any(not isinstance(key, str) for key in doc):
        raise AttestationError("attestation payload is not a map with text keys")
    module_id, digest, timestamp = doc.get("module_id"), doc.get("digest"), doc.get("timestamp")
    pcrs, leaf_der, cabundle = doc.get("pcrs"), doc.get("certificate"), doc.get("cabundle")
    if not isinstance(module_id, str) or not module_id or digest != "SHA384" \
            or not isinstance(timestamp, int) or isinstance(timestamp, bool) or timestamp <= 0:
        raise AttestationError("bad module_id, digest or timestamp")
    if not isinstance(pcrs, dict) or any(not isinstance(k, int) or not 0 <= k < 32 or not isinstance(v, bytes)
                                         or len(v) != _NITRO_PCR_LEN for k, v in pcrs.items()):
        raise AttestationError("bad PCR map")
    if not isinstance(leaf_der, bytes) or not isinstance(cabundle, list) or not cabundle \
            or any(not isinstance(der, bytes) for der in cabundle):
        raise AttestationError("bad certificate or cabundle")
    optional = {}
    for name in ("public_key", "user_data", "nonce"):
        item = doc.get(name)
        if item is not None and not isinstance(item, bytes):
            raise AttestationError(f"bad {name}")
        optional[name] = item
    if hashlib.sha256(cabundle[0]).hexdigest() != root_sha256:
        raise AttestationError("cabundle does not start at the pinned AWS Nitro root")
    try:
        certs = [parse_certificate(der) for der in cabundle] + [parse_certificate(leaf_der)]
    except DERError as error:
        raise AttestationError(f"bad certificate: {error}") from error
    signed_at = _dt.datetime.fromtimestamp(timestamp // 1000, _dt.timezone.utc)
    for cert in certs:
        if not cert.not_before <= signed_at <= cert.not_after:
            raise AttestationError("certificate not valid at the document time")
    for issuer, subject in zip(certs, certs[1:]):
        if subject.signature_algorithm != _OID_ECDSA_SHA384 or issuer.curve() != "P-384":
            raise AttestationError("certificate chain is outside the Nitro profile (P-384, ECDSA with SHA-384)")
        if not _is_ca(issuer) or not subject.verify_signed_by(issuer):
            raise AttestationError("certificate chain does not verify")
    leaf = certs[-1]
    to_sign = _cbor_head(4, 4) + _cbor_head(3, 10) + b"Signature1" + _cbor_bytes(protected) + _cbor_bytes(b"") + _cbor_bytes(payload)
    if leaf.curve() != "P-384" or not ecdsa_verify("P-384", leaf.spki_der, hashlib.sha384(to_sign).digest(),
                                                   _raw_to_der_signature(signature)):
        raise AttestationError("COSE_Sign1 signature does not verify")
    return {
        "module_id": module_id,
        "timestamp_ms": timestamp,
        "pcrs": {index: value.hex() for index, value in sorted(pcrs.items())},
        "certificates": len(certs),
        **optional,
    }

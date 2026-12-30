import base64
import datetime as _dt
import hashlib
class _PrimeField:
    __slots__ = ('p',)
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
        if bit == '1':
            R = _jac_add(F, a, R, P)
    return R
def _jac_to_affine(F, P):
    X, Y, Z = P
    if F.is_zero(Z):
        return None
    zi = F.inv(Z)
    zi2 = F.sqr(zi)
    return (F.mul(X, zi2), F.mul(Y, F.mul(zi2, zi)))
_P = 4002409555221667393417789825735904156556882819939007885332058136124031650490837864442687629129015664037894272559787
_R = 52435875175126190479447740508185965837690552500527637822603658699938581184513
_X_ABS = 15132376222941642752
_H_EFF_G1 = 15132376222941642753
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
def _fp2_mul_xi(a):
    a0, a1 = a
    return ((a0 - a1) % _P, (a0 + a1) % _P)
def _fp2_scale(a, k):
    return (a[0] * k % _P, a[1] * k % _P)
def _fp2_pow(a, e):
    r = (1, 0)
    for bit in bin(e)[2:]:
        r = _fp2_sqr(r)
        if bit == '1':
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
        if bit == '1':
            r = _fp12_mul(r, a)
    return r
_FINAL_EXP_HARD = (_P ** 6 + 1) // _R
_ISO_A = 12190336318893619529228877361869031420615612348429846051986726275283378313155663745811710833465465981901188123677
_ISO_B = 2906670324641927570491258158026293881577086121416628140204402091718288198173574630967936031029026176254968826637280
_ISO_X_NUMERATOR = (2712959285290305970661081772124144179193819192423276218370281158706191519995889425075952244140278856085036081760695, 3564859427549639835253027846704205725951033235539816243131874237388832081954622352624080767121604606753339903542203, 2051387046688339481714726479723076305756384619135044672831882917686431912682625619320120082313093891743187631791280, 3612713941521031012780325893181011392520079402153354595775735142359240110423346445050803899623018402874731133626465, 2247053637822768981792833880270996398470828564809439728372634811976089874056583714987807553397615562273407692740057, 3415427104483187489859740871640064348492611444552862448295571438270821994900526625562705192993481400731539293415811, 2067521456483432583860405634125513059912765526223015704616050604591207046392807563217109432457129564962571408764292, 3650721292069012982822225637849018828271936405382082649291891245623305084633066170122780668657208923883092359301262, 1239271775787030039269460763652455868148971086016832054354147730155061349388626624328773377658494412538595239256855, 3479374185711034293956731583912244564891370843071137483962415222733470401948838363051960066766720884717833231600798, 2492756312273161536685660027440158956721981129429869601638362407515627529461742974364729223659746272460004902959995, 1058488477413994682556770863004536636444795456512795473806825292198091015005841418695586811009326456605062948114985)

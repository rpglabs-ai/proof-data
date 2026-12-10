#!/usr/bin/env python3
"""TOPLOAD 탑팩 증명 자료 묶음 오프라인 검증기.

사용법: 이 파일과 topload_crypto.py 두 파일만 묶음 밖 빈 폴더로 복사한 뒤
`python3 -I -B <그 폴더>/verify.py <묶음 폴더|zip> [--json 보고서.json]`(VERIFY.md의 명령).
묶음 폴더 안에서 실행하면 그 폴더에 심어 둔 파일(json.py, __pycache__)이 대신 실행될 수 있다.
표준 라이브러리와 같은 폴더의 topload_crypto.py만 쓰고 네트워크를 쓰지 않는다.
종료 코드: 0 = VERIFIED, 1 = FAILED, 2 = INCOMPLETE(누락·대기 증거가 있음).
"""

import base64
import hashlib
import io
import json
import os
import sys
import zipfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topload_crypto as tc  # noqa: E402

VERIFIER_VERSION = "topload-proof-verify/v1"
MANIFEST_SCHEMA = "topload-proof-manifest/v1"

# 독립 신뢰 값. 묶음 안 파일이 아니라 이 상수가 기준이다. 출처는 trust-sources.json과 VERIFY.md.
PIN_DRAND = {
    "hash": "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971",
    "public_key": "83cf0f2896adee7eb8b5f01fcad3912212c437e0073e911fb90022d3e760183c8c4b450b6a0a6c3ac6a5776a2d1064510d1fec758c921cc22b0e17e63aaf4bcb5ed66304de9cf809bd274ca73bab4af5a6e9c76a4bc09e76eae8991ef5ece45a",
    "period": 3,
    "genesis_time": 1692803367,
    "schemeID": "bls-unchained-g1-rfc9380",
    "beaconID": "quicknet",
}
PIN_TRUSTED_ROOT_SHA256 = "6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66"
PIN_REKOR_URL = "https://rekor.sigstore.dev"
PIN_REKOR_KEY_DER = base64.b64decode(
    "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE2G2Y+2tabdTV5BcGiBIx0a9fAFwrkBbmLSGtks4L3qX6yYY0zufBnhC8Ur/iy55GhWP/9A/bY2LhC30M9+RYtw=="
)
PIN_REKOR_LOG_ID = "c0d23d6ad406973f9559f3ba2d1ca01f84147d8ffc5b8445c224f98b9591801d"
PIN_TSA_LEAF_SHA256 = "85f927bc07ab62cac3b44356c10efc81b2c6883fda7ab9e6d870d9d13acd05b7"
PIN_TSA_ROOT_SHA256 = "2aca8fea5d3ce48b01cc77076293c280e6c23ffe44034757ee7833ca9f45d633"
PRECOMMIT_TIME_REQUIRED_FROM_ROUND = 34494889
PROTOCOL = b"topload/oripa/v2"

PASS, FAIL, MISSING, PENDING, NOTE = "PASS", "FAIL", "MISSING", "PENDING", "NOTE"


def label(check_id, status):
    if status == MISSING and check_id.startswith("trust."):
        return "신뢰 루트 미확인"
    if status == PENDING and check_id == "assignment.reshuffle":
        return "판매 종료 후 확인"
    return {PASS: "확인됨", FAIL: "불일치", MISSING: "자료 없음", PENDING: "아직 없음", NOTE: "참고"}[status]


class Report:
    def __init__(self):
        self.checks = []

    def add(self, check_id, status, detail, **facts):
        self.checks.append({"id": check_id, "status": status, "label": label(check_id, status), "detail": detail, **facts})

    def verdict(self):
        statuses = {check["status"] for check in self.checks}
        if FAIL in statuses:
            return "FAILED"
        if MISSING in statuses or PENDING in statuses:
            return "INCOMPLETE"
        return "VERIFIED"


class Bad(Exception):
    pass


class Absent(Exception):
    pass


def sha256(data):
    return hashlib.sha256(data).digest()


def unhex(value):
    if not isinstance(value, str) or len(value) % 2 or value != value.lower():
        raise Bad("16진수 형식이 아니다")
    try:
        return bytes.fromhex(value)
    except ValueError as error:
        raise Bad("16진수 형식이 아니다") from error


def b64url(value):
    if not isinstance(value, str):
        raise Bad("base64url 형식이 아니다")
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except ValueError as error:
        raise Bad("base64url 형식이 아니다") from error


def jcs(value):
    if value is None or isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")) or not value.is_integer():
            raise Bad("정규 JSON으로 쓸 수 없는 숫자")
        return str(int(value))
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(jcs(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda key: key.encode("utf-16-be"))
        return "{" + ",".join(json.dumps(key, ensure_ascii=False) + ":" + jcs(value[key]) for key in keys) + "}"
    raise Bad("정규 JSON으로 쓸 수 없는 값")


def canonical(value):
    return jcs(value).encode("utf-8")


def frame(tag, *parts):
    domain = ("topload/oripa/v2/" + tag).encode("utf-8")
    out = len(domain).to_bytes(2, "big") + domain
    for part in parts:
        out += len(part).to_bytes(4, "big") + part
    return out


def thash(tag, *parts):
    return sha256(frame(tag, *parts))


def leaf(preimage):
    return sha256(b"\x00" + preimage)


def node(left, right):
    return sha256(b"\x01" + left + right)


def u32(value):
    return int(value).to_bytes(4, "big")


def promote_root(leaves):
    if not leaves:
        raise Bad("빈 트리")
    level = list(leaves)
    while len(level) > 1:
        level = [node(level[i], level[i + 1]) if i + 1 < len(level) else level[i] for i in range(0, len(level), 2)]
    return level[0]


def rfc9162_inclusion(leaf_hash, index, size, path):
    if index >= size:
        raise Bad("포함 증명 위치가 트리 밖이다")
    fn, sn, root = index, size - 1, leaf_hash
    for sibling in path:
        if sn == 0:
            raise Bad("포함 증명 길이가 맞지 않는다")
        if fn & 1 or fn == sn:
            root = node(sibling, root)
            if not fn & 1:
                while not fn & 1 and fn != 0:
                    fn >>= 1
                    sn >>= 1
        else:
            root = node(root, sibling)
        fn >>= 1
        sn >>= 1
    if sn != 0:
        raise Bad("포함 증명 길이가 맞지 않는다")
    return root


def rfc9162_consistency(size1, size2, root1, root2, path):
    if size1 > size2 or size1 < 1:
        raise Bad("일관성 증명 크기가 맞지 않는다")
    if size1 == size2:
        if path or root1 != root2:
            raise Bad("같은 크기의 두 루트가 다르다")
        return
    path = list(path)
    if size1 & (size1 - 1) == 0:
        path.insert(0, root1)
    if not path:
        raise Bad("일관성 증명이 비었다")
    fn, sn = size1 - 1, size2 - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1
    fr = sr = path[0]
    for c in path[1:]:
        if sn == 0:
            raise Bad("일관성 증명 길이가 맞지 않는다")
        if fn & 1 or fn == sn:
            fr = node(c, fr)
            sr = node(c, sr)
            if not fn & 1:
                while not fn & 1 and fn != 0:
                    fn >>= 1
                    sn >>= 1
        else:
            sr = node(sr, c)
        fn >>= 1
        sn >>= 1
    if sn != 0 or fr != root1 or sr != root2:
        raise Bad("일관성 증명이 두 루트를 다시 만들지 못한다")


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-4] + "Z"


def drand_time_ms(round_no):
    return (PIN_DRAND["genesis_time"] + (round_no - 1) * PIN_DRAND["period"]) * 1000




class Bundle:
    def __init__(self, files, folder):
        self.files = files
        self.folder = folder

    @classmethod
    def open(cls, target):
        if os.path.isfile(target):
            with zipfile.ZipFile(target) as archive:
                names = [info.filename for info in archive.infolist() if not info.is_dir()]
                tops = {name.split("/", 1)[0] for name in names}
                if len(tops) != 1 or any("/" not in name for name in names):
                    raise ValueError("zip 안에 최상위 폴더가 하나여야 한다")
                top = tops.pop()
                return cls({name[len(top) + 1:]: archive.read(name) for name in names}, top)
        root = os.path.abspath(target)
        files = {}
        for base, _dirs, names in os.walk(root):
            for name in names:
                path = os.path.join(base, name)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                if rel.startswith("__pycache__/") or "/__pycache__/" in rel:
                    continue
                with open(path, "rb") as handle:
                    files[rel] = handle.read()
        return cls(files, os.path.basename(root))

    def raw(self, name):
        if name not in self.files:
            raise Absent(f"{name} 파일이 없다")
        return self.files[name]

    def json(self, name):
        try:
            return json.loads(self.raw(name).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise Bad(f"{name}이 JSON이 아니다") from error

    def api(self, path):
        if not hasattr(self, "_api"):
            self._api = self.json("api.json") if "api.json" in self.files else {}
        if path not in self._api:
            raise Absent(f"api.json에 {path} 응답이 없다")
        return self._api[path]


def run_check(report, check_id, fn):
    try:
        fn()
    except Absent as error:
        report.add(check_id, MISSING, str(error))
    except (Bad, tc.TimestampError, KeyError, TypeError, ValueError, IndexError) as error:
        report.add(check_id, FAIL, f"{type(error).__name__}: {error}")




def check_manifest(report, bundle):
    if "manifest.json" not in bundle.files:
        report.add("bundle.manifest", MISSING, "manifest.json이 없다(이전 형식 묶음이거나 파일이 빠졌다). 파일 누락 여부를 확인할 수 없다")
        return
    manifest = bundle.json("manifest.json")
    if manifest.get("schema") != MANIFEST_SCHEMA:
        raise Bad("manifest schema가 다르다")
    listed = {}
    for item in manifest.get("files", []):
        listed[item["path"]] = item
    present = {name for name in bundle.files if name != "manifest.json"}
    missing = sorted(set(listed) - present)
    extra = sorted(present - set(listed))
    wrong = sorted(
        name for name in set(listed) & present
        if hashlib.sha256(bundle.files[name]).hexdigest() != listed[name]["sha256"] or len(bundle.files[name]) != listed[name]["size"]
    )
    if missing or extra or wrong:
        raise Bad(f"manifest와 다르다: 빠진 파일 {missing}, 목록에 없는 파일 {extra}, 해시·크기가 다른 파일 {wrong}")
    report.add("bundle.manifest", PASS, f"파일 {len(listed)}개가 manifest의 SHA-256·크기와 같다(묶음 안 목록이라 위조 방지가 아니라 누락·손상 확인용이다)",
               release_id=manifest.get("release_id"))




def certificates_from_pem(text):
    certs = []
    for block in text.split("-----BEGIN CERTIFICATE-----")[1:]:
        body = block.split("-----END CERTIFICATE-----")[0]
        certs.append(base64.b64decode("".join(body.split())))
    return certs


def check_trust(report, bundle, context):
    facts = {
        "drand_chain_hash": PIN_DRAND["hash"],
        "drand_public_key": PIN_DRAND["public_key"],
        "sigstore_trusted_root_sha256": PIN_TRUSTED_ROOT_SHA256,
        "rekor_log_id": PIN_REKOR_LOG_ID,
        "tsa_root_sha256": PIN_TSA_ROOT_SHA256,
    }
    tsa_certs = {}
    if "trust/sigstore-trusted_root.json" in bundle.files:
        raw = bundle.raw("trust/sigstore-trusted_root.json")
        if hashlib.sha256(raw).hexdigest() != PIN_TRUSTED_ROOT_SHA256:
            raise Bad("trust/sigstore-trusted_root.json의 SHA-256이 고정값과 다르다")
        trusted = json.loads(raw)
        tlog = [t for t in trusted["tlogs"] if t["baseUrl"] == PIN_REKOR_URL]
        if len(tlog) != 1 or base64.b64decode(tlog[0]["publicKey"]["rawBytes"]) != PIN_REKOR_KEY_DER:
            raise Bad("trusted_root의 Rekor 키가 고정 키와 다르다")
        if hashlib.sha256(PIN_REKOR_KEY_DER).hexdigest() != PIN_REKOR_LOG_ID:
            raise Bad("고정 Rekor 키와 log id가 맞지 않는다")
        for authority in trusted["timestampAuthorities"]:
            for cert in authority["certChain"]["certificates"]:
                der = base64.b64decode(cert["rawBytes"])
                tsa_certs[hashlib.sha256(der).hexdigest()] = der
    else:
        report.add("trust.sigstore_root", MISSING, "trust/sigstore-trusted_root.json이 없다(이전 형식). 고정 Rekor 키·TSA 인증서 해시만으로 검증한다")
    if "sigstore-tsa-chain.pem" in bundle.files:
        for der in certificates_from_pem(bundle.raw("sigstore-tsa-chain.pem").decode("ascii")):
            fingerprint = hashlib.sha256(der).hexdigest()
            if fingerprint not in (PIN_TSA_LEAF_SHA256, PIN_TSA_ROOT_SHA256):
                raise Bad("sigstore-tsa-chain.pem에 고정값이 아닌 인증서가 있다")
            tsa_certs[fingerprint] = der
    context["tsa_root"] = tsa_certs.get(PIN_TSA_ROOT_SHA256)
    if "trust-sources.json" in bundle.files:
        sources = bundle.json("trust-sources.json")
        quick = sources["drand_quicknet"]
        sig = sources["sigstore"]
        same = (
            quick["chain_hash"] == PIN_DRAND["hash"] and quick["public_key"] == PIN_DRAND["public_key"]
            and quick["period_seconds"] == PIN_DRAND["period"] and quick["genesis_time"] == PIN_DRAND["genesis_time"]
            and quick["scheme"] == PIN_DRAND["schemeID"] and sig["trusted_root_sha256"] == PIN_TRUSTED_ROOT_SHA256
            and sig["rekor"]["log_id_sha256_of_public_key"] == PIN_REKOR_LOG_ID
            and sig["tsa"]["root_certificate_sha256"] == PIN_TSA_ROOT_SHA256 and sig["tsa"]["leaf_certificate_sha256"] == PIN_TSA_LEAF_SHA256
        )
        if not same:
            raise Bad("trust-sources.json이 검증기 고정값과 다르다")
    else:
        report.add("trust.sources", MISSING, "trust-sources.json이 없다(이전 형식)")
    report.add("trust.pins", PASS, "묶음의 신뢰 자료가 검증기 고정값과 같다. 이 고정값 자체는 공식 출처(VERIFY.md·trust-sources.json)와 따로 대조해야 독립 신뢰가 된다", **facts)




def verify_signed_checkpoint(round_doc, signed):
    key = b64url(round_doc["blind"]["log_public_key"])
    h = thash("log-checkpoint-v1", PROTOCOL, canonical(signed["checkpoint"]))
    if not tc.ed25519_verify(key, h, b64url(signed["signature"])):
        raise Bad(f"크기 {signed['checkpoint']['tree_size']} 체크포인트 서명이 맞지 않는다")
    witnesses = round_doc["blind"]["pin"]["witness_set"]
    members = {member["witness_id"]: unhex(member["public_key"]) for member in witnesses["members"]}
    cosign = thash("checkpoint-cosign", PROTOCOL, h)
    good = set()
    for item in signed.get("witness_cosignatures") or []:
        public = members.get(item["witness_id"])
        if public is not None and tc.ed25519_verify(public, cosign, b64url(item["signature"])):
            good.add(item["witness_id"])
    if len(good) < witnesses["threshold"]:
        raise Bad(f"크기 {signed['checkpoint']['tree_size']} 체크포인트 witness 서명이 threshold보다 적다")
    return h


def same_log(left, right):
    return all(left[key] == right[key] for key in ("protocol", "origin", "environment", "log_key_id"))


def entry_at(bundle, seq):
    page = bundle.api(f"/v1/oripa-blind-log/entries?from={seq}&limit=1")
    item = page["entries"][0]
    entry = item["entry"]
    if entry["seq"] != seq:
        raise Bad(f"{seq}번 항목의 seq가 다르다")
    computed = leaf(thash("log-leaf", PROTOCOL, canonical(entry)))
    if computed.hex() != item["leaf_hash"]:
        raise Bad(f"{seq}번 항목의 leaf가 응답의 leaf_hash와 다르다")
    return entry, computed


def prove_inclusion(bundle, seq, leaf_hash, checkpoint):
    size = checkpoint["tree_size"]
    proof = bundle.api(f"/v1/oripa-blind-log/entries/{seq}/proof?tree_size={size}")
    if proof["seq"] != seq or proof["tree_size"] != size or proof["root_hash"] != checkpoint["root_hash"] or proof["leaf_hash"] != leaf_hash.hex():
        raise Bad(f"{seq}번 항목 포함 증명의 머리 값이 체크포인트와 다르다")
    root = rfc9162_inclusion(leaf_hash, seq, size, [unhex(step) for step in proof["path"]])
    if root.hex() != checkpoint["root_hash"]:
        raise Bad(f"{seq}번 항목이 크기 {size} 체크포인트에 포함되지 않는다")


def prove_consistency(bundle, small, large):
    if small["tree_size"] == large["tree_size"]:
        if small["root_hash"] != large["root_hash"]:
            raise Bad("같은 크기의 체크포인트 루트가 다르다")
        return
    proof = bundle.api(f"/v1/oripa-blind-log/consistency?from={small['tree_size']}&to={large['tree_size']}")
    if (proof["from"], proof["to"], proof["from_root"], proof["to_root"]) != (small["tree_size"], large["tree_size"], small["root_hash"], large["root_hash"]):
        raise Bad("일관성 증명의 머리 값이 체크포인트와 다르다")
    rfc9162_consistency(small["tree_size"], large["tree_size"], unhex(small["root_hash"]), unhex(large["root_hash"]), [unhex(step) for step in proof["path"]])


def check_log(report, bundle, ctx):
    round_doc = ctx["round"]
    receipt = bundle.api(f"/v1/oripa-rounds/{round_doc['release_id']}/finalize-receipt")
    pre_seq, fin_seq = receipt["precommit_log_seq"], receipt["log_seq"]
    ctx["seqs"] = (pre_seq, fin_seq)
    sealed = round_doc["blind"]["log_checkpoint"]
    ctx["round_h"] = verify_signed_checkpoint(round_doc, sealed)
    ctx["round_checkpoint"] = sealed["checkpoint"]
    pre_manifest = ctx["pre_manifest"]
    finalized, fin_leaf = entry_at(bundle, fin_seq)
    precommit, pre_leaf = entry_at(bundle, pre_seq)
    if finalized["event"] != "round.finalized" or finalized["body"].get("roundId") != round_doc["release_id"] \
            or finalized["body"].get("preManifestHash") != round_doc["pre_manifest_hash"] \
            or finalized["body"].get("assignmentRoot") != round_doc["assignment_root"]:
        raise Bad(f"{fin_seq}번 항목이 이 회차의 round.finalized가 아니다")
    body = precommit["body"]
    if precommit["event"] != "round.precommit.manifest" or body.get("releaseId") != round_doc["release_id"] \
            or body.get("preManifestHash") != round_doc["pre_manifest_hash"] or body.get("seedCommit") != pre_manifest["seedCommit"] \
            or body.get("inventoryRoot") != pre_manifest["inventoryRoot"]:
        raise Bad(f"{pre_seq}번 항목이 이 회차의 round.precommit.manifest가 아니다")
    prove_inclusion(bundle, fin_seq, fin_leaf, sealed["checkpoint"])
    prove_inclusion(bundle, pre_seq, pre_leaf, sealed["checkpoint"])
    ctx["leaves"] = {pre_seq: pre_leaf, fin_seq: fin_leaf}
    report.add("log.sealed", PASS, f"{fin_seq}번 round.finalized와 {pre_seq}번 round.precommit.manifest가 서명·witness가 맞는 크기 {sealed['checkpoint']['tree_size']} 회차 체크포인트에 포함된다(회사 장부 키 기준)",
               precommit_seq=pre_seq, finalized_seq=fin_seq, tree_size=sealed["checkpoint"]["tree_size"])


def check_precommit_checkpoint(report, bundle, ctx):
    pre_seq = ctx["seqs"][0]
    sealed = ctx["round"]["blind"]["log_checkpoint"]
    ctx["precommit_signed"] = None
    try:
        first = bundle.api(f"/v1/oripa-blind-log/entries/{pre_seq}/checkpoint")
    except Absent:
        return
    if not same_log(first["checkpoint"], sealed["checkpoint"]):
        raise Bad("precommit 체크포인트가 다른 장부의 것이다")
    ctx["precommit_h"] = verify_signed_checkpoint(ctx["round"], first)
    prove_inclusion(bundle, pre_seq, ctx["leaves"][pre_seq], first["checkpoint"])
    prove_consistency(bundle, first["checkpoint"], sealed["checkpoint"])
    ctx["precommit_signed"] = first
    report.add("log.precommit", PASS, f"{pre_seq}번 항목을 처음 담은 크기 {first['checkpoint']['tree_size']} 체크포인트의 서명·witness가 맞고, 회차 체크포인트의 앞부분이다")




def tsa_upper(token_value, h, ctx, copy_name):
    bundle = ctx["bundle"]
    if copy_name in bundle.files and bundle.raw(copy_name) != b64url(token_value):
        raise Bad(f"{copy_name}이 체크포인트의 시각 토큰과 다르다")
    if ctx.get("tsa_root") is None:
        raise Absent("고정 해시와 같은 TSA 루트 인증서가 묶음에 없다(trust/sigstore-trusted_root.json 또는 sigstore-tsa-chain.pem)")
    result = tc.verify_rfc3161(b64url(token_value), h, ctx["tsa_root"])
    return result


def check_tsa_sale(report, ctx):
    pre_manifest = ctx["pre_manifest"]
    open_ms = pre_manifest["openTimeUnixMs"]
    sealed = ctx["round"]["blind"]["log_checkpoint"]
    stamp = sealed.get("timestamp")
    if not stamp or not stamp["kind"].startswith("sigstore"):
        report.add("tsa.sale_before", MISSING, "회차 체크포인트에 회사 밖(Sigstore) 시각 토큰이 없다")
    else:
        result = tsa_upper(stamp["value"], ctx["round_h"], ctx, "round-checkpoint-tsa.der")
        upper = result["upper_bound_unix_ms"]
        issued = sealed["checkpoint"]["issued_at_unix_ms"]
        facts = {"gen_time": result["gen_time"], "upper_bound": None if upper is None else iso(upper), "sale_start": iso(open_ms)}
        if upper is None:
            report.add("tsa.sale_before", MISSING, "시각 토큰에 accuracy가 없어 시각 상한이 없다", **facts)
        elif upper < open_ms and issued < open_ms:
            report.add("tsa.sale_before", PASS, f"회차 봉인 체크포인트가 Sigstore TSA RFC 3161 기준 {iso(upper)} 이전에 있었다. 판매 시작 {iso(open_ms)}보다 앞선다", **facts)
        else:
            raise Bad(f"회차 봉인 체크포인트 시각 상한 {iso(upper)}이 판매 시작 {iso(open_ms)}보다 앞서지 않는다")


def check_tsa_precommit(report, ctx):
    drand_round = ctx["pre_manifest"]["drandRound"]
    deadline = drand_time_ms(drand_round)
    required = drand_round >= PRECOMMIT_TIME_REQUIRED_FROM_ROUND
    first = ctx.get("precommit_signed")
    stamp = None if first is None else first.get("timestamp")
    if stamp is None or not stamp["kind"].startswith("sigstore"):
        reason = "precommit 항목을 처음 담은 체크포인트나 그 Sigstore 시각 토큰이 없다"
        if required:
            raise Bad(reason + f"(drand 라운드 {drand_round}는 이 증명이 필요한 회차다)")
        report.add("tsa.precommit_before_drand", NOTE, reason + "(이 규칙 전 회차라 증명할 수 없음으로 둔다)")
        return
    result = tsa_upper(stamp["value"], ctx["precommit_h"], ctx, "precommit-checkpoint-tsa.der")
    upper = result["upper_bound_unix_ms"]
    issued = first["checkpoint"]["issued_at_unix_ms"]
    if upper is not None and upper < deadline and issued < deadline:
        report.add("tsa.precommit_before_drand", PASS, f"precommit 체크포인트가 {iso(upper)} 이전에 있었고 drand 라운드 {drand_round} 공개 {iso(deadline)}보다 앞선다(뽑아 보고 고를 수 없음)",
                   gen_time=result["gen_time"])
    elif required:
        raise Bad("precommit 시각이 drand 라운드 공개보다 앞선다고 증명되지 않는다")
    else:
        report.add("tsa.precommit_before_drand", NOTE, "precommit 시각이 drand 공개 전으로 증명되지 않는다(이 규칙 전 회차)")




def external_status(bundle):
    if "external/status.json" not in bundle.files:
        return None
    return {item["file"]: item for item in bundle.json("external/status.json")["items"]}


def external_absent(report, check_id, bundle, name, statuses):
    item = (statuses or {}).get(name)
    if item is not None and item["status"] == "pending":
        report.add(check_id, PENDING, f"{name}: 아직 없다({item.get('reason')})")
    elif item is not None:
        report.add(check_id, MISSING, f"{name}: 받지 못했다({item.get('reason')})")
    else:
        report.add(check_id, MISSING, f"{name} 파일이 없다" + ("" if statuses is not None else "(이전 형식 묶음)"))


def check_drand_info(report, bundle, statuses):
    if "external/drand-info.json" in bundle.files:
        info = bundle.json("external/drand-info.json")
        fields = {"hash": info.get("hash"), "public_key": info.get("public_key"), "period": info.get("period"),
                  "genesis_time": info.get("genesis_time"), "schemeID": info.get("schemeID"), "beaconID": (info.get("metadata") or {}).get("beaconID")}
        if fields != PIN_DRAND:
            raise Bad("external/drand-info.json이 고정한 quicknet 값과 다르다")
        report.add("drand.info", PASS, "drand 원문 info가 고정한 quicknet 체인 값과 같다")
    else:
        external_absent(report, "drand.info", bundle, "external/drand-info.json", statuses)


def check_drand_signature(report, bundle, ctx, statuses):
    round_no = ctx["pre_manifest"]["drandRound"]
    beacon = ctx["round"]["blind"]["finalize_beacon"]
    if beacon["round"] != round_no:
        raise Bad("회차 finalize_beacon 라운드가 pre_manifest drandRound와 다르다")
    signature = b64url(beacon["signature"])
    source = "round.json finalize_beacon"
    if "external/drand-beacon.json" in bundle.files:
        raw = bundle.json("external/drand-beacon.json")
        if raw.get("round") != round_no:
            raise Bad("external/drand-beacon.json 라운드가 다르다")
        external_signature = unhex(raw["signature"])
        if external_signature != signature:
            raise Bad("drand 원문 서명이 회차 finalize_beacon 서명과 다르다")
        if unhex(raw["randomness"]) != sha256(external_signature):
            raise Bad("drand 원문 randomness가 서명의 SHA-256이 아니다")
        source = "external/drand-beacon.json"
    else:
        external_absent(report, "drand.beacon_source", bundle, "external/drand-beacon.json", statuses)
    if not tc.bls_quicknet_verify(unhex(PIN_DRAND["public_key"]), round_no, signature):
        raise Bad(f"drand 라운드 {round_no} BLS 서명이 고정 quicknet 공개키로 맞지 않는다")
    if sha256(signature).hex() != beacon["randomness"]:
        raise Bad("finalize_beacon randomness가 서명의 SHA-256과 다르다")
    report.add("drand.signature", PASS, f"drand 라운드 {round_no}({iso(drand_time_ms(round_no))} 공개) BLS 서명이 고정 quicknet 공개키로 맞고 randomness가 회차 기록과 같다",
               source=source, drand_round=round_no, randomness=beacon["randomness"])




def rekor_note_signed(note, size, root):
    text, _, signatures = note.partition("\n\n")
    text = text + "\n"
    lines = text.split("\n")
    if len(lines) < 3 or lines[1] != str(size) or base64.b64decode(lines[2]) != root:
        raise Bad("Rekor checkpoint의 크기·루트가 포함 증명과 다르다")
    hint = bytes.fromhex(PIN_REKOR_LOG_ID)[:4]
    digest = sha256(text.encode("utf-8"))
    for line in signatures.splitlines():
        if not line.startswith("\u2014 "):
            continue
        encoded = line.rsplit(" ", 1)[-1]
        try:
            raw = base64.b64decode(encoded)
        except ValueError:
            continue
        if len(raw) > 4 and raw[:4] == hint and tc.ecdsa_verify("P-256", PIN_REKOR_KEY_DER, digest, raw[4:]):
            return
    raise Bad("Rekor checkpoint 서명이 고정 Rekor 키로 맞지 않는다")


def verify_rekor_entry(uuid, entry, anchor):
    body_b64 = entry["body"]
    body = base64.b64decode(body_b64)
    record = json.loads(body)
    if record.get("kind") != "hashedrekord" or record["spec"]["data"]["hash"]["algorithm"] != "sha256":
        raise Bad("Rekor 기록이 hashedrekord(sha256)가 아니다")
    document_sha = hashlib.sha256(anchor["document"].encode("utf-8")).hexdigest()
    if document_sha != anchor["document_sha256"] or record["spec"]["data"]["hash"]["value"].lower() != document_sha:
        raise Bad("Rekor 기록의 해시가 앵커 문서의 SHA-256과 다르다")
    if base64.b64decode(record["spec"]["signature"]["content"]) != base64.b64decode(anchor["signature"]):
        raise Bad("Rekor 기록의 서명이 앵커 서명과 다르다")
    leaf_hash = leaf(body)
    if not uuid.endswith(leaf_hash.hex()):
        raise Bad("Rekor uuid가 기록 본문의 leaf와 다르다")
    if entry["logID"] != PIN_REKOR_LOG_ID:
        raise Bad("Rekor logID가 고정 Rekor 키와 다르다")
    if entry["logIndex"] != anchor["log_index"]:
        raise Bad("Rekor logIndex가 앵커와 다르다")
    payload = '{"body":"%s","integratedTime":%d,"logID":"%s","logIndex":%d}' % (body_b64, entry["integratedTime"], entry["logID"], entry["logIndex"])
    set_der = base64.b64decode(entry["verification"]["signedEntryTimestamp"])
    if not tc.ecdsa_verify("P-256", PIN_REKOR_KEY_DER, sha256(payload.encode("utf-8")), set_der):
        raise Bad("Rekor SET(signedEntryTimestamp)가 고정 Rekor 키로 맞지 않는다")
    proof = entry["verification"]["inclusionProof"]
    root = rfc9162_inclusion(leaf_hash, proof["logIndex"], proof["treeSize"], [unhex(step) for step in proof["hashes"]])
    if root.hex() != proof["rootHash"]:
        raise Bad("Rekor 포함 증명이 rootHash에 닿지 않는다")
    rekor_note_signed(proof["checkpoint"], proof["treeSize"], root)
    return entry["integratedTime"]


def check_rekor(report, bundle, ctx, statuses):
    anchors = bundle.json("anchors.json") if "anchors.json" in bundle.files else None
    if anchors is None:
        raise Absent("anchors.json이 없다")
    pre_seq, fin_seq = ctx["seqs"]
    for key, seq, name in (("precommit_manifest", pre_seq, "external/rekor-precommit.json"), ("finalized", fin_seq, "external/rekor-finalized.json")):
        check_id = f"rekor.{'precommit' if key == 'precommit_manifest' else 'finalized'}"
        try:
            item = anchors[key]
            anchor = item["anchor"]
            if item["log_seq"] != seq:
                raise Bad("anchors.json 순번이 finalize-receipt와 다르다")
            if anchor is None:
                external_absent(report, check_id, bundle, name, statuses)
                continue
            if anchor["log_url"] != PIN_REKOR_URL:
                raise Bad("앵커가 Sigstore 공개 Rekor가 아니다")
            document = json.loads(anchor["document"])
            signed = document["signed_checkpoint"]
            if signed["checkpoint"]["tree_size"] != anchor["tree_size"] or anchor["tree_size"] <= seq:
                raise Bad("앵커 체크포인트 크기가 맞지 않는다")
            if not same_log(signed["checkpoint"], ctx["round_checkpoint"]):
                raise Bad("앵커 체크포인트가 다른 장부의 것이다")
            verify_signed_checkpoint(ctx["round"], signed)
            prove_inclusion(bundle, seq, ctx["leaves"][seq], signed["checkpoint"])
            stored = anchor["receipt"]
            stored_time = verify_rekor_entry(anchor["entry_uuid"], stored, anchor)
            if name in bundle.files:
                raw = bundle.json(name)
                if len(raw) != 1:
                    raise Bad(f"{name}에 기록이 하나가 아니다")
                (uuid, entry), = raw.items()
                integrated = verify_rekor_entry(uuid, entry, anchor)
                if entry["body"] != stored["body"] or integrated != stored_time:
                    raise Bad(f"{name} 원문이 앵커에 저장된 Rekor 응답과 다르다")
                source = name
            else:
                external_absent(report, f"{check_id}.source", bundle, name, statuses)
                source = "anchors.json receipt(탑로드가 보관한 Rekor 응답)"
            report.add(check_id, PASS,
                       f"{seq}번 항목을 담은 크기 {anchor['tree_size']} 체크포인트가 Rekor logIndex {anchor['log_index']}에 기록됐다(본문 해시·SET·포함 증명·checkpoint 서명 확인). "
                       f"integratedTime {iso(stored_time * 1000)}은 Rekor가 서명한 기록 시각일 뿐 독립 시각 증거가 아니다",
                       source=source, log_index=anchor["log_index"], integrated_time=stored_time)
        except Absent as error:
            report.add(check_id, MISSING, str(error))
        except (Bad, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            report.add(check_id, FAIL, f"{type(error).__name__}: {error}")




def sealed_leaves(bundle, round_doc):
    if round_doc["blind"].get("slots") is not None:
        return [slot["assignment_leaf"] for slot in round_doc["blind"]["slots"]]
    leaves = []
    count = round_doc["slot_count"]
    for start in range(1, count + 1, 1000):
        page = bundle.api(f"/v1/oripa-rounds/{round_doc['release_id']}/blind-slots?from={start}&to={min(count, start + 999)}")
        leaves.extend(slot["assignment_leaf"] for slot in page["slots"])
    return leaves


def salted_leaf(round_id, slot_no, card, salt):
    return leaf(thash("assignment-leaf-salted", PROTOCOL, round_id.encode(), u32(slot_no), unhex(card["card_uid"]), unhex(card["metadata_hash"]), unhex(salt)))


def card_leaf(round_id, card):
    return leaf(thash("card-leaf", PROTOCOL, round_id.encode(), unhex(card["card_uid"]), unhex(card["metadata_hash"]),
                      unhex(card["image_hash"]), unhex(card["custodian_receipt_hash"])))


def designated_pairs(round_doc):
    proofs = ([round_doc["designated"]] if round_doc.get("designated") else []) + list(round_doc.get("additional_designated") or [])
    return [(proof["slot_no"], proof["card_record"]["card_uid"]) for proof in proofs]


def designated_hash(round_id, pairs):
    slots = [slot for slot, _ in pairs]
    if any(b <= a for a, b in zip(slots, slots[1:])) or len({uid for _, uid in pairs}) != len(pairs):
        raise Bad("지정 칸 순서나 카드가 겹친다")
    parts = [round_id.encode(), u32(len(pairs))]
    for slot, uid in pairs:
        parts += [u32(slot), unhex(uid)]
    return thash("designated-assignment", PROTOCOL, *parts)


def shuffle_assign(round_id, inventory_root, secret, randomness, uids, pairs):
    canonical_uids = sorted(uids, key=bytes.fromhex)
    if not canonical_uids or len(set(canonical_uids)) != len(canonical_uids):
        raise Bad("카드 목록이 비었거나 겹친다")
    digest = designated_hash(round_id, pairs)
    reserved = {uid for _, uid in pairs}
    free = [uid for uid in canonical_uids if uid not in reserved]
    xof = hashlib.shake_256(frame("shuffle", PROTOCOL, round_id.encode(), unhex(inventory_root), digest, unhex(secret), unhex(randomness)))
    stream = xof.digest(max(64, 16 * len(free) + 64))
    position = [0]

    def take(count):
        nonlocal stream
        while position[0] + count > len(stream):
            stream = xof.digest(len(stream) * 2)
        chunk = stream[position[0]:position[0] + count]
        position[0] += count
        return chunk

    def below(bound):
        if bound == 1:
            return 0
        bits = (bound - 1).bit_length()
        width = (bits + 7) // 8
        while True:
            value = int.from_bytes(take(width), "big") & ((1 << bits) - 1)
            if value < bound:
                return value

    for index in range(len(free) - 1, 0, -1):
        selected = below(index + 1)
        free[index], free[selected] = free[selected], free[index]
    by_slot = dict(pairs)
    out, cursor = [], 0
    for slot in range(1, len(canonical_uids) + 1):
        if slot in by_slot:
            out.append(by_slot[slot])
        else:
            out.append(free[cursor])
            cursor += 1
    return out, digest


def verify_path(start, index, steps, root, count):
    value, width, level = start, count, 0
    while width > 1:
        if level >= len(steps) or steps[level]["level"] != level:
            raise Bad("배정 경로 단계가 맞지 않는다")
        step = steps[level]
        side = "LEFT" if index % 2 else ("RIGHT" if index + 1 < width else "PROMOTE")
        if step["side"] != side:
            raise Bad("배정 경로 모양이 맞지 않는다")
        if side == "PROMOTE":
            if step["sibling"] is not None:
                raise Bad("배정 경로 모양이 맞지 않는다")
        else:
            sibling = unhex(step["sibling"])
            value = node(sibling, value) if side == "LEFT" else node(value, sibling)
        index //= 2
        width = (width + 1) // 2
        level += 1
    if level != len(steps) or value.hex() != root:
        raise Bad("배정 경로가 assignment_root에 닿지 않는다")


def check_opening(report, bundle, ctx, slot_no):
    round_doc = ctx["round"]
    round_id = round_doc["release_id"]
    proof = None
    for designated in [round_doc.get("designated")] + list(round_doc.get("additional_designated") or []):
        if designated and designated["slot_no"] == slot_no:
            proof = designated
    if proof is None:
        try:
            proof = bundle.api(f"/v1/oripa-rounds/{round_id}/slots/{slot_no}/proof")
        except Absent:
            report.add("assignment.slot", NOTE, f"{slot_no}번 팩은 열린 기록이 없다(미개봉)")
            return
    release = (proof.get("open_receipt") or {}).get("release")
    if release is None:
        report.add("assignment.slot", NOTE, f"{slot_no}번 팩은 열린 기록이 없다(미개봉)")
        return
    commit = release["commit"]["commit"]
    card = proof["card_record"]
    computed = salted_leaf(round_id, slot_no, card, proof["leaf_salt"])
    if (commit["slot_no"], commit["round_id"], commit["assignment_root"]) != (slot_no, round_id, round_doc["assignment_root"]) \
            or release["card_uid"] != card["card_uid"] or release["metadata_hash"] != card["metadata_hash"] or release["leaf_salt"] != proof["leaf_salt"]:
        raise Bad(f"{slot_no}번 개봉 영수증이 팩 증명과 다르다")
    if computed.hex() != commit["assignment_leaf"] or computed.hex() != proof["assignment_leaf"]:
        raise Bad(f"{slot_no}번 봉인값이 다시 계산한 값과 다르다")
    verify_path(computed, slot_no - 1, proof["assignment_proof"], round_doc["assignment_root"], round_doc["slot_count"])
    key = unhex(ctx["pre_manifest"]["blind_enclave_pubkey"])
    c = thash("blind-open-commit-v1", PROTOCOL, canonical(commit))
    r = thash("blind-open-receipt-v1", PROTOCOL, c, unhex(release["card_uid"]), unhex(release["metadata_hash"]), unhex(release["leaf_salt"]), u32(release["card_index"]))
    if not tc.ed25519_verify(key, c, b64url(release["commit"]["signature"])) or not tc.ed25519_verify(key, r, b64url(release["receipt_signature"])):
        raise Bad(f"{slot_no}번 개봉 서명이 금고 키로 맞지 않는다")
    report.add("assignment.slot", PASS, f"{slot_no}번 팩 봉인값·배정 경로·금고 서명이 판매 전 배정 루트와 맞는다(금고 키의 attestation은 이 스크립트가 보지 않는다)")


def audit_bundle_bytes(bundle):
    if "audit-bundle.json" in bundle.files:
        return bundle.raw("audit-bundle.json")
    if "audit.json" not in bundle.files:
        return None
    audit = bundle.json("audit.json")
    if audit.get("bundle") is None:
        return None
    return bytes(audit["bundle"]["bytes"])


def check_assignment_root(report, bundle, ctx):
    round_doc = ctx["round"]
    round_id = round_doc["release_id"]
    leaves = sealed_leaves(bundle, round_doc)
    if len(leaves) != round_doc["slot_count"] or any(value is None for value in leaves):
        raise Absent("칸별 assignment_leaf가 모두 있지 않다")
    if promote_root([unhex(value) for value in leaves]).hex() != round_doc["assignment_root"]:
        raise Bad("칸별 assignment_leaf로 만든 루트가 assignment_root와 다르다")
    report.add("assignment.root", PASS, f"{len(leaves)}칸의 판매 전 봉인값이 assignment_root를 다시 만든다")


def check_reshuffle(report, bundle, ctx):
    round_doc = ctx["round"]
    round_id = round_doc["release_id"]
    leaves = sealed_leaves(bundle, round_doc)
    raw = audit_bundle_bytes(bundle)
    if raw is None:
        state = round_doc.get("state")
        status = PENDING if state not in ("CLOSED", "AUDITED") else MISSING
        report.add("assignment.reshuffle", status, f"감사 묶음이 없다(회차 상태 {state}). 판매가 끝나고 공개되면 처음 배정을 다시 섞어 볼 수 있다")
        return
    audit = json.loads(raw)
    if "pages" in audit and audit["pages"] is not None:
        roster, slots = [], []
        for page in audit["pages"]:
            body = bundle.json(f"audit-page-{page['page_no']}.json")
            data = bytes(body["bytes"])
            if hashlib.sha256(data).hexdigest() != page["sha256"]:
                raise Bad(f"감사 쪽 {page['page_no']} SHA-256이 묶음 목록과 다르다")
            parsed = json.loads(data)
            roster += parsed["roster"]
            slots += parsed["slots"]
    else:
        roster, slots = audit["material"]["roster"], audit["disclosure"]["slots"]
    pre = ctx["pre_manifest"]
    secret = audit["disclosure"]["round_secret"]
    sorted_cards = sorted(roster, key=lambda card: bytes.fromhex(card["card_uid"]))
    inventory_root = promote_root([card_leaf(round_id, card) for card in sorted_cards]).hex()
    if inventory_root != pre["inventoryRoot"] or inventory_root != round_doc["inventory_root"]:
        raise Bad("감사 카드 목록의 재고 루트가 판매 전 inventoryRoot와 다르다")
    if thash("seed-commit", PROTOCOL, round_id.encode(), unhex(inventory_root), unhex(secret)).hex() != pre["seedCommit"]:
        raise Bad("공개된 round_secret의 seed commit이 판매 전 seedCommit과 다르다")
    beacon = audit["material"]["beacon"]
    randomness = sha256(b64url(beacon["signature"])).hex()
    if beacon["round"] != pre["drandRound"] or randomness != round_doc["blind"]["finalize_beacon"]["randomness"]:
        raise Bad("감사 묶음의 drand beacon이 회차 기록과 다르다")
    pairs = designated_pairs(round_doc)
    assigned, digest = shuffle_assign(round_id, inventory_root, secret, randomness, [card["card_uid"] for card in roster], pairs)
    if pre.get("designatedAssignmentHash") is not None and pre["designatedAssignmentHash"] != digest.hex():
        raise Bad("지정 해시가 판매 전 designatedAssignmentHash와 다르다")
    by_uid = {card["card_uid"]: card for card in roster}
    differs = []
    replay_leaves = []
    for index, uid in enumerate(assigned):
        slot_no = index + 1
        salt = thash("assignment-salt", PROTOCOL, round_id.encode(), unhex(secret), u32(slot_no)).hex()
        value = salted_leaf(round_id, slot_no, by_uid[uid], salt)
        replay_leaves.append(value)
        disclosed = slots[index] if index < len(slots) else None
        if disclosed is None or disclosed["slot_no"] != slot_no or disclosed["card_uid"] != uid or disclosed["leaf_salt"] != salt or value.hex() != leaves[index]:
            differs.append(slot_no)
    if len(slots) != len(assigned) or differs:
        raise Bad(f"다시 섞은 배정이 판매 전 기록과 다른 칸: {differs[:20]}")
    if promote_root(replay_leaves).hex() != round_doc["assignment_root"] or audit["disclosure"]["assignment_root"] != round_doc["assignment_root"]:
        raise Bad("다시 섞은 배정 루트가 assignment_root와 다르다")
    report.add("assignment.reshuffle", PASS, f"공개된 seed·카드 목록·drand 난수로 {len(assigned)}칸을 다시 섞은 결과가 판매 전 봉인값과 모두 같다")




def main(argv):
    args = list(argv)
    json_out = None
    if "--json" in args:
        index = args.index("--json")
        json_out = args[index + 1]
        del args[index:index + 2]
    target = args[0] if args else os.path.dirname(os.path.abspath(__file__))
    try:
        bundle = Bundle.open(target)
    except (zipfile.BadZipFile, OSError, ValueError) as error:
        print(f"FAIL     bundle.open: 묶음을 열 수 없다({type(error).__name__}: {error})")
        print("RESULT FAILED")
        return 1
    report = Report()
    ctx = {"bundle": bundle}
    run_check(report, "bundle.manifest", lambda: check_manifest(report, bundle))
    run_check(report, "trust.pins", lambda: check_trust(report, bundle, ctx))
    try:
        ctx["round"] = round_doc = bundle.json("round.json")
        pre_bytes = bytes(round_doc["pre_manifest"]["bytes"])
        if thash("blind-pre-manifest-v1", pre_bytes).hex() != round_doc["pre_manifest_hash"]:
            raise Bad("pre_manifest_hash가 pre_manifest 바이트와 다르다")
        ctx["pre_manifest"] = json.loads(pre_bytes)
        if ctx["pre_manifest"]["roundId"] != round_doc["release_id"]:
            raise Bad("pre_manifest roundId가 회차와 다르다")
    except Absent as error:
        report.add("round", MISSING, str(error))
    except (Bad, KeyError, TypeError, ValueError) as error:
        report.add("round", FAIL, f"{type(error).__name__}: {error}")
    if "pre_manifest" in ctx:
        statuses = None
        try:
            statuses = external_status(bundle)
        except Bad as error:
            report.add("external.status", FAIL, str(error))
        if statuses is None and "external/status.json" not in bundle.files:
            report.add("external.status", MISSING, "external/status.json이 없다(이전 형식 묶음). drand·Rekor 원문이 묶음에 없다")
        run_check(report, "log.sealed", lambda: check_log(report, bundle, ctx))
        if "leaves" in ctx:
            run_check(report, "log.precommit", lambda: check_precommit_checkpoint(report, bundle, ctx))
            run_check(report, "tsa.sale_before", lambda: check_tsa_sale(report, ctx))
            if "precommit_signed" in ctx:
                run_check(report, "tsa.precommit_before_drand", lambda: check_tsa_precommit(report, ctx))
            run_check(report, "rekor", lambda: check_rekor(report, bundle, ctx, statuses))
        run_check(report, "drand.info", lambda: check_drand_info(report, bundle, statuses))
        run_check(report, "drand.signature", lambda: check_drand_signature(report, bundle, ctx, statuses))
        run_check(report, "assignment.root", lambda: check_assignment_root(report, bundle, ctx))
        run_check(report, "assignment.reshuffle", lambda: check_reshuffle(report, bundle, ctx))
        evidence = bundle.json("seal-evidence.json") if "seal-evidence.json" in bundle.files else {}
        requested = (evidence.get("requested_slot") or {}).get("slot_no")
        if requested is not None:
            run_check(report, "assignment.slot", lambda: check_opening(report, bundle, ctx, requested))
    verdict = report.verdict()
    result = {
        "verifier": VERIFIER_VERSION,
        "bundle": bundle.folder,
        "verdict": verdict,
        "checks": report.checks,
        "pins": {"drand_chain_hash": PIN_DRAND["hash"], "sigstore_trusted_root_sha256": PIN_TRUSTED_ROOT_SHA256,
                 "rekor_log_id": PIN_REKOR_LOG_ID, "tsa_root_sha256": PIN_TSA_ROOT_SHA256},
        "verifier_sha256": {name: hashlib.sha256(bundle.files[name]).hexdigest() for name in ("verify.py", "topload_crypto.py") if name in bundle.files},
    }
    for check in report.checks:
        print(f"{check['status']:<8} {check['id']} [{check['label']}]: {check['detail']}")
    print(f"RESULT {verdict}")
    if json_out:
        with open(json_out, "w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
    return {"VERIFIED": 0, "FAILED": 1, "INCOMPLETE": 2}[verdict]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

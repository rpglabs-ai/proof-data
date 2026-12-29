import hashlib, json, os
H = lambda b: hashlib.sha256(b).digest()
def jcs(v):
    if v is None or isinstance(v, bool): return json.dumps(v)
    if isinstance(v, int): return str(v)
    if isinstance(v, str): return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list): return "[" + ",".join(jcs(i) for i in v) + "]"
    return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + jcs(v[k]) for k in sorted(v, key=lambda k: k.encode("utf-16-be"))) + "}"
def T(tag, *parts):
    d = ("topload/oripa/v2/" + tag).encode(); o = len(d).to_bytes(2, "big") + d
    for p in parts: o += len(p).to_bytes(4, "big") + p
    return H(o)
P = b"topload/oripa/v2"
here = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(here, "ledger.json"), encoding="utf-8"))
pre = json.load(open(os.path.join(here, "entry-precommit.json"), encoding="utf-8"))
fin = json.load(open(os.path.join(here, "entry-finalized.json"), encoding="utf-8"))
ok = True
def line(name, cond, msg):
    global ok
    ok = ok and cond; print(("PASS " if cond else "FAIL ") + f" {name}: {msg}")
for e in (pre, fin):
    lh = H(b"\x00" + T("log-leaf", P, jcs(e).encode())).hex()
    line(f"leaf {e['seq']}", lh == L["leaf_hashes"][str(e["seq"])], f"{e['event']} 원문의 leaf = ledger.json leaf_hashes")
m = pre["body"]["manifest"]; R = L["release_id"]
line("pre_manifest", T("blind-pre-manifest-v1", jcs(m).encode()).hex() == pre["body"]["preManifestHash"] == fin["body"]["preManifestHash"], "판매 전 manifest 해시가 두 항목에서 같음")
line("회차", pre["event"] == "round.precommit.manifest" and pre["body"]["releaseId"] == R and fin["event"] == "round.finalized" and fin["body"]["roundId"] == R and L["precommit_seq"] == pre["seq"], f"두 항목이 회차 {R}의 것")
line("시각 기준", m["openTimeUnixMs"] == L["open_time_ms"] and m["drandRound"] == L["drand_round"] == fin["body"]["drandRound"], f"판매 시작 {m['openTimeUnixMs']}, drand {m['drandRound']}가 3a에서 쓴 값과 같음")
V = json.load(open(os.path.join(here, "round-values.json"), encoding="utf-8"))
line("봉인값", V["release_id"] == R and m["inventoryRoot"] == V["inventory_root"] and m["seedCommit"] == V["seed_commit"] and m["cardCount"] == V["card_count"] and fin["body"]["assignmentRoot"] == V["assignment_root"], "장부 항목의 봉인값 4개가 round-values.json(이 회차 공개 봉인값)과 같음")
print("봉인값 inventory_root", m["inventoryRoot"], "seed_commit", m["seedCommit"], "card_count", m["cardCount"], "assignment_root", fin["body"]["assignmentRoot"])
print("RESULT", "VERIFIED" if ok else "FAILED")

# 탑팩 증명 자료 묶음 검증

이 폴더는 TOPLOAD 탑팩 회차 하나의 공개 증명 자료다. 인터넷 없이 검증한다.

검증기 두 파일(`verify.py`, `topload_crypto.py`)만 묶음 밖 빈 폴더로 복사해 `python3 -I -B`로 실행한다.
묶음 폴더 안에서 실행하면 그 폴더에 심어 둔 `json.py`나 `__pycache__/*.pyc`가 검증기 대신 실행돼 결과를 위조할 수 있다.
이 폴더 안에서 아래를 그대로 실행한다.

```sh
B="$PWD"
D=$(mktemp -d) &&
cp "$B/verify.py" "$B/topload_crypto.py" "$D/" &&
cd "$D" && { python3 -I -B "$D/verify.py" "$B" --json "$D/report.json"; echo "REPORT $D/report.json"; }
```

마지막 줄의 `report.json`에 판정과 고정 신뢰값(`pins`)이 있다.

Python 3.10 이상 표준 라이브러리와 같은 폴더의 `topload_crypto.py`(BLS12-381·Ed25519·ECDSA·RFC 3161 검증)만 쓴다.
암호 계산을 새로 짜지 말고 이 스크립트를 실행한 뒤 결과를 읽는다. 실행되는 것은 복사한 두 파일뿐이니 의심되면 그 두 파일을 직접 읽는다.

## 결과 읽기

줄마다 `상태 항목 [표기]: 설명`이고 마지막 줄이 `RESULT <판정>`이다.

| 상태 | 표기 | 뜻 |
| --- | --- | --- |
| `PASS` | 확인됨 | 계산한 값이 기록과 같다 |
| `FAIL` | 불일치 | 계산한 값이 기록과 다르다. 이 묶음은 검증에 실패했다 |
| `MISSING` | 자료 없음(신뢰 자료면 신뢰 루트 미확인) | 필요한 자료가 묶음에 없다. 성공이 아니다 |
| `PENDING` | 판매 종료 후 확인(처음 배정) 또는 아직 없음 | 아직 생기지 않은 자료다(예: 판매 중이라 감사 자료가 없거나 아직 Rekor에 올라가지 않은 기록). 성공이 아니다 |
| `NOTE` | 참고 | 판정에 영향이 없는 참고 |

| 판정 | 종료 코드 | 뜻 |
| --- | --- | --- |
| `VERIFIED` | 0 | 모든 항목이 PASS 또는 NOTE |
| `FAILED` | 1 | FAIL이 하나라도 있다 |
| `INCOMPLETE` | 2 | FAIL은 없지만 MISSING·PENDING이 있다 |

## 확인하는 것

| 항목 | 내용 |
| --- | --- |
| `bundle.manifest` | `manifest.json`에 적힌 파일 전부의 SHA-256·크기, 빠진 파일·더해진 파일. 묶음 안 목록이라 위조를 막지는 못하고 누락·손상을 잡는다 |
| `trust.pins` | 묶음의 신뢰 자료(`trust-sources.json`, `trust/sigstore-trusted_root.json`, `sigstore-tsa-chain.pem`, `external/drand-info.json`)가 스크립트에 고정한 값과 같은지 |
| `log.sealed` | `round.finalized`·`round.precommit.manifest` 장부 항목이 회차 체크포인트에 포함되는지, 체크포인트 Ed25519 서명과 witness 서명 |
| `tsa.sale_before` | 회차 봉인 체크포인트의 Sigstore TSA RFC 3161 시각 토큰. 시각 상한(genTime + accuracy)이 판매 시작보다 앞서는지 |
| `tsa.precommit_before_drand` | 판매 전 기록을 처음 담은 체크포인트가 drand 라운드 공개보다 앞서는지(뽑아 보고 고를 수 없었는지) |
| `drand.*` | drand quicknet 원문 info가 고정 체인 값과 같은지, 라운드 BLS 서명이 고정 공개키로 맞는지, randomness = SHA-256(서명)이 회차 기록과 같은지 |
| `rekor.precommit`·`rekor.finalized` | 두 장부 항목을 담은 체크포인트가 Sigstore Rekor에 기록됐는지. 기록 본문 해시 = 앵커 문서 SHA-256, SET(signedEntryTimestamp), 포함 증명, Rekor checkpoint 서명을 고정 Rekor 키로 확인 |
| `assignment.root` | 칸별 판매 전 봉인값이 `assignment_root`를 다시 만드는지 |
| `assignment.reshuffle` | 판매 종료 뒤 공개된 seed·카드 목록·drand 난수로 전체 배정을 다시 섞어 판매 전 봉인값과 같은지 |
| `assignment.slot` | 칸 번호를 붙여 받은 묶음이면 그 팩의 개봉 영수증·배정 경로·금고 서명 |

## 신뢰의 기준

묶음 안에 들어 있는 키와 인증서는 그것만으로 믿지 않는다. 스크립트는 아래 값을 코드에 고정하고 묶음 자료를 이 값과 비교한다.
고정값이 맞는지는 공식 출처나 이미 알고 있는 값과 직접 대조한다.

| 대상 | 고정값 | 공식 출처 |
| --- | --- | --- |
| drand quicknet chain hash | `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971` | `https://api.drand.sh/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/info`, drand 문서 |
| drand quicknet 공개키 | `83cf0f28…ece45a`(전체는 `trust-sources.json`), period 3초, genesis 1692803367, scheme `bls-unchained-g1-rfc9380` | 위와 같다 |
| Sigstore trusted_root.json | SHA-256 `6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66`(TUF targets v14) | `https://github.com/sigstore/root-signing` 커밋 `e49f0191bb84f143d8ef42d217ffc413664a6f19`의 `targets/trusted_root.json` |
| Rekor 공개 로그 키 | log id(키 SPKI의 SHA-256) `c0d23d6ad406973f9559f3ba2d1ca01f84147d8ffc5b8445c224f98b9591801d` | 위 trusted_root.json의 `tlogs` |
| Sigstore TSA 루트 인증서 | SHA-256 `2aca8fea5d3ce48b01cc77076293c280e6c23ffe44034757ee7833ca9f45d633` | 위 trusted_root.json의 `timestampAuthorities` |

회사 장부의 Ed25519 키와 witness 키, 금고 키는 회차 기록(`round.json`)에서 온다. 이 키들이 회사 밖에서 보증되는 지점은
Sigstore TSA 시각 토큰과 Rekor 기록, drand 서명이다.

## 시각의 뜻

- 판매 시작 전에 봉인됐다는 시각 증거는 Sigstore TSA RFC 3161 토큰이다(`tsa.sale_before`).
- Rekor v1 `integratedTime`은 Rekor가 서명한 기록 시각이지만 독립 시각 기관의 보증이 아니다. 판매 전 판정에 쓰지 않고 참고로만 적는다.
  Rekor 기록이 판매 뒤에 생겼다면 그 시점 이후 장부가 바뀌지 않았다는 증인이다.
- drand 라운드 공개 시각 = 1692803367 + (라운드 − 1) × 3초.

## 외부 원문

`external/`의 drand info·beacon과 Rekor 기록은 묶음을 만들 때 탑로드 서버가 공식 주소에서 받은 응답 그대로다.
받지 못했거나 아직 없으면 파일이 없고 `external/status.json`에 `missing`·`pending`과 이유가 있다. 검증기는 이것을 성공으로 세지 않는다.
Rekor 원문이 없어도 `anchors.json`에 보관된 Rekor 응답을 고정 Rekor 키로 검증하지만, 원문 누락은 `MISSING`으로 남는다.

## 이 스크립트가 보지 않는 것

- 금고(enclave) 키의 하드웨어 attestation과 승인된 이미지 측정값. 공개 검증기 `oripa-blind-verify`가 확인한다.
- 실물 카드, 등급, 보관 상태.

## 기대 출력 예

운영 회차 `01M8CX9254Y3CVQ6313KVKV9T8`(판매 종료·감사 공개, 300칸, 2026-12-08 자료)의 출력:

```text
PASS     bundle.manifest [확인됨]: 파일 22개가 manifest의 SHA-256·크기와 같다(묶음 안 목록이라 위조 방지가 아니라 누락·손상 확인용이다)
PASS     trust.pins [확인됨]: 묶음의 신뢰 자료가 검증기 고정값과 같다. 이 고정값 자체는 공식 출처(VERIFY.md·trust-sources.json)와 따로 대조해야 독립 신뢰가 된다
PASS     log.sealed [확인됨]: 476번 round.finalized와 470번 round.precommit.manifest가 서명·witness가 맞는 크기 477 회차 체크포인트에 포함된다(회사 장부 키 기준)
PASS     log.precommit [확인됨]: 470번 항목을 처음 담은 크기 472 체크포인트의 서명·witness가 맞고, 회차 체크포인트의 앞부분이다
PASS     tsa.sale_before [확인됨]: 회차 봉인 체크포인트가 Sigstore TSA RFC 3161 기준 2026-11-27T04:58:05.000Z 이전에 있었다. 판매 시작 2026-11-27T05:00:00.000Z보다 앞선다
PASS     tsa.precommit_before_drand [확인됨]: precommit 체크포인트가 2026-11-27T04:42:28.000Z 이전에 있었고 drand 라운드 34317372 공개 2026-11-27T04:58:00.000Z보다 앞선다(뽑아 보고 고를 수 없음)
PASS     rekor.precommit [확인됨]: 470번 항목을 담은 크기 472 체크포인트가 Rekor logIndex 4141725144에 기록됐다(본문 해시·SET·포함 증명·checkpoint 서명 확인). integratedTime 2026-11-27T04:46:18.000Z은 Rekor가 서명한 기록 시각일 뿐 독립 시각 증거가 아니다
PASS     rekor.finalized [확인됨]: 476번 항목을 담은 크기 479 체크포인트가 Rekor logIndex 4141989358에 기록됐다(본문 해시·SET·포함 증명·checkpoint 서명 확인). integratedTime 2026-11-27T05:06:18.000Z은 Rekor가 서명한 기록 시각일 뿐 독립 시각 증거가 아니다
PASS     drand.info [확인됨]: drand 원문 info가 고정한 quicknet 체인 값과 같다
PASS     drand.signature [확인됨]: drand 라운드 34317372(2026-11-27T04:58:00.000Z 공개) BLS 서명이 고정 quicknet 공개키로 맞고 randomness가 회차 기록과 같다
PASS     assignment.root [확인됨]: 300칸의 판매 전 봉인값이 assignment_root를 다시 만든다
PASS     assignment.reshuffle [확인됨]: 공개된 seed·카드 목록·drand 난수로 300칸을 다시 섞은 결과가 판매 전 봉인값과 모두 같다
RESULT VERIFIED
```

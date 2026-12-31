# 탑팩 증명 자료 묶음 검증

이 폴더는 TOPLOAD 탑팩 회차 하나의 공개 증명 자료다. 인터넷 없이 검증한다.

검증기 두 파일(`verify.py`, `topload_crypto.py`)만 묶음 밖 빈 폴더로 복사해 `python3 -I -B`로 실행한다.
묶음 폴더 안에서 실행하면 그 폴더에 심어 둔 `json.py`나 `__pycache__/*.pyc`가 검증기 대신 실행돼 결과를 위조할 수 있다.
이 폴더 안에서 아래를 그대로 실행한다.

```sh
B="$PWD"
D=$(mktemp -d) &&
cp "$B/verify.py" "$B/topload_crypto.py" "$D/" &&
cd "$D" && { s=0; python3 -I -B "$D/verify.py" "$B" --json "$D/report.json" || s=$?; test -f "$D/report.json" && echo "REPORT $D/report.json"; (exit $s); }
```

명령의 종료 코드는 검증기 판정을 그대로 따른다(VERIFIED 0, FAILED 1, INCOMPLETE 2). 보고서가 쓰였을 때만 마지막 줄에 `REPORT <경로>`가 나오고, 그 `report.json`에 판정과 고정 신뢰값(`pins`)이 있다.

Python 3.10 이상 표준 라이브러리와 같은 폴더의 `topload_crypto.py`(BLS12-381·Ed25519·ECDSA·RFC 3161 검증과 AWS Nitro 확인서 해석)만 쓴다.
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
| `trust.pins` | 묶음의 신뢰 자료(`trust-sources.json`, `trust/sigstore-trusted_root.json`, `sigstore-tsa-chain.pem`, `external/drand-info.json`)가 스크립트에 고정한 값과 같은지. 금고 측정값 목록은 고정한 목록의 일부여도 된다(새 금고를 더하기 전에 받은 묶음과, 전부터 쓰던 금고의 회차 묶음). 전체 목록은 이 `verify.py`의 `PIN_NITRO_PCRS`에 있다. 회차의 증거는 늘 고정한 목록으로 본다 |
| `log.sealed` | `round.finalized`·`round.precommit.manifest` 장부 항목이 회차 체크포인트에 포함되는지, 체크포인트 Ed25519 서명과 봉인된 pin의 witness 서명, 체크포인트의 장부 식별(protocol, origin, environment)이 봉인된 확인서 claims와 같은지 |
| `log.single_commitment` | 회차 체크포인트까지의 장부 항목 전부로 루트를 다시 만들고 같은 회차의 다른 약속(재고 루트, 씨앗 약속, 보너스 약속)이 없는지 확인한다. 회차 ID를 읽을 수 없는 약속이 있어도 검사를 계속한다. 불일치가 확인되면 `FAIL`, 불일치 없이 소속을 모르는 약속만 남으면 `MISSING`이다 |
| `manifest.attachments` | 2세대 회차(`manifestVersion: 2`)면 `round.json`의 확인서 묶음·상태 증거·확정 확인서 원문이 장부 항목에 봉인된 지문(SHA-256·길이·형식)과 같은지, 두 공개문이 같은 세대인지. 1세대 회차는 원문이 장부 항목 안에 있어 모양만 본다 |
| `tsa.sale_before` | 회차 봉인 체크포인트의 Sigstore TSA RFC 3161 시각 토큰. 시각 상한(genTime + accuracy)이 판매 시작보다 앞서는지 |
| `tsa.precommit_before_drand` | 판매 전 기록을 처음 담은 체크포인트가 drand 라운드 공개보다 앞서는지(뽑아 보고 고를 수 없었는지) |
| `drand.*` | drand quicknet 원문 info가 고정 체인 값과 같은지, 라운드 BLS 서명이 고정 공개키로 맞는지, randomness = SHA-256(서명)이 회차 기록과 같은지 |
| `enclave.signature` | 금고(AWS Nitro Enclave)가 낸 확인서 두 개(판매 준비 확인서, 배정 확정 확인서)의 COSE_Sign1 ES384 서명과, 확인서에 든 인증서 체인이 고정한 AWS Nitro 루트 인증서까지 이어지는지. 인증서 유효 기간은 확인서 안의 서명 시각으로 본다 |
| `enclave.measurement` | 두 확인서의 PCR0, PCR1, PCR2(금고 프로그램 이미지 측정값)가 판매 전 공개문의 금고 측정값과 바이트가 같고 그 값이 스크립트에 고정한 공개 측정값에 있는지. 배정 확정 확인서가 없으면 MISSING이다 |
| `enclave.binding` | 회차가 공개한 pin, 금고 키, 확인서 원문과 해시, 공급자, 측정값이 봉인된 값과 같은지, 판매 준비 확인서의 user_data가 금고 claims 해시이고 그 안의 금고 서명 키가 판매 전 공개문의 금고 키와 같은지, 배정 확정 확인서의 nonce와 user_data가 이 회차의 assignment_root, drand 난수, seedCommit, 판매 전 공개문 해시로 만든 값과 같은지 |
| `enclave.before_sale` | 두 확인서 안의 AWS 서명 시각이 판매 시작보다 앞서는지, 회차 체크포인트 뒤 300초 안과 drand 공개 앞 300초 안의 저장 문서 시각 규칙에 맞는지. 상한은 이 회차 항목이 포함된 체크포인트의 발행 시각과 Sigstore 시각 토큰 상한 중 이른 쪽이다. 배정 확정 확인서가 없거나, `enclave.binding`·포함 증명·확인서 원문 대조가 확인되지 않거나, 운영(aws-nitro) 회차에 Sigstore 시각 토큰 상한이 없으면 MISSING이다 |
| `rekor.precommit`·`rekor.finalized` | 두 장부 항목을 담은 체크포인트가 Sigstore Rekor에 기록됐는지. 기록 본문 해시 = 앵커 문서 SHA-256, SET(signedEntryTimestamp), 포함 증명, Rekor checkpoint 서명을 고정 Rekor 키로 확인 |
| `assignment.root` | 칸별 판매 전 봉인값이 `assignment_root`를 다시 만드는지 |
| `assignment.reshuffle` | 판매 종료 뒤 공개된 seed·카드 목록·drand 난수로 전체 배정을 다시 섞어 판매 전 봉인값과 같은지 |
| `assignment.slot` | 칸 번호를 붙여 받은 묶음이면 그 팩의 개봉 영수증·배정 경로·금고 서명 |

## 신뢰의 기준

검증기 v4는 `a7bcc78c0d` 빌드의 운영용·시험용 금고 측정값을 추가한다. 두 번 빌드한 결과는 환경별로 일치했다.
값은 `verify.py`의 `PIN_NITRO_PCRS`와 `trust-sources.json`에 있으며, 이 목록에 있다는 사실만으로 실제 배포나 회차 승인이 입증되지는 않는다.
이미 발급한 회차는 기존 검증기와 목록으로 계속 검사한다. `8370bd8bd` 이전 금고의 v3 묶음은 신뢰 목록만 v2다.

묶음 안에 들어 있는 키와 인증서는 그것만으로 믿지 않는다. 스크립트는 아래 값을 코드에 고정하고 묶음 자료를 이 값과 비교한다.

### 고정값 대조

고정값이 공식 출처의 값과 같아야 검증 결과를 믿을 수 있다. 아래 값은 공식 페이지를 웹 읽기 도구나 브라우저로 직접 열면 같은 글자로 나온다(공식 페이지가 기준이고 API 주소는 보조다).
계산 칸이 인터넷을 못 써도 웹 읽기 도구는 공식 페이지를 열 수 있어서, 값마다 같으면 PASS, 다르면 FAIL로 대조 결과를 남길 수 있다.

| 고정값 | 값 | 공식 페이지(볼 곳) / 보조 API 주소 | 검증기 위치 |
| --- | --- | --- | --- |
| drand quicknet 체인 해시 | `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971` | `https://docs.drand.love/blog/2023/10/16/quicknet-is-live/`(chain hash) / `https://api.drand.sh/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/info`(`hash`) | verify.py 27줄 `PIN_DRAND` `hash` |
| drand quicknet 공개키 | `83cf0f2896adee7eb8b5f01fcad3912212c437e0073e911fb90022d3e760183c8c4b450b6a0a6c3ac6a5776a2d1064510d1fec758c921cc22b0e17e63aaf4bcb5ed66304de9cf809bd274ca73bab4af5a6e9c76a4bc09e76eae8991ef5ece45a`, period 3초, genesis 1692803367, scheme `bls-unchained-g1-rfc9380` | `https://docs.drand.love/blog/2023/10/16/quicknet-is-live/`(public key) / 위 API 주소(`public_key`, `period`, `genesis_time`, `schemeID`) | verify.py 27줄 `PIN_DRAND` `public_key` |
| Rekor 공개 로그 키 | `MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE2G2Y+2tabdTV5BcGiBIx0a9fAFwrkBbmLSGtks4L3qX6yYY0zufBnhC8Ur/iy55GhWP/9A/bY2LhC30M9+RYtw==` | `https://github.com/sigstore/root-signing/blob/main/targets/trusted_root.json`(`tlogs`의 `publicKey.rawBytes`) / `https://rekor.sigstore.dev/api/v1/log/publicKey`(BEGIN과 END 사이 본문) | verify.py 37줄 `PIN_REKOR_KEY_DER`, 그 키의 SHA-256 `c0d23d6ad406973f9559f3ba2d1ca01f84147d8ffc5b8445c224f98b9591801d`가 verify.py 40줄 `PIN_REKOR_LOG_ID` |
| Sigstore TSA 루트 인증서 | `MIIB9zCCAXygAwIBAgIUV7f0GLDOoEzIh8LXSW80OJiUp14wCgYIKoZIzj0EAwMwOTEVMBMGA1UEChMMc2lnc3RvcmUuZGV2MSAwHgYDVQQDExdzaWdzdG9yZS10c2Etc2VsZnNpZ25lZDAeFw0yNTA0MDgwNjU5NDNaFw0zNTA0MDYwNjU5NDNaMDkxFTATBgNVBAoTDHNpZ3N0b3JlLmRldjEgMB4GA1UEAxMXc2lnc3RvcmUtdHNhLXNlbGZzaWduZWQwdjAQBgcqhkjOPQIBBgUrgQQAIgNiAAQUQNtfRT/ou3YATa6wB/kKTe70cfJwyRIBovMnt8RcJph/COE82uyS6FmppLLL1VBPGcPfpQPYJNXzWwi8icwhKQ6W/Qe2h3oebBb2FHpwNJDqo+TMaC/tdfkv/ElJB72jRTBDMA4GA1UdDwEB/wQEAwIBBjASBgNVHRMBAf8ECDAGAQH/AgEAMB0GA1UdDgQWBBSY7AHvf7tR/9SVHm+KiJhTB4nOvzAKBggqhkjOPQQDAwNpADBmAjEAwGEGrfGZR1cen1R8/DTVMI943LssZmJRtDp/i7SfGHmGRP6gRbuj9vOK3b67Z0QQAjEAuT2H673LQEaHTcyQSZrkp4mX7WwkmF+sVbkYY5mXN+RMH13KUEHHOqASaemYWK/E` | `https://github.com/sigstore/root-signing/blob/main/targets/trusted_root.json`(`timestampAuthorities` 인증서 목록의 마지막 `rawBytes`) / `https://timestamp.sigstore.dev/api/v1/timestamp/certchain`(두 번째 인증서 본문) | verify.py 42줄 `PIN_TSA_ROOT_SHA256` = 그 base64가 나타내는 바이트의 SHA-256 `2aca8fea5d3ce48b01cc77076293c280e6c23ffe44034757ee7833ca9f45d633` |
| Sigstore trusted_root.json | SHA-256 `6494e21ea73fa7ee769f85f57d5a3e6a08725eae1e38c755fc3517c9e6bc0b66`(TUF targets v14) | `https://github.com/sigstore/root-signing/blob/main/targets/trusted_root.json` / 고정 커밋 원문 `https://raw.githubusercontent.com/sigstore/root-signing/e49f0191bb84f143d8ef42d217ffc413664a6f19/targets/trusted_root.json` | verify.py 35줄 `PIN_TRUSTED_ROOT_SHA256` |
| AWS Nitro 루트 인증서 | SHA-256 지문 `64:1A:03:21:A3:E2:44:EF:E4:56:46:31:95:D6:06:31:7E:D7:CD:CC:3C:17:56:E0:98:93:F3:C6:8F:79:BB:5B`(검증기에는 소문자로 이어 쓴 `641a0321a3e244efe456463195d606317ed7cdcc3c1756e09893f3c68f79bb5b`) | `https://docs.aws.amazon.com/enclaves/latest/user/verify-root.html`(fingerprint) / 인증서 원본 `https://aws-nitro-enclaves.amazonaws.com/AWS_NitroEnclaves_Root-G1.zip` | verify.py 43줄 `PIN_NITRO_ROOT_SHA256` |
| 금고 프로그램 측정값(PCR0, PCR1, PCR2) | production(운영): PCR0 `a0bf7de4a31ce5c2ca78f3b24e57c633b3e726688b4edc841cec1519191289aead9546ec6ea06158e88cf6995fa3f213`, PCR1 `3b4a7e1b5f13c5a1000b3ed32ef8995ee13e9876329f9bc72650b918329ef9cf4e2e4d1e1e37375dab0ba56ba0974d03`, PCR2 `2f457a9a59b1c30192c2d53cb5a9f0f39475d75286a33cc92b98850f44a6637abb63dc4ad73840b18f6991030310073e`(ccac08041 빌드). 다음 금고 교체 뒤 새 회차는 c3be829a2 빌드 PCR0 `96f232377699657eae4b2b40c58efe151cfe6d7fa208b2d784bce67083ce26064c8a9234d97afe74f4c06ed595f8f03e`, PCR1 `3b4a7e1b5f13c5a1000b3ed32ef8995ee13e9876329f9bc72650b918329ef9cf4e2e4d1e1e37375dab0ba56ba0974d03`, PCR2 `677a5875a01a40f4f9c7f3ec72cb43058378f41f4ae9e17339c5957199df68e693e3da796c098d8ff80998e23e85338a`. 회차의 측정값은 그 회차 판매 전 공개문이 정한다. 그다음 금고 교체 뒤 새 회차는 8370bd8bd 빌드 PCR0 `902c40d57eebdc66d619c604069d1de09e7dc984a262d95d9002d3aed684465e3b7f7e304079317d203fe9caa9684ab9`, PCR1 `3b4a7e1b5f13c5a1000b3ed32ef8995ee13e9876329f9bc72650b918329ef9cf4e2e4d1e1e37375dab0ba56ba0974d03`, PCR2 `0c456977e9e9dbe344fe6d4db0a307bd765a74a23522e71559585bbabf42d9ab6d7e233ba814bd266150b1d77942a001`. local(시험 환경)은 `verify.py`의 `PIN_NITRO_PCRS`(09d517984 빌드는 2026-11-12부터, 8176d3ba8 빌드는 2026-11-10 ~ 2026-11-12 dev 금고, c3be829a2 빌드는 다음 교체 뒤 dev 금고, 8370bd8bd 빌드는 그다음 dev 금고 교체 뒤) | TOPLOAD 저장소 `deploy/oripa-blind-nitro/eif-inputs.lock`의 재현 빌드 측정값. 8176d3ba8 빌드는 2026-11-10 dev 금고 교체 때 같은 커밋으로 두 번 재현 빌드해 일치한 배포 기록의 값이다. AWS가 아닌 회사가 공개한 값이다 | verify.py 44줄 `PIN_NITRO_PCRS` |

회사 장부의 Ed25519 키와 witness 키, 금고 키는 회차 기록(`round.json`)에서 온다. 이 키들이 회사 밖에서 보증되는 지점은
Sigstore TSA 시각 토큰과 Rekor 기록, drand 서명이다.

## 시각의 뜻

- 판매 시작 전에 봉인됐다는 시각 증거는 Sigstore TSA RFC 3161 토큰이다(`tsa.sale_before`).
- Rekor v1 `integratedTime`은 Rekor가 서명한 기록 시각이지만 독립 시각 기관의 보증이 아니다. 판매 전 판정에 쓰지 않고 참고로만 적는다.
  Rekor 기록이 판매 뒤에 생겼다면 그 시점 이후 장부가 바뀌지 않았다는 증인이다.
- drand 라운드 공개 시각 = 1692803367 + (라운드 − 1) × 3초.
- 금고 확인서의 서명 시각은 AWS Nitro 하드웨어가 확인서에 넣고 함께 서명한 값이다(`enclave.before_sale`).

## 금고 확인서가 증명하는 것

씨앗(round_secret)을 만들고 보관하는 금고는 AWS Nitro Enclave 안에서 돈다. 금고는 판매 준비 때와 배정 확정 때 확인서를 하나씩 내고, 두 확인서 원문은 `round.json`에 있다.

- 확인서는 AWS Nitro 하드웨어가 서명한 문서다. 서명이 AWS 루트 인증서까지 이어지면, 확인서에 적힌 PCR 값의 프로그램 이미지가 확인서를 낸 시각에 Nitro Enclave 안에서 돌고 있었고 그 프로그램이 확인서의 user_data와 nonce를 확인서에 담았다는 뜻이다.
- PCR 값이 공개 측정값과 같으면 두 확인서를 낸 시각에 돌던 금고 프로그램 이미지는 공개 측정값의 이미지다. 두 시각 사이에 계속 돌았다는 뜻은 아니다.
- 판매 준비 확인서는 금고 서명 키를 묶는다. 이 키는 칸 개봉 영수증에 서명하는 키(`blind_enclave_pubkey`)이고, 회차가 공개한 키와 같아야 한다.
- 배정 확정 확인서는 씨앗 약속(seedCommit), drand 난수, assignment_root, 판매 전 공개문 해시를 묶는다. 판매 시작 전에 공개 측정값의 금고 프로그램이 이 값들을 확인서에 담았다는 뜻이다.
- 확인서가 보이는 것은 프로그램 이미지가 이 값들을 확인서에 담았다는 것까지다. 그 값을 금고 안에서 계산했는지, 씨앗을 밖으로 내보내지 않았는지는 그 프로그램의 구현을 믿어야 하는 부분이다. 공개된 씨앗과 drand 난수로 배정이 맞게 섞였는지는 `assignment.reshuffle`이 따로 확인한다.
- 금고 확인서는 네 줄(`enclave.*`)이 모두 `PASS`일 때만 확인된 것이다. 이 검증기는 회차 기록을 읽지 못하거나 서명 검사가 통과하지 않아도 네 줄을 모두 내고, 확인하지 못한 줄은 `MISSING`이다. 네 줄이 모두 `PASS`가 아니면 그 판정은 금고 확인서를 본 결과가 아니다.

## 코드 비공개라 남는 것

- 금고 프로그램 소스는 공개하지 않는다. PCR 값은 프로그램 이미지의 해시라서, 그 프로그램이 씨앗을 금고 밖으로 내보내지 않는다는 것 같은 동작 자체는 외부에서 읽을 수 없다.
- 이 검사가 보이는 것은 판매 시작 전에 공개 측정값의 프로그램 이미지가 씨앗 약속과 배정 값을 확인서에 담았다는 것까지다. 씨앗 생성과 비밀 유지, 금고 안 계산이 맞게 됐는지는 그 프로그램 구현을 믿는 부분으로 남는다.
- PCR 공개 목록은 회사 저장소의 재현 빌드 기록에서 왔다. AWS가 보증하는 것은 확인서 서명과 그 안의 측정값이고, 측정값이 어떤 소스에서 나왔는지는 보증하지 않는다.

## 외부 원문

`external/`의 drand info·beacon과 Rekor 기록은 묶음을 만들 때 탑로드 서버가 공식 주소에서 받은 응답 그대로다.
받지 못했거나 아직 없으면 파일이 없고 `external/status.json`에 `missing`·`pending`과 이유가 있다. 검증기는 이것을 성공으로 세지 않는다.
Rekor 원문이 없어도 `anchors.json`에 보관된 Rekor 응답을 고정 Rekor 키로 검증하지만, 원문 누락은 `MISSING`으로 남는다.

## 기대 출력 예

운영 회차 `01M8CX9254Y3CVQ6313KVKV9T8`(판매 종료·감사 공개, 300칸, 2026-12-08 자료)의 출력:

```text
PASS     bundle.manifest [확인됨]: 파일 22개가 manifest의 SHA-256·크기와 같다(묶음 안 목록이라 위조 방지가 아니라 누락·손상 확인용이다)
PASS     trust.pins [확인됨]: 묶음의 신뢰 자료가 검증기 고정값과 같다. 이 고정값 자체는 공식 출처(VERIFY.md·trust-sources.json)와 따로 대조해야 독립 신뢰가 된다
PASS     log.sealed [확인됨]: 476번 round.finalized와 470번 round.precommit.manifest가 서명·witness가 맞는 크기 477 회차 체크포인트에 포함된다(회사 장부 키 기준)
PASS     manifest.attachments [확인됨]: 구형 회차: 확인서 원문이 장부 항목 안에 있다
PASS     log.precommit [확인됨]: 470번 항목을 처음 담은 크기 472 체크포인트의 서명·witness가 맞고, 회차 체크포인트의 앞부분이다
PASS     log.single_commitment [확인됨]: 회차 체크포인트까지의 장부 항목 477개 전부를 읽었고 이 회차의 다른 약속이 없다
PASS     tsa.sale_before [확인됨]: 회차 봉인 체크포인트가 Sigstore TSA RFC 3161 기준 2026-11-27T04:58:05.000Z 이전에 있었다. 판매 시작 2026-11-27T05:00:00.000Z보다 앞선다
PASS     tsa.precommit_before_drand [확인됨]: precommit 체크포인트가 2026-11-27T04:42:28.000Z 이전에 있었고 drand 라운드 34317372 공개 2026-11-27T04:58:00.000Z보다 앞선다(뽑아 보고 고를 수 없음)
PASS     rekor.precommit [확인됨]: 470번 항목을 담은 크기 472 체크포인트가 Rekor logIndex 4141725144에 기록됐다(본문 해시·SET·포함 증명·checkpoint 서명 확인). integratedTime 2026-11-27T04:46:18.000Z은 Rekor가 서명한 기록 시각일 뿐 독립 시각 증거가 아니다
PASS     rekor.finalized [확인됨]: 476번 항목을 담은 크기 479 체크포인트가 Rekor logIndex 4141989358에 기록됐다(본문 해시·SET·포함 증명·checkpoint 서명 확인). integratedTime 2026-11-27T05:06:18.000Z은 Rekor가 서명한 기록 시각일 뿐 독립 시각 증거가 아니다
PASS     drand.info [확인됨]: drand 원문 info가 고정한 quicknet 체인 값과 같다
PASS     drand.signature [확인됨]: drand 라운드 34317372(2026-11-27T04:58:00.000Z 공개) BLS 서명이 고정 quicknet 공개키로 맞고 randomness가 회차 기록과 같다
PASS     enclave.signature [확인됨]: 금고 확인서 2개의 COSE_Sign1 ES384 서명이 맞고, 인증서 체인이 고정한 AWS Nitro 루트까지 P-384, SHA-384로 이어지며 각 인증서가 확인서 서명 시각에 유효하다
PASS     enclave.measurement [확인됨]: 두 확인서의 PCR0/1/2가 판매 전 공개문의 금고 측정값과 바이트가 같고, 그 값이 production 환경 공개 측정값(금고 프로그램 빌드 ccac08041)에 있다
PASS     enclave.binding [확인됨]: 판매 준비 확인서가 회차에 공개된 금고 서명 키를 묶고, 배정 확정 확인서가 이 회차의 씨앗 약속(seedCommit), 판매 전 공개문 해시, 서명이 확인된 drand 난수, assignment_root를 묶는다
PASS     enclave.before_sale [확인됨]: 확인서 안의 AWS 서명 시각(판매 준비 확인서 2026-11-27T04:42:24.551Z, 배정 확정 확인서 2026-11-27T04:58:03.411Z)이 판매 시작 2026-11-27T05:00:00.000Z보다 앞서고, 저장 문서 시각 규칙(회차 체크포인트 뒤 300초, drand 공개 앞 300초 안)에 맞는다
PASS     assignment.root [확인됨]: 300칸의 판매 전 봉인값이 assignment_root를 다시 만든다
PASS     assignment.reshuffle [확인됨]: 공개된 seed·카드 목록·drand 난수로 300칸을 다시 섞은 결과가 판매 전 봉인값과 모두 같다
RESULT VERIFIED
```

# 탑팩 회차 01M8CX9254Y3CVQ6313KVKV9T8 검증 설명서

TOPLOAD 탑팩 운영 회차(판매 종료, 300칸)의 공개 증명 자료와 검증 방법이다. 이 문서에는 판정 결과가 없다. 판정은 아래 검증 프로그램을 실행한 출력에서 나오고, 실행하지 않은 검사는 확인되지 않은 검사다.

## 검증으로 답하는 질문
1. 조작되지 않았는가 (카드 목록과 배정이 판매 전 봉인값과 같은가)
2. 판매 전에 랜덤으로 섞였는가 (봉인 시각이 판매 시작보다 앞서고, 섞기 난수 drand가 봉인 뒤에 나왔는가)
3. 특정 칸의 카드가 섞인 대로 나왔는가 (칸 묶음으로 확인)

## 자료 (로그인 없이 받을 수 있다)
| 자료 | 주소 | sha256 |
| --- | --- | --- |
| 전체 묶음 ZIP | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8.zip | `4de1af50daf2a9b4c9ddbf7ad71f606759938a9be951e98bf3944958e7e7b844` |
| 7번 칸 묶음 ZIP | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/slot7/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8-slot7.zip | `7795b00f31ac8fd1a88740b4d8bce756d32a29d72b1057a2847ab671ce3940c6` |
| 검증 프로그램 | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/verify.py | ZIP 안과 같음 |
| 암호 계산 모듈 | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/topload_crypto.py | ZIP 안과 같음 |
| 파일 목록 | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/manifest.json | ZIP 안과 같음 |
| 상세 설명 | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/VERIFY.md | |
| 같은 전체 묶음(이 사이트) | https://topload.fun/api/oripa-proof-bundle/01M8CX9254Y3CVQ6313KVKV9T8 | |
| 단계별 문서(ZIP 없이 같은 검사를 글 조각으로 하는 방법) | https://topload.fun/api/oripa-proof-mirror/01M8CX9254Y3CVQ6313KVKV9T8/ai.txt | |

## 검증 방법
- verify.py는 Python 3.10+ 표준 라이브러리와 같은 묶음의 topload_crypto.py만 쓰고 인터넷 없이 돈다. 아래 명령은 두 파일만 묶음 밖 빈 폴더로 꺼내 실행한다(묶음 폴더 안에서 실행하면 다른 파일이 검사에 끼어들 수 있다). ZIP 위치나 이름이 다르면 `Z=` 줄의 경로가 달라진다.
  ```sh
  Z="/mnt/data/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8.zip"
  test -f "$Z" && D=$(mktemp -d) &&
  unzip -p "$Z" topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/verify.py > "$D/verify.py" &&
  unzip -p "$Z" topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/topload_crypto.py > "$D/topload_crypto.py" &&
  cd "$D" && { python3 -I -B "$D/verify.py" "$Z" --json "$D/report.json"; echo "REPORT $D/report.json"; }
  ```
- 출력은 검사마다 `PASS`, `FAIL`, `MISSING`, `PENDING` 한 줄이고 마지막 줄이 `RESULT ...`다.
- 전체 묶음 ZIP에는 칸 확인이 없다. N번 칸 확인(`assignment.slot`)은 그 칸의 묶음 ZIP에 있다. 위 표에 없는 칸의 묶음은 https://topload.fun/api/oripa-proof-bundle/01M8CX9254Y3CVQ6313KVKV9T8?slot=N 이고, 내려받은 파일 이름은 `topload-proof-01M8CX9254Y3CVQ6313KVKV9T8.zip`이다.

## 질문과 검사 항목
| 질문 | 검사 줄 |
| --- | --- |
| 1 조작 | `bundle.manifest`, `log.sealed`, `assignment.root`, `rekor.*` |
| 2 판매 전 랜덤 | `tsa.sale_before`, `tsa.precommit_before_drand`, `drand.signature`, `assignment.reshuffle` |
| 3 칸 | `assignment.slot` |

## 결과 읽는 법
- `RESULT VERIFIED`는 모든 검사가 PASS 또는 NOTE라는 뜻이다. `FAILED`는 불일치, `INCOMPLETE`는 확인되지 않은 검사가 있다는 뜻이다.
- VERIFY.md의 "기대 출력 예"는 형식 예시이고 실행 결과가 아니다.

## 금고 확인서 검사
- 검사 줄: `enclave.signature`, `enclave.measurement`, `enclave.binding`, `enclave.before_sale`. 네 줄이 모두 PASS일 때만 금고 확인서가 확인된 것이다. 네 줄이 없는 출력은 이 검사 전 판 검증기다.
- AWS Nitro 루트 인증서: https://aws-nitro-enclaves.amazonaws.com/AWS_NitroEnclaves_Root-G1.zip, SHA-256 지문 `641a0321a3e244efe456463195d606317ed7cdcc3c1756e09893f3c68f79bb5b`(공식 설명 https://docs.aws.amazon.com/enclaves/latest/user/verify-root.html).
- 이 검사가 보이는 것: 판매 시작 전에 공개 측정값(PCR)의 금고 프로그램 이미지가 씨앗 약속, drand 난수, 배정 루트를 확인서에 담았다는 것.
- 남는 것: 금고 프로그램 소스는 공개하지 않아, 그 값을 금고 안에서 계산했는지와 씨앗을 밖으로 내보내지 않았는지는 그 프로그램 구현을 믿는 부분이다. 배정이 맞게 섞였는지는 `assignment.reshuffle`이 따로 확인한다.

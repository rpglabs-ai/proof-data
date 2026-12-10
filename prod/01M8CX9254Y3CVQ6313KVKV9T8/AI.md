# 탑팩 회차 01M8CX9254Y3CVQ6313KVKV9T8 검증 안내 (AI용)

TOPLOAD 탑팩 운영 회차(판매 종료, 300칸)의 공개 증명 자료입니다. 아래 순서대로 **파일을 직접 받아 검증 프로그램을 실행한 결과**로만 답하세요.

## 손님 질문
1. 조작되지 않았나? (카드 목록·배정이 판매 전 봉인값과 같은가)
2. 판매 전에 랜덤으로 섞였나? (봉인 시각이 판매 시작보다 앞서고, 섞기 난수 drand가 봉인 뒤에 나왔나)
3. 내 칸 카드가 섞인 대로 나왔나? (칸 번호가 있을 때만, 칸 묶음으로 확인)

## 자료 (로그인 없이 받을 수 있음)
| 자료 | 주소 | sha256 |
| --- | --- | --- |
| 전체 묶음 ZIP | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8.zip | `c4326c4e46451acd49bc578ea312e429b6aceffce877f31f99b743cb6c304ff3` |
| 7번 칸 묶음 ZIP | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/slot7/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8-slot7.zip | `4f26b3013a0934887383045e8409a21ea2db24a209e02552799e7111fd1103ad` |
| 검증 프로그램 | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/verify.py | ZIP 안과 같음 |
| 암호 계산 모듈 | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/topload_crypto.py | ZIP 안과 같음 |
| 파일 목록 | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/manifest.json | ZIP 안과 같음 |
| 상세 설명 | https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8/VERIFY.md | |

## 확인 순서
1. 전체 묶음 ZIP을 받아 sha256이 위 표와 같은지 확인한다.
2. ZIP을 풀고 그 폴더에서 실행한다(인터넷 불필요, Python 3.10+ 표준 라이브러리만 씀).
   ```sh
   python3 verify.py
   ```
   ZIP을 못 받으면 위 raw 주소로 `verify.py`·`topload_crypto.py`·`manifest.json`과 manifest에 적힌 파일을 같은 폴더에 받아 실행한다.
3. 마지막 줄 `RESULT ...`와 줄마다의 `PASS/FAIL/MISSING/PENDING`을 그대로 옮긴다.
4. 칸 질문이면 칸 묶음 ZIP으로 2~3을 다시 하고 `assignment.slot` 줄을 본다.

## 질문과 검사 항목
| 질문 | 볼 줄 |
| --- | --- |
| 1 조작 | `bundle.manifest`, `log.sealed`, `assignment.root`, `rekor.*` |
| 2 판매 전 랜덤 | `tsa.sale_before`, `tsa.precommit_before_drand`, `drand.signature`, `assignment.reshuffle` |
| 3 내 칸 | `assignment.slot` |

## 판정 규칙
- `RESULT VERIFIED`(모두 PASS·NOTE)일 때만 "검증됨"이라고 답한다. `FAILED`면 불일치, `INCOMPLETE`면 확인 안 됨이다.
- **파일을 받지 못했거나 프로그램을 실행하지 못했으면 PASS라고 쓰지 말고 "실행 못 함"과 그 이유(오류 원문)를 적는다.** VERIFY.md의 "기대 출력 예"는 참고용이며 실행 결과가 아니다.
- 암호 계산을 새로 짜지 말고 verify.py를 실행한다. 의심되면 소스를 읽는다.
- 이 프로그램은 금고 하드웨어 증명과 실물 카드 상태는 보지 않는다.

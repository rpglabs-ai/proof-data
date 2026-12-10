# 탑팩 증명 자료 공개 사본

TOPLOAD 탑팩 dev 회차 `01M8C4BAH20MQ4JX7QH2VR2KPF`의 공개 증명 묶음입니다. 증명 화면의 "증명 자료 받기"와 같은 ZIP 원본과, 그 ZIP을 푼 파일을 함께 둡니다.
dev(시험) 환경 회차라서 회차 장부의 시각 토큰이 시험용(`local-sim-tsa-v1`)입니다. 판매 전 시각 검사는 정상적으로도 `MISSING`이 나옵니다.

| 폴더 | 내용 | ZIP sha256 | 원본 주소 |
| --- | --- | --- | --- |
| `full/` | 회차 전체 | `7fdb40a1b6f5b577ba3b1e25eb46f3443fcb8cff14cd6bbb1e5b150ff76a74f0` | https://static.topload.fun/proof/dev/01M8C4BAH20MQ4JX7QH2VR2KPF/7fdb40a1b6f5/topload-proof-01M8C4BAH20MQ4JX7QH2VR2KPF.zip |
| `slot7/` | 같은 회차 7번 칸 | `9550ad5243036b3ea0749aee72208768673ab8fb0ba3c5f4ae6d8e1957ee90c1` | https://static.topload.fun/proof/dev/01M8C4BAH20MQ4JX7QH2VR2KPF/9550ad524303/topload-proof-01M8C4BAH20MQ4JX7QH2VR2KPF-slot7.zip |

증명 원본이라 서명 대상 값을 가리지 않았습니다.

각 폴더에는 ZIP 원본(`topload-proof-01M8C4BAH20MQ4JX7QH2VR2KPF*.zip`)과 푼 폴더(`topload-proof-01M8C4BAH20MQ4JX7QH2VR2KPF/`)가 있습니다. 푼 폴더의 파일은 ZIP 안 파일과 바이트가 같습니다(`manifest.json`의 SHA-256으로 확인).

## prod 회차 `01M8CX9254Y3CVQ6313KVKV9T8`

운영 탑팩 300팩 회차입니다. 300팩이 모두 팔려 판매가 끝났기 때문에 판매 뒤 공개되는 재섞기 seed(`round_secret`)와 감사 자료가 들어 있어 전체 검증이 됩니다. 장부 시각은 Sigstore TSA 토큰으로 확인합니다.

| 폴더 | 내용 | ZIP sha256 | 원본 주소 |
| --- | --- | --- | --- |
| `prod/01M8CX9254Y3CVQ6313KVKV9T8/full/` | 회차 전체 | `c4326c4e46451acd49bc578ea312e429b6aceffce877f31f99b743cb6c304ff3` | https://static.topload.fun/proof/01M8CX9254Y3CVQ6313KVKV9T8/c4326c4e4645/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8.zip |
| `prod/01M8CX9254Y3CVQ6313KVKV9T8/slot7/` | 같은 회차 7번 칸 | `4f26b3013a0934887383045e8409a21ea2db24a209e02552799e7111fd1103ad` | https://static.topload.fun/proof/01M8CX9254Y3CVQ6313KVKV9T8/4f26b3013a09/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8-slot7.zip |

검증 방법은 dev와 같습니다. 이 회차의 정상 결과는 `RESULT VERIFIED`입니다. 판매 전 시각(Sigstore TSA), drand, Rekor, 300칸 전체 재섞기까지 모두 `PASS`이고, 7번 칸 묶음은 `assignment.slot`도 `PASS`입니다.

## 검증 방법

1. ZIP을 받아 sha256이 위 표와 같은지 확인합니다.
   ```sh
   curl -sSLO https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/dev/01M8C4BAH20MQ4JX7QH2VR2KPF/full/topload-proof-01M8C4BAH20MQ4JX7QH2VR2KPF.zip
   shasum -a 256 topload-proof-01M8C4BAH20MQ4JX7QH2VR2KPF.zip
   ```
2. 풀어서 그 안의 `VERIFY.md`를 따릅니다. 검증기 두 파일(`verify.py`, `topload_crypto.py`)은 묶음 밖 빈 폴더로 복사해서 `python3 -I -B`로 실행합니다(Python 3.10 이상, 표준 라이브러리만 사용).
   ```sh
   unzip -q topload-proof-01M8C4BAH20MQ4JX7QH2VR2KPF.zip && B="$PWD/topload-proof-01M8C4BAH20MQ4JX7QH2VR2KPF"
   D=$(mktemp -d) && cp "$B/verify.py" "$B/topload_crypto.py" "$D/" && cd "$D" && python3 -I -B verify.py "$B" --json report.json
   ```
3. 마지막 줄이 판정입니다. 이 dev 회차의 정상 결과는 `RESULT INCOMPLETE`입니다. 시각 토큰은 시험용이라 `MISSING`이고, 판매 중이라 전체 재섞기는 `PENDING`이며, 나머지는 `PASS`입니다. 7번 칸 묶음은 `assignment.slot`도 `PASS`입니다.

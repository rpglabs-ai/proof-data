# TOPLOAD 탑팩 증명 자료

TOPLOAD에서 판매한 탑팩의 증명 자료입니다. 카드 배정을 판매 전에 정했고 그 뒤로 바꾸지 않았다는 것을 누구나 직접 확인할 수 있습니다. 로그인이나 TOPLOAD 서버 없이 확인됩니다.

## 확인하는 방법

Python 3.10 이상이 필요합니다. 아래 표에서 회차의 ZIP을 받은 뒤 진행합니다.

1. 받은 파일의 지문이 표의 값과 같은지 봅니다.
   ```sh
   shasum -a 256 topload-proof-<회차>.zip
   ```
2. 압축을 풀고 검증 프로그램을 빈 폴더로 옮겨 실행합니다. 인터넷 연결은 필요 없습니다.
   ```sh
   unzip -q topload-proof-<회차>.zip && B="$PWD/topload-proof-<회차>"
   D=$(mktemp -d) && cp "$B/verify.py" "$B/topload_crypto.py" "$D/" && cd "$D" && python3 -I -B verify.py "$B"
   ```
3. 마지막 `RESULT` 줄을 봅니다.
   - `VERIFIED`: 모든 항목이 맞습니다.
   - `INCOMPLETE`: 아직 공개되지 않은 자료가 있습니다. 판매 중인 회차는 판매가 끝나야 모두 확인됩니다.
   - `FAILED`: 맞지 않는 항목이 있습니다.

각 ZIP의 `VERIFY.md`에 항목별 설명이 있습니다.

## 회차

| 이름 | 상태 | 증명 자료 | ZIP 지문(sha256) | 검증 프로그램 |
| --- | --- | --- | --- | --- |
| 사전예약 이벤트팩 | 판매 종료 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M79P353EWT14H3AQRW57G5R4/final/topload-proof-01M79P353EWT14H3AQRW57G5R4.zip) | `4784f926b5104932b78b8bee90cb441b3f64f06c085ac079f43609ecae0708c3` | v2 |
| PSA 10 뭉크 이브이 드랍 | 완판 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M79RTZ8NBC47R79DQR36E53J/full/topload-proof-01M79RTZ8NBC47R79DQR36E53J.zip) | `ec1a8a10ac7f14bb259db901c28ce6341feec2d0badaa3af2830756cfdb87448` | v1 |
| PSA 10 회색 펠트 모자 피카츄 드랍 | 완판 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M79S25TV3XRMPTH2CSEA29WW/full/topload-proof-01M79S25TV3XRMPTH2CSEA29WW.zip) | `7232756ee091b378f33e50c028c0d338e7c047e7c0866ecb9f41488cd377272c` | v1 |
| 포켓몬 올스타팩 100% 등급카드 확정 100구 | 판매 종료 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M79T2YC0K8BE1ZVMEAZGEQCC/final/topload-proof-01M79T2YC0K8BE1ZVMEAZGEQCC.zip) | `665830b749a6d2cfe1dee5eb788e5d7a3acecb813639d62225ebfb848150dac9` | v2 |
| PSA10 확정팩, 잔여 에픽·라스트원 4장! | 판매 종료 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M79T4JP7ECDE5712PAV97R9K/final/topload-proof-01M79T4JP7ECDE5712PAV97R9K.zip) | `8390ff98b4e8f1d50cd4e36bc970dbcf7f66bd7d31f6fdf2f0074a7aaaf57c8e` | v2 |
| PSA 10 톰 브래디 드랍 | 완판 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M7CC6YTR5E9TEN14N8CQVF7C/full/topload-proof-01M7CC6YTR5E9TEN14N8CQVF7C.zip) | `bcad77d5da2d1f208cc38f2771592b2d30711cb3ff732060831ec5fa96e061f4` | v1 |
| PSA 10 이스터 피카츄 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M7EG27P2SB37HN3R1W8Q320J/full/topload-proof-01M7EG27P2SB37HN3R1W8Q320J.zip) | `aec5b128f8e58a69bf5ba8c7e645868e928f170c4def8f4772894f58033b01ff` | v1 |
| PSA 10 쿠퍼 플래그 드랍 | 완판 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M7EG4SDF2V65MNC005HPCKF6/full/topload-proof-01M7EG4SDF2V65MNC005HPCKF6.zip) | `dc4c14d47b7a9fc892a7bcf884415a3ccd82708d3a8e92a22b92d5d78c96162b` | v1 |
| PSA 10 마이클 조던 플레이오프 히어로 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M7KMAMHFM8QM5MEJZQ91H9WG/full/topload-proof-01M7KMAMHFM8QM5MEJZQ91H9WG.zip) | `71ebd0e2ce6ea83f3bbee0bf424de17d93b9c6c159fae64d10d52e44bea0acb4` | v1 |
| PSA 10 팬텀&따라큐 태그 팀 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M7KMBEF8RAWKAEEMVT8WNVGN/full/topload-proof-01M7KMBEF8RAWKAEEMVT8WNVGN.zip) | `64f42dcd11bb8f69d8d62fb5054ab551a5947ee8703df837b95cdd15d843cb4e` | v1 |
| PSA 10 르브론 루키 익스클루시브 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M7KMBXD5Z0KPDNNAQH3JFTXB/full/topload-proof-01M7KMBXD5Z0KPDNNAQH3JFTXB.zip) | `78c569d9f157b303b6f4dddf84e7aabcdb51ec58b44040b10d15671070ec9155` | v1 |
| PSA 10 셀레브레이션 리자몽 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M7W33DP28ATBVPH0B1NA1ZQA/full/topload-proof-01M7W33DP28ATBVPH0B1NA1ZQA.zip) | `b705bed8f04cbf81743ac5a18560c8d3949167433a295a8ebc2697e1a49f0ea3` | v1 |
| PSA 10 마이클 조던 보우맨스 베스트 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M81X65M12DP3JMAW1TNYWAAM/full/topload-proof-01M81X65M12DP3JMAW1TNYWAAM.zip) | `e6579a51512befc34fa3b13573c82f1f15d53347078b5d17323ce3b8c5c4c038` | v1 |
| PSA 10 불꽃 리자몽 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M833NDC9FYVTNEBQP4BQV3VS/full/topload-proof-01M833NDC9FYVTNEBQP4BQV3VS.zip) | `116e3eb69f8166fed96b83d701c2ba0e36ade1a15f876c6621451a0ce64f2f01` | v1 |
| 포켓몬 프리미엄팩, PSA10 확정! 이스터 피카츄를 노려보세요 | 판매 종료 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M88KRXDBAXPCMV9421239Y3K/final/topload-proof-01M88KRXDBAXPCMV9421239Y3K.zip) | `8930b1287d44e23eaadf324fe6c932469407738775a788a31772f3f7d38a4f7e` | v4 |
| BGS 9.5 RGB 레드 뮤 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M88WJDEYXXMD0HN2P0S5WN8J/full/topload-proof-01M88WJDEYXXMD0HN2P0S5WN8J.zip) | `0b2b1cc841db9e48e1d895fbc82657245e1882850b0c4a3def040d6df51b79dd` | v1 |
| PSA 10 버블뮤 드랍 | 기간 안에 다 팔리지 않아 환불 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M89D1PJYEKWT0TMW9Q4SBF7W/full/topload-proof-01M89D1PJYEKWT0TMW9Q4SBF7W.zip) | `3de2a327d3c04fbfe18f729a9b5d4be3dbed6532b48cbea2211ea985d451249d` | v1 |
| 포켓몬 컬렉터팩, PSA10 확정! 님피아 VMAX를 노려보세요 | 판매 종료 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX8RR5SF8RMT2AHJR40J4K/final/topload-proof-01M8CX8RR5SF8RMT2AHJR40J4K.zip) | `0349690eb2f73ca9f6541e6e37aa0e6d2776993f39b12f882ba74f53b072b8c4` | v4 |
| 포켓몬 메가팩, PSA 10 에픽을 노려보세요! 라스트원은 이브이 | 완판 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8CX9254Y3CVQ6313KVKV9T8/full/topload-proof-01M8CX9254Y3CVQ6313KVKV9T8.zip) | `4de1af50daf2a9b4c9ddbf7ad71f606759938a9be951e98bf3944958e7e7b844` | v1 |
| 카드까는랭킹형 × TOPLOAD 무료 탑팩 | 완판 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8DR5N7B6T8S48DYW2BS1596/final/topload-proof-01M8DR5N7B6T8S48DYW2BS1596.zip) | `9624b3610022f75c46525bb0ccb2d2572fef67e0401ab6d1fa75e98b51ca77c5` | v2 |
| 카드까는랭킹형 2차 무료 리밋팩 70구 | 판매 종료 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M8X8HTP2HPX0MD7J8KPD8RWW/final/topload-proof-01M8X8HTP2HPX0MD7J8KPD8RWW.zip) | `abaddfebca47c44c1595ff7f2530d56cedd55e220464c0ef99c93d1a0f14daae` | v2 |
| 5분의 1 귀엽노바 | 판매 중 | [ZIP](https://raw.githubusercontent.com/rpglabs-ai/proof-data/main/prod/01M9D1AK4XTYP17P3K0TN3FE1C/full/topload-proof-01M9D1AK4XTYP17P3K0TN3FE1C.zip) | `8915974c854f681d7fdef37b7c4f0e3cf6be22d50008204e3bc80b3aed4a60ef` | v2 |

## 검증 프로그램

ZIP에는 그 자료를 확인할 때 쓰는 검증 프로그램이 들어 있습니다. 버전마다 다르므로 ZIP에 든 것을 그대로 씁니다. 버전별 원본과 지문은 [`verifier/`](verifier/) 폴더에 있습니다.

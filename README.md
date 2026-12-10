# 탑팩 증명 자료 공개 사본

TOPLOAD 탑팩 회차의 공개 증명 묶음입니다. 증명 화면의 "증명 자료 받기"와 같은 ZIP 원본과, 그 ZIP을 푼 파일을 함께 둡니다. 경로는 `<환경>/<회차>/full/`이고, 그 안에 ZIP(`topload-proof-<회차>.zip`)과 푼 폴더(`topload-proof-<회차>/`)가 있습니다.

판매 중 회차는 올린 시점 기준, 판매 종료 뒤 최종본으로 다시 올림.

## 전체 회차

로컬 판정은 각 ZIP 안의 검증기를 아래 "검증 방법"대로 실행한 마지막 줄입니다. dev(시험) 환경은 회차 장부의 시각 토큰이 시험용이라 판매 전 시각 검사가 `MISSING`이고, 그 검사가 꼭 필요한 최근 dev 회차는 `FAILED`로 나옵니다. 판매 중 회차는 판매가 끝나야 공개되는 재섞기 seed가 없어 전체 재섞기가 `PENDING`입니다.

| 환경 | 회차 | 이름 | 상태 | 판매/칸 | ZIP sha256 | 로컬 판정 | 판정 이유 | 업로드 시각 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| prod | [`01M79RTZ8NBC47R79DQR36E53J`](prod/01M79RTZ8NBC47R79DQR36E53J/full/) | PSA 10 뭉크 이브이 드랍 | 완판 종료 | 10/10 | `23e7f54193c485f27725af4ff7446dbb7ccd68b620b1950b42c0d1a665367232` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M79S25TV3XRMPTH2CSEA29WW`](prod/01M79S25TV3XRMPTH2CSEA29WW/full/) | PSA 10 회색 펠트 모자 피카츄 드랍 | 완판 종료 | 10/10 | `1338c8963e424b9964ae4e5f3e6c7300b5d051b743e1dde6b05acf22950e6ac2` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M79T2YC0K8BE1ZVMEAZGEQCC`](prod/01M79T2YC0K8BE1ZVMEAZGEQCC/full/) | 포켓몬 올스타팩 100% 등급카드 확정 100구 | 판매 중 | 73/100 | `72bde3932e297a5766584b3e23206b9d7df48c8a625537101ddc9687595e492b` | `INCOMPLETE` | 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:33 KST |
| prod | [`01M79T4JP7ECDE5712PAV97R9K`](prod/01M79T4JP7ECDE5712PAV97R9K/full/) | PSA10 확정팩, 잔여 에픽·라스트원 4장! | 판매 중 | 148/160 | `24272934693b938577c9f7ba2a2776f868da12d3a0f9bbef012f85168414cca4` | `INCOMPLETE` | 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:33 KST |
| prod | [`01M7CC6YTR5E9TEN14N8CQVF7C`](prod/01M7CC6YTR5E9TEN14N8CQVF7C/full/) | PSA 10 톰 브래디 드랍 | 완판 종료 | 5/5 | `67313b199c0e31949e30481381dc1fd7ce531d6ba818d6282b5e80d4d6b3652b` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M7EG27P2SB37HN3R1W8Q320J`](prod/01M7EG27P2SB37HN3R1W8Q320J/full/) | PSA 10 이스터 피카츄 드랍 | 기간 만료 환불 종료 | 1/15 | `f9259bdfa5c376ddb88b967d4afda0c05268b415affe13db3a340803e4319e17` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M7EG4SDF2V65MNC005HPCKF6`](prod/01M7EG4SDF2V65MNC005HPCKF6/full/) | PSA 10 쿠퍼 플래그 드랍 | 완판 종료 | 10/10 | `f54882ecc39bf9640edd8fe1d541d5662a1666d8f6e38594573cfdb19784ac6c` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M7KMAMHFM8QM5MEJZQ91H9WG`](prod/01M7KMAMHFM8QM5MEJZQ91H9WG/full/) | PSA 10 마이클 조던 플레이오프 히어로 드랍 | 기간 만료 환불 종료 | 1/5 | `1b0a9cfbd5c0207eb197865bebaac37468ff0ac9ecf807bf96f31ee5c901cb91` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M7KMBEF8RAWKAEEMVT8WNVGN`](prod/01M7KMBEF8RAWKAEEMVT8WNVGN/full/) | PSA 10 팬텀&따라큐 태그 팀 드랍 | 기간 만료 환불 종료 | 0/10 | `32ca62823aa8a4feebaf501b63807089115393049dea64807de982d209b78735` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M7KMBXD5Z0KPDNNAQH3JFTXB`](prod/01M7KMBXD5Z0KPDNNAQH3JFTXB/full/) | PSA 10 르브론 루키 익스클루시브 드랍 | 기간 만료 환불 종료 | 0/5 | `c46af7047c3538e714ec977b5619dc5e9a389f2b4281d3fc45d61d6e48f0fb5f` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M7W33DP28ATBVPH0B1NA1ZQA`](prod/01M7W33DP28ATBVPH0B1NA1ZQA/full/) | PSA 10 셀레브레이션 리자몽 드랍 | 기간 만료 환불 종료 | 0/10 | `7a16449e862ddfebb69bf27878d158604f5a6d14a32575ac15062afb173d0f0f` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M81X65M12DP3JMAW1TNYWAAM`](prod/01M81X65M12DP3JMAW1TNYWAAM/full/) | PSA 10 마이클 조던 보우맨스 베스트 드랍 | 기간 만료 환불 종료 | 1/10 | `375d1b50acaa207a0026b88cd5b9a284392eae2961080cfa22cae4941b02a68e` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M833NDC9FYVTNEBQP4BQV3VS`](prod/01M833NDC9FYVTNEBQP4BQV3VS/full/) | PSA 10 불꽃 리자몽 드랍 | 기간 만료 환불 종료 | 1/10 | `4692fdfaa04c3671b234b63134d8c9020cca9a8f10c1ebe69b07f1a9e4c40da7` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M88KRXDBAXPCMV9421239Y3K`](prod/01M88KRXDBAXPCMV9421239Y3K/full/) | 포켓몬 프리미엄팩, PSA10 확정! 이스터 피카츄를 노려보세요 | 판매 중 | 24/120 | `1ec49df202b20839486fd0db1099a43889cd35bb89dc3264e067e824a8002efc` | `INCOMPLETE` | 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:33 KST |
| prod | [`01M88WJDEYXXMD0HN2P0S5WN8J`](prod/01M88WJDEYXXMD0HN2P0S5WN8J/full/) | BGS 9.5 RGB 레드 뮤 드랍 | 기간 만료 환불 종료 | 0/10 | `899ccd20ac4f5faec1b2590825c7fded571d9127b7a7ac5a20ca7464b35c1f3e` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M89D1PJYEKWT0TMW9Q4SBF7W`](prod/01M89D1PJYEKWT0TMW9Q4SBF7W/full/) | PSA 10 버블뮤 드랍 | 기간 만료 환불 종료 | 1/10 | `4f1f1e419928ab7c4d045ff13308fd23f7c27e53e452cefca7162ed6c1109a9c` | `VERIFIED` | 모두 PASS | 2026-12-10 18:33 KST |
| prod | [`01M8CX8RR5SF8RMT2AHJR40J4K`](prod/01M8CX8RR5SF8RMT2AHJR40J4K/full/) | 포켓몬 컬렉터팩, PSA10 확정! 님피아 VMAX를 노려보세요 | 판매 중 | 54/160 | `eb1e97a47e4441ebe8e57a489c78758fa32d349ab98f04a9570804d9876aceee` | `INCOMPLETE` | 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:33 KST |
| prod | [`01M8CX9254Y3CVQ6313KVKV9T8`](prod/01M8CX9254Y3CVQ6313KVKV9T8/full/) | 포켓몬 메가팩, PSA 10 에픽을 노려보세요! 라스트원은 이브이 | 완판 종료 | 300/300 | `c4326c4e46451acd49bc578ea312e429b6aceffce877f31f99b743cb6c304ff3` | `VERIFIED` | 모두 PASS | 2026-12-10 17:52 KST |
| dev | [`01M74DE1W3P1T9F5DZ2AG03ASA`](dev/01M74DE1W3P1T9F5DZ2AG03ASA/full/) | CARD NOVA 드롭팩 · PSA 10 먼치 이브이 | 완판 종료 | 10/10 | `49794eec51e8ec55369a2863a3e5a7d8592a3de101737f798053a8e1db834b17` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M77RPKVH95DWV56QVYYT42X0`](dev/01M77RPKVH95DWV56QVYYT42X0/full/) | Michael Jordan 드롭팩 · 5구 | 완판 종료 | 5/5 | `fa718ef239fed10bd15c1f83ced9911428efbdabb9b7eff71adb4ba064c0e623` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M78H7V9W19ZTS89ND5MZEHDG`](dev/01M78H7V9W19ZTS89ND5MZEHDG/full/) | PSA 10 회색 펠트 모자 피카츄 드랍 | 완판 종료 | 10/10 | `49a9140937ebfee34be461dcb7a6e5ea94e20ea44b4a4868950c7981fe722b8d` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M78H8AVF4BDZH1H02MV748DX`](dev/01M78H8AVF4BDZH1H02MV748DX/full/) | PSA 10 이스터 피카츄 드랍 | 완판 종료 | 15/15 | `d04af06593c2400bd0e247f3e9072088b4dde8fb270b581a75de1dfce0f2d556` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M78H8J8VBSWG1FDF49GPBKMY`](dev/01M78H8J8VBSWG1FDF49GPBKMY/full/) | PSA 10 쿠퍼 플래그 드랍 | 완판 종료 | 10/10 | `d7f19176a1a527d33df260eb6e562c608cf938a6060bc2cb3ebeda70eff5c1e0` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M78HBJ086ZGVBPR7KTDN5BCJ`](dev/01M78HBJ086ZGVBPR7KTDN5BCJ/full/) | PSA 10 불꽃 리자몽 드랍 | 완판 종료 | 10/10 | `46497e64091169b3203013dc551575a0c90f640f3a5f83eed8e653441ec3ec35` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M78VW990J3B98JGAPNJ01X4V`](dev/01M78VW990J3B98JGAPNJ01X4V/full/) | PSA 10 뭉크 이브이 드랍 | 완판 종료 | 10/10 | `29895b56aff265f9314f65a777229b7d6f2f706a0781f6af0342ffe2c945b764` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M79QVWAH23Z9TXAXAZGXQ8CS`](dev/01M79QVWAH23Z9TXAXAZGXQ8CS/full/) | PSA 10 회색 펠트 모자 피카츄 드랍 | 완판 종료 | 10/10 | `eb31a37aa53497c2693dd6c9d15d0e68867165cad14713b51aa1830dba53c64b` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M7DFJS38GGPPFAZN16EPN021`](dev/01M7DFJS38GGPPFAZN16EPN021/full/) | DEV 367 QA 드롭팩 7구 | 완판 종료 | 7/7 | `317a9e99f8191c2f3f33c76fb22c8a3fba9763aaf0f7e3b18d96cc95bb9ef35a` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:33 KST |
| dev | [`01M7HM1V87NTFX9582D9BBC67N`](dev/01M7HM1V87NTFX9582D9BBC67N/full/) | DEV vault migration round B 10-slot DROP | 완판 종료 | 10/10 | `dbf8a09edcfabc5ef8e78113e0a9a1d045af41c47d4e49c64616668c9fb406bf` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7KH6NVJW3ASXH2EM2RN0Z24`](dev/01M7KH6NVJW3ASXH2EM2RN0Z24/full/) | DEV 형식 3 정리 확인 2칸 드롭 | 완판 종료 | 2/2 | `8fb4cd7d99f5d08b40695b095ac26611ee0fc27f189bc400106f967314f8d544` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7N1NF5ZY5CZG6T0RAXWX6TR`](dev/01M7N1NF5ZY5CZG6T0RAXWX6TR/full/) | 모아카드샵 리밋팩 · PSA 50구 | 완판 종료 | 50/50 | `01047d52e63ddcbe56a80c9f964d213ff4aab41bb9116fc566638d8ee9a6aeac` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7W5KHPEER0HQBYGN2WSRN2Q`](dev/01M7W5KHPEER0HQBYGN2WSRN2Q/full/) | 모아카드샵 드롭팩 · 원피스 2구 #1 | 완판 종료 | 2/2 | `3040c0be6b2ab1433e49f2ead5dd519a1712098914b6e414295ad74e8c7b9f2c` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7W5KMSGG0EQPND5F96249BZ`](dev/01M7W5KMSGG0EQPND5F96249BZ/full/) | 모아카드샵 드롭팩 · 원피스 2구 #2 | 완판 종료 | 2/2 | `bd24fba0f37911d559b38b6fa1fff17c2d842187ad8109c4d21c7b4f21681acc` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7W5KR8MYVQJ7E0S5T1VRDPV`](dev/01M7W5KR8MYVQJ7E0S5T1VRDPV/full/) | 모아카드샵 드롭팩 · 원피스 2구 #3 | 완판 종료 | 2/2 | `f21591a71d8ac02ea894376a7ac4423c0b5d09fb1661264be608d6217b87f47e` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7W5KWDV64QDV8RQYQ8A5WYV`](dev/01M7W5KWDV64QDV8RQYQ8A5WYV/full/) | 모아카드샵 드롭팩 · 원피스 2구 #4 | 완판 종료 | 2/2 | `b9b472cf3d2eb4622c726a438179c122650d7d2fd87b8a891fee012d13be826b` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7W5KZWB7QCR9SW8ZNK4GHT7`](dev/01M7W5KZWB7QCR9SW8ZNK4GHT7/full/) | 모아카드샵 드롭팩 · 원피스 2구 #5 | 완판 종료 | 2/2 | `bb65eeffe1f949a4585ed6aa34a9835855fb10cbf500fdaecbce0e06e5482ad1` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7WN93YZ06K8VX41Q3B6279K`](dev/01M7WN93YZ06K8VX41Q3B6279K/full/) | [QA] 흐름 점검 리밋팩 10구 | 완판 종료 | 10/10 | `7839fd2ac2874160204bc713ca27ee863df92a6b350e4cc07417b0eb5920a7fd` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M7WN95RD3D41XBJK3988GXS2`](dev/01M7WN95RD3D41XBJK3988GXS2/full/) | [QA] 흐름 점검 드롭팩 2구 | 완판 종료 | 2/2 | `1f093476f32b2dd5d3f013b4cdf498b7e30f70112f5c367f78699eb517b171d0` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M80YW4DXC4BKPQ0WTV94ZB1Y`](dev/01M80YW4DXC4BKPQ0WTV94ZB1Y/full/) | 할인 리허설 a01 | 완판 종료 | 10/10 | `df002fe69c10af00ea7f84889263891ed6c98de41bfea12d63a3a09072a39f16` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M810SW6MB0CF2VVVW4ZG441Y`](dev/01M810SW6MB0CF2VVVW4ZG441Y/full/) | 할인 리허설 alloc-a11 | 완판 종료 | 10/10 | `a017eac65ab07024baf957cb16ad473d8606df1584762649046ecbd1373535bd` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M810T24XEJN0H3QJS0XGP239`](dev/01M810T24XEJN0H3QJS0XGP239/full/) | 할인 리허설 alloc-a12 | 완판 종료 | 10/10 | `b681af0c3817c9ef0d9c90521671b3fb4bffb7edd832e2b5f7186fea3d862cdd` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M810T9QQHHC20354JXWP1538`](dev/01M810T9QQHHC20354JXWP1538/full/) | 할인 리허설 alloc-r18 | 완판 종료 | 10/10 | `d68e46fc4be083ac546d700749e1cf0b5e6eacb4e8004036d665dddcfd349838` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M810XFQ5T0F76N0H6R1XQ2HZ`](dev/01M810XFQ5T0F76N0H6R1XQ2HZ/full/) | 할인 리허설 life-a16 | 완판 종료 | 10/10 | `9200560dfef0cdecfda616e1543563196994492e314653852aedda9b7aa838da` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M810Y6TGVCMWG6P4FFEYWZKK`](dev/01M810Y6TGVCMWG6P4FFEYWZKK/full/) | 할인 리허설 life-r11 | 완판 종료 | 10/10 | `3be4420d2093b09dd6deb20e1c5ed721933041fed8bf916e298430180df25e13` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M81KFAHGARCD25E193EQCKF9`](dev/01M81KFAHGARCD25E193EQCKF9/full/) | PSA 10 마이클 조던 보우맨스 베스트 드랍 | 완판 종료 | 10/10 | `d5f24269feaf433dcebd31ee45f85d05caf2ae73eb5fb4df6f0be04446501b8b` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M88FKFSB7VGXKNH56J7J2529`](dev/01M88FKFSB7VGXKNH56J7J2529/full/) | 포켓몬 프리미엄팩, PSA10 확정! 이스터 피카츄를 노려보세요 | 판매 중(칸 모두 팔림, 마감 전) | 120/120 | `14cef3fccae33ad186e02ed639cfbc8bbce725fbc9e65fc89be8f45a507fcc65` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰), 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:34 KST |
| dev | [`01M89CGJK447DGHP8K24XBMHFF`](dev/01M89CGJK447DGHP8K24XBMHFF/full/) | PSA 10 숲속 뮤 ex 드랍 | 완판 종료 | 10/10 | `8ade415bba9b964b3279d8c493c4bfa6fb90b1ac7b6f5a53fbd22bdcc068eeed` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M8C4BAH20MQ4JX7QH2VR2KPF`](dev/01M8C4BAH20MQ4JX7QH2VR2KPF/full/) | 포켓몬 컬렉터팩, PSA10 확정! 대표 카드는 님피아 VMAX | 판매 중 | 149/160 | `7fdb40a1b6f5b577ba3b1e25eb46f3443fcb8cff14cd6bbb1e5b150ff76a74f0` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰), 전체 재섞기 PENDING(판매 중) | 2026-12-10 17:47 KST |
| dev | [`01M8C4BAS1TRFZH1E49KPD697Q`](dev/01M8C4BAS1TRFZH1E49KPD697Q/full/) | 포켓몬 메가팩, 할로윈팩 기본! PSA10 메가레쿠쟈에 도전 | 완판 종료 | 300/300 | `24fdd3d42b5d1064f63401f7aa570a7a10b2ddacc577193729b3b6b730e6f894` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M8Q1A0C7PY3C8XJVAWY528JW`](dev/01M8Q1A0C7PY3C8XJVAWY528JW/full/) | dev 463 판매 개시 확인 10칸 | 판매 중(칸 모두 팔림, 마감 전) | 10/10 | `f3e932cf034855a8feaceb0194685fe63b1fef37b66112b0483fa823471a32c0` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰), 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:34 KST |
| dev | [`01M8VZ9Q7JWBS0CH6PY7TEASV3`](dev/01M8VZ9Q7JWBS0CH6PY7TEASV3/full/) | [시험] dev 474 결제·다시 고르기 확인 12칸 | 완판 종료 | 12/12 | `4133b9a16cec47049250b5c08366410784dfc732ff728995504666e91db1daf5` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M8WRXPQAN801Q9Y9VY9N0TWJ`](dev/01M8WRXPQAN801Q9Y9VY9N0TWJ/full/) | [시험] 라이브 시나리오 확인 15칸 | 완판 종료 | 15/15 | `40ae8e0cebe172fc03247b4cfee965bce282093d21fc04b6f2fb88b0ddfb16be` | `INCOMPLETE` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰) | 2026-12-10 18:34 KST |
| dev | [`01M8Z44YWTTQE5DHY3YRVRVBSB`](dev/01M8Z44YWTTQE5DHY3YRVRVBSB/full/) | [d480pl] 정책3 구매·다시 고르기 시험 12칸 | 완판 종료 | 12/12 | `f865dfd8d2aead0a5378880748f42361229f16182498a196871313d7014368f8` | `FAILED` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰), precommit 시각 토큰 FAIL(dev는 Sigstore 토큰 없음) | 2026-12-10 18:34 KST |
| dev | [`01M8Z45D5WTXK1VQRCZ9026J0W`](dev/01M8Z45D5WTXK1VQRCZ9026J0W/full/) | [시험] dev480-test-payments 결제 시험 12칸 | 완판 종료 | 12/12 | `63268106df2a3265e1831670f80049442e1de78837de3bfcd4b4943b4e0e2d11` | `FAILED` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰), precommit 시각 토큰 FAIL(dev는 Sigstore 토큰 없음) | 2026-12-10 18:34 KST |
| dev | [`01M97GCWKCFCV9NDMZ4C0FFX83`](dev/01M97GCWKCFCV9NDMZ4C0FFX83/full/) | PSA 10 리자몽 ex 드랍 | 판매 중 | 0/10 | `b5b1d00089af9a477333e59b0265e2ec4488a6991395da69447c37a1125a4591` | `FAILED` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰), precommit 시각 토큰 FAIL(dev는 Sigstore 토큰 없음), 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:34 KST |
| dev | [`01M97GD6618WB6Q87SMYGBSM65`](dev/01M97GD6618WB6Q87SMYGBSM65/full/) | CARD NOVA 리밋팩 · PSA 10 22구 | 판매 중 | 4/22 | `034f5c7ab306ad67fe5d1615eedc8685f74679a6597b0a1e521ee6c40bc3c367` | `FAILED` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰), precommit 시각 토큰 FAIL(dev는 Sigstore 토큰 없음), 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:34 KST |
| dev | [`01M97GDEV6ZCMKQ0S95T15ZQVH`](dev/01M97GDEV6ZCMKQ0S95T15ZQVH/full/) | PSA 10 보아 행콕 드랍 | 판매 중 | 3/10 | `8f16220282a1d705ef2a2b03d1467aeef77070bf4f94bab701dde6fef267cbca` | `FAILED` | 판매 전 시각 토큰 MISSING(dev 시험용 토큰), precommit 시각 토큰 FAIL(dev는 Sigstore 토큰 없음), 전체 재섞기 PENDING(판매 중) | 2026-12-10 18:34 KST |

## dev 회차 `01M8C4BAH20MQ4JX7QH2VR2KPF`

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

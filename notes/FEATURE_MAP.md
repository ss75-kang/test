# 기능 · 테스트 매핑 (FEATURE_MAP)

기능 ID와 테스트 ID를 이어 읽는 표다. ID 규칙은 CLAUDE.md 「이름 규칙」의 「ID 규칙」을 따른다.

- 이 파일은 담당 서브에이전트가 직접 쓰지 않는다. 두 담당의 보고를 받아 메인 대화가 한 번에 적는다.
- 지운 ID는 다시 쓰지 않는다. 기능을 없애면 행을 지우지 말고 비고에 「폐기」라고 적는다.
- 근거: 검증 기준 `harness/CONTRACT-N.md`의 「지킬 기능」 · 「재현 테스트」 · 「영향 범위」 표, 체크리스트 `notes/keep-N.md`, 테스트 주석.

## 문제 1 상품 목록

| 기능 ID | 기능 | 문제 | 검증 기준 번호 | 테스트 ID | 영향받는 화면 | 비고 |
|---|---|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | 1 | R1 | T-CATALOG-001-FUNC-001 · T-CATALOG-001-FUNC-002 | 상품 목록(전체 · 종류별) | ★ |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | 1 | R2 | T-CATALOG-002-FUNC-001 · T-CATALOG-002-FUNC-002 | 상품 목록(전체 · 종류별) | ★ |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | 1 | R3 | T-CATALOG-003-FUNC-001 · T-CATALOG-003-FUNC-002 · T-CATALOG-003-FUNC-003 | 상품 목록의 주요 재료 칸 | ★ |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | 1 | R4 | T-CATALOG-004-FUNC-001 · T-CATALOG-004-FUNC-002 | 상품 목록의 재고 칸 | ★ · keep-1.md의 두 줄(「품절」 · 「영업 매장만 합산」)이 이 ID 하나 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | 1 | R5 | T-CATALOG-005-FUNC-001 · T-CATALOG-005-FUNC-002 · T-CATALOG-005-FUNC-003 · T-CATALOG-005-FUNC-004 | 상품 목록의 별점 칸 | ★ |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | 1 | R6 | T-CATALOG-006-FUNC-001 | 상품 목록 → 상품 상세 | ★ |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | 1 | R7 | T-CATALOG-007-FUNC-001 · T-CATALOG-007-FUNC-002 | 상품 목록 | ★ |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | 1 | C1 | T-CATALOG-008-FUNC-001 | 상품 상세의 리뷰 머리 · 상품 목록 | ★ · 별점 계산(`Product.rating_summary`)을 목록과 함께 쓴다 |
| F-CATALOG-009 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | 1 | G1 | T-CATALOG-009-REG-001 | 상품 목록(전체 · 종류별) | 재현 테스트. 고치기 전 실패, 고친 뒤 통과 |

## 문제 2 골드 회원 금액

2단계(원인 분석) 보고로 적었다. 번호는 `harness/CONTRACT-2.md`의 「지킬 기능」 표(P1~P4) 다음 「재현 테스트」 표(C1 · G1 · G2) 순서다. 테스트 ID는 3단계에 담당이 보고한 것을 적었다(파일 `catalog/tests/test_2_features.py` · `test_2_problem.py`).

| 기능 ID | 기능 | 문제 | 검증 기준 번호 | 테스트 ID | 코드 | 영향받는 화면 | 비고 |
|---|---|---|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | 2 | P1 | T-PRICING-001-FUNC-001 → `BasicTierTests.test_p1_basic_tier_sees_list_price_everywhere` (subTest 3행) | `catalog/shop_views.py:cart_view` · `order_create` · `product_detail`의 일반 등급 경로 | 목록 · 상세 · 장바구니 · 주문 완료 | 체크리스트에 있음(예시 한 줄). 회원가 함수를 일반 등급에 쓰면 끝자리가 깎인다 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | 2 | P2 | T-PRICING-002-FUNC-001 → `GoldPriceTests.test_p2_gold_price_in_list` · T-PRICING-002-FUNC-002 → `test_p2_gold_price_in_detail` · T-PRICING-002-FUNC-003 → `test_p2_gold_price_in_order_complete` (각 subTest 2행) | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `cart_view` · `order_create` | 목록 · 상세 · 장바구니 · 주문 완료 | 체크리스트에 없음 — ★로 더한다 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | 2 | P3 | T-PRICING-003-FUNC-001 → `LineAndTotalTests.test_p3_order_line_and_total` (subTest 2행) · T-PRICING-003-FUNC-002 → `test_p3_cart_line_and_total` | `catalog/shop_views.py:cart_view` · `order_create` | 장바구니 · 주문 완료 | 체크리스트에 없음 — ★로 더한다 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 2 | P4 | T-PRICING-004-FUNC-001 → `BannerTests.test_p4_banner_matches_rate_on_detail` · T-PRICING-004-FUNC-002 → `test_p4_banner_matches_rate_on_pickup_page` | `templates/partials/header_extra.html:11` · `catalog/templatetags/member.py`(할인율을 읽는 함수) | 모든 화면 머리글(픽업 예약 화면 포함) | 체크리스트에 없음 — ★로 더한다 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | 2 | C1 | T-PRICING-005-REG-001 → `MemberPriceProblemTests.test_c1_cart_unit_equals_detail_price` | `catalog/shop_views.py:cart_view`(70줄) | 장바구니 · 상세 | 재현 테스트. 고치기 전 실패, 고친 뒤 통과 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | 2 | G1 | T-PRICING-006-REG-001 → `MemberPriceProblemTests.test_g1_screens_follow_rate_setting` | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` | 목록 · 상세 · 장바구니 · 주문 완료 · 배너 | 재현 테스트. 지금 5곳 중 2곳만 따라간다 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | 2 | G2 | T-PRICING-007-REG-001 → `MemberPriceProblemTests.test_g2_rate_read_from_one_setting_and_no_literals` | 같은 세 파일 | — | 재현 테스트. 지금 설정 참조 2곳(`shop_views.py:16` · `member.py:16`), 하드코딩 3곳 |

## 문제 3 픽업 예약

2단계(원인 분석) 보고로 적었다. 번호는 `harness/CONTRACT-3.md`의 「지킬 기능」 표(OK · RP2~RP6 · PRIO) 다음 「재현 테스트」 표(C1 · C2) 순서다. 테스트 ID는 3단계에 담당이 보고한 것을 적었다(파일 `reservations/tests/test_3_features.py` · `test_3_problem.py`). 「예약 현황」 표(ST)는 3단계에서 더해져 맨 끝에 있다.

| 기능 ID | 기능 | 문제 | 검증 기준 번호 | 테스트 ID | 코드 | 영향받는 화면 | 비고 |
|---|---|---|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | 3 | OK | T-PICKUP-001-FUNC-001 → `PickupFeatureTests.test_ok_valid_reservation_is_saved_with_notification` | `reservations/views.py:reservation_new`(77-84줄) | 픽업 예약 · 예약 완료 | 체크리스트에 없음 — ★로 더한다 |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | 3 | RP2 | T-PICKUP-002-FUNC-001 → `PickupFeatureTests.test_rp2_pickup_time_within_opening_hours_until_30min_before_close` (subTest 4행: 19:30 · 19:31 · 08:00 · 07:59) | `reservations/views.py:reservation_new`(54-59줄) | 픽업 예약 | 체크리스트에 있음(예시 한 줄) |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | 3 | RP3 | T-PICKUP-003-FUNC-001 → `PickupFeatureTests.test_rp3_pickup_from_two_hours_after_now` (subTest 2행: 16:00 · 15:59) | 같은 함수(60-61줄) | 픽업 예약 | 체크리스트에 없음 — ★로 더한다 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | 3 | RP4 | T-PICKUP-004-FUNC-001 → `PickupFeatureTests.test_rp4_pickup_date_within_seven_days` (subTest 2행: 12-08 · 12-09) | 같은 함수(49-50줄) | 픽업 예약 | 체크리스트에 없음 — ★로 더한다 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | 3 | RP5 | T-PICKUP-005-FUNC-001 → `PickupFeatureTests.test_rp5_quantity_one_to_ten` (subTest 4행: 0 · 1 · 10 · 11개) | 같은 함수(47-48줄) | 픽업 예약 | 체크리스트에 없음 — ★로 더한다 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | 3 | RP6 | T-PICKUP-006-FUNC-001 → `PickupFeatureTests.test_rp6_same_time_crowd_over_daily_limit_is_refused_with_remaining` (subTest 3행: 3개 거절 · 2개 완료 · 다른 날 10개 완료) | 같은 함수(63-70줄) | 픽업 예약 | 체크리스트에 없음 — ★로 더한다. 원인 2의 코드와 같은 줄을 지나므로 가장 꼼꼼히 지킨다 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | 3 | PRIO | T-PICKUP-007-FUNC-001 → `PickupFeatureTests.test_prio_only_highest_priority_message_is_shown` (subTest 5행) | 같은 함수(47-70줄의 `elif` 순서) | 픽업 예약 | 체크리스트에 없음 — ★로 더한다 |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | 3 | C1 | T-PICKUP-008-REG-001 → `PickupProblemTests.test_c1_closed_weekday_refused_and_other_days_accepted` (subTest 2행: 12-07 월 · 12-06 일) | `reservations/views.py:reservation_new`(51-52줄) | 픽업 예약 | 재현 테스트. 원인 1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | 3 | C2 | T-PICKUP-009-REG-001 → `PickupProblemTests.test_c2_daily_limit_counts_all_times_of_the_day` (subTest 2행: 3개 거절 · 2개 완료) | `reservations/views.py:reservation_new`(63-70줄, 66줄) | 픽업 예약 | 재현 테스트. 원인 2 |
| F-PICKUP-010 | 예약한 뒤 같은 화면의 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 하루 한도, 한도 초과를 보여 준다 | 3 | ST | T-PICKUP-010-FUNC-001 → `PickupFeatureTests.test_st_status_table_after_reservation_shows_day_total_and_limit` · T-PICKUP-010-FUNC-002 → `test_st_status_table_marks_over_limit_only_above_limit` (subTest 2행: 합계 12개 정상 · 13개 한도 초과) | `reservations/status.py:15-40`(코드는 바꾸지 않는다) | 픽업 예약 · 예약 완료의 현황 표 | 3단계 담당이 더한 기능(검증 기준 「지킬 기능」 표의 ST 행). 한도 거절이 바뀌면 표의 합계가 달라질 수 있어 지킨다. 체크리스트(`keep-3.md`)에는 없음 |

- 문제 3 테스트 ID의 뒤 번호는 테스트 함수 순서다. 재현 테스트 C1 · C2는 고치기 전에 실패하는 것이 맞다.

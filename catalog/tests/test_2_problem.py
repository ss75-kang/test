"""문제 2 골드 회원 금액이 화면마다 다르다 — 재현 테스트: 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

테스트 이름의 첫 토막(c1 · g1 · g2)이 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다.
맞다고 볼 금액은 업무 규칙으로 계산한 값이다(4,350 × 90 ÷ 100 = 3,915 → 3,910원). 지금 장바구니 화면 값을 베끼지 않는다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTests(TestCase):
    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        product = make_product("호두 깜빠뉴", make_category(), price=4350)  # Given: 정가 4,350원 상품
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When: 골드 등급으로 2개를 담아 주문까지 간다
        shown = (
            f"상세 회원가 {seen['detail']} · 장바구니 단가 {seen['cart_unit']} · 줄 금액 {seen['cart_line']} · "
            f"합계 {seen['cart_total']} · 주문 금액 {seen['order_total']}"
        )
        self.assertEqual(seen["detail"], "3,910원", shown)  # Then: 상세 4,350 × 90 ÷ 100 = 3,915 → 3,910
        self.assertEqual(seen["cart_unit"], seen["detail"], shown)  # Then: 장바구니 단가 = 상세 회원가
        self.assertEqual(seen["cart_unit"], "3,910원", shown)  # Then: 규칙 값 3,910원
        self.assertEqual(seen["cart_line"], "7,820원", shown)  # Then: 줄 금액 3,910 × 2
        self.assertEqual(seen["cart_total"], seen["order_total"], shown)  # Then: 장바구니 합계 = 주문 금액
        self.assertEqual(seen["cart_total"], "7,820원", shown)  # Then: 규칙 값 7,820원

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_screens_follow_rate_setting(self):
        product = make_product("호두 깜빠뉴", make_category(), price=4350)  # Given: 정가 4,350원 상품
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 이 테스트 안에서만 할인율 15%
            seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When: 골드 등급으로 다섯 화면을 본다
        report = follow_report(seen)  # 규칙 값: 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원 · 「골드 회원 15% 할인」
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))  # Then: 다섯 곳 모두 따른다(5/5)

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_one_setting_and_no_literals(self):
        found = source_report()  # When: 앱 코드에서 설정 참조와 하드코딩 위치를 훑는다
        message = f"설정 참조 {len(found['setting_reads'])}곳 {found['setting_reads']} · 하드코딩 {len(found['literals'])}곳 {found['literals']}"
        self.assertEqual(len(found["setting_reads"]), 1, message)  # Then: 설정 참조 1곳
        self.assertEqual(len(found["literals"]), 0, message)  # Then: 하드코딩 0곳

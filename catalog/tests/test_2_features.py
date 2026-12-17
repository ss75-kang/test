"""문제 2 회원가 — 지킬 기능(회귀 테스트): 고치기 전후 모두 통과해야 한다.

맞다고 볼 금액은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
검사는 화면에 보이는 글자(목록 표의 칸, 상세 · 장바구니 · 주문 완료의 금액, 머리글 배너)로 한다.
테스트 이름의 첫 토막(p1 · p2 …)이 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.

골드 장바구니의 4,350원 단가 · 합계는 지금 틀리게 나오는 알려진 버그(재현 C1)라서 여기서 정답으로 확인하지 않는다.
장바구니 금액은 재현 테스트(test_2_problem.py)가 맡는다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pages import read_rows
from catalog.tests.pricing_flow import screen_prices, set_tier


# 제공 도구(screen_prices)는 상품 하나만 담는다. 여러 상품을 한 주문에 담는 흐름만 여기에 둔다.
def order_screen(client, items, tier="gold"):
    """items = [(상품, 수량), ...]을 담아 주문하고, 주문 완료 화면의 {slug: 줄 금액 글자}와 주문 금액 글자를 돌려준다."""
    set_tier(client, tier)
    client.post("/cart/clear/")
    for product, quantity in items:
        client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
    html = client.post("/order/", follow=True).content.decode("utf-8")
    rows = read_rows(html.replace("<tr data-line=", "<tr data-product="))
    total = re.search(r'id="order-total"[^>]*>(.*?)</', html, flags=re.S).group(1).strip()
    return {row["slug"]: row["line_total"] for row in rows}, total


def make_priced(price, name="호두 깜빠뉴"):
    return make_product(name, make_category(), price=price)


class BasicTierTests(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (정가, 등급, 수량, 화면 키 → 정답)
            (4350, "basic", 2, {
                "list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "cart_line": "8,700원",
                "cart_total": "8,700원", "order_unit": "4,350원", "order_total": "8,700원", "banner": "",
            }),
            # 같은 상품을 골드로: 4,350 × 90 ÷ 100 = 3,915 → 3,910원 (골드 장바구니는 재현 C1이 맡는다)
            (4350, "gold", 2, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원", "order_total": "7,820원"}),
            (2995, "basic", 3, {
                "list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                "cart_total": "8,985원", "order_unit": "2,995원", "order_total": "8,985원", "banner": "",
            }),
        ]
        for price, tier, quantity, expected in rows:
            with self.subTest(price=price, tier=tier, quantity=quantity):
                product = make_priced(price)  # Given: 정가가 price인 상품
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)  # When: 등급을 고르고 목록 → 상세 → 장바구니 → 주문
                for key, shown in expected.items():  # Then: 화면마다 보이는 금액 · 배너
                    self.assertEqual(seen[key], shown, f"정가 {price:,}원 · {tier} · {quantity}개 — {key} 화면: 「{seen[key]}」(「{shown}」이어야 함)")


class GoldPriceTests(TestCase):
    PRICES = [(4350, "3,910원"), (5000, "4,500원")]  # 정답 데이터셋: 버릴 끝자리가 있다 / 없다

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_in_list(self):
        for price, shown in self.PRICES:
            with self.subTest(price=price):
                product = make_priced(price)  # Given: 정가가 price인 상품
                seen = screen_prices(self.client, product.slug, tier="gold")  # When: 골드 등급으로 화면을 연다
                self.assertEqual(seen["list"], shown, f"정가 {price:,}원 → 목록 회원가 「{seen['list']}」(「{shown}」이어야 함)")  # Then: 목록의 회원가 칸

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-002
    def test_p2_gold_price_in_detail(self):
        for price, shown in self.PRICES:
            with self.subTest(price=price):
                product = make_priced(price)  # Given: 정가가 price인 상품
                seen = screen_prices(self.client, product.slug, tier="gold")  # When: 골드 등급으로 화면을 연다
                self.assertEqual(seen["detail"], shown, f"정가 {price:,}원 → 상세 회원가 「{seen['detail']}」(「{shown}」이어야 함)")  # Then: 상세의 회원가

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-003
    def test_p2_gold_price_in_order_complete(self):
        for price, shown in self.PRICES:
            with self.subTest(price=price):
                product = make_priced(price)  # Given: 정가가 price인 상품
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드 등급으로 1개를 주문한다
                self.assertEqual(seen["order_unit"], shown, f"정가 {price:,}원 → 주문 완료 단가 「{seen['order_unit']}」(「{shown}」이어야 함)")  # Then: 주문 완료의 단가
                self.assertEqual(seen["order_total"], shown, f"정가 {price:,}원 1개 → 주문 금액 「{seen['order_total']}」(「{shown}」이어야 함)")  # Then: 주문 금액


class LineAndTotalTests(TestCase):
    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_order_line_and_total(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: ([(정가, 수량), ...], 줄 금액들, 주문 금액)
            ([(4350, 2)], ["7,820원"], "7,820원"),  # 3,910 × 2
            ([(4350, 2), (5000, 1)], ["7,820원", "4,500원"], "12,320원"),  # 7,820 + 4,500 × 1
        ]
        for items, lines, total in rows:
            with self.subTest(items=items):
                products = [(make_priced(price), quantity) for price, quantity in items]  # Given: 정가 · 수량이 다른 상품들
                seen_lines, seen_total = order_screen(self.client, products, tier="gold")  # When: 골드 등급으로 담아 주문한다
                got = [seen_lines[product.slug] for product, _ in products]
                self.assertEqual(got, lines, f"{items} → 줄 금액 {got}({lines}이어야 함)")  # Then: 주문 완료의 줄 금액
                self.assertEqual(seen_total, total, f"{items} → 주문 금액 「{seen_total}」(「{total}」이어야 함)")  # Then: 주문 금액 = 줄 금액의 합

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_cart_line_and_total(self):
        # 정가 5,000원은 버릴 끝자리가 없어 지금 장바구니도 규칙과 같다(4,350원 장바구니는 재현 C1이 맡는다)
        product = make_priced(5000)  # Given: 정가 5,000원 상품
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When: 골드 등급으로 2개를 장바구니에 담는다
        self.assertEqual(seen["cart_unit"], "4,500원", f"장바구니 단가 「{seen['cart_unit']}」(「4,500원」이어야 함)")  # Then: 단가 5,000 × 90 ÷ 100 = 4,500
        self.assertEqual(seen["cart_line"], "9,000원", f"장바구니 줄 금액 「{seen['cart_line']}」(「9,000원」이어야 함)")  # Then: 줄 금액 4,500 × 2
        self.assertEqual(seen["cart_total"], "9,000원", f"장바구니 합계 「{seen['cart_total']}」(「9,000원」이어야 함)")  # Then: 합계


class BannerTests(TestCase):
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_matches_rate_on_detail(self):
        product = make_priced(4350)  # Given: 상품 하나, 설정은 그대로(골드 10%)
        seen = screen_prices(self.client, product.slug, tier="gold")  # When: 골드 등급으로 상세 화면을 연다
        self.assertEqual(seen["banner"], "골드 회원 10% 할인", f"상세 화면 배너 「{seen['banner']}」(「골드 회원 10% 할인」이어야 함)")  # Then: 머리글 배너

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-002
    def test_p4_banner_matches_rate_on_pickup_page(self):
        set_tier(self.client, "gold")  # Given: 골드 등급, 설정은 그대로(골드 10%)
        response = self.client.get("/reservations/new/")  # When: 픽업 예약 화면을 연다
        self.assertContains(response, "골드 회원 10% 할인", msg_prefix="픽업 예약 화면 배너")  # Then: 머리글 배너

"""문제 1 상품 목록 — 지킬 기능(회귀 테스트): 고치기 전후 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
검사는 화면에 보이는 글자(목록 표의 칸, 상세 화면의 글자)로 한다. 쿼리 모양 · 함수 이름은 보지 않는다.
테스트 이름의 첫 토막(r1 · c1 …)이 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def rating_head(client, product):
    """상세 화면 리뷰 머리(「리뷰 ⟨별점⟩」)에 보이는 별점 글자."""
    html = client.get(f"/products/{product.slug}/").content.decode("utf-8")
    head = html.split("<h2>리뷰", 1)[1].split("</h2>", 1)[0]
    return " ".join(head.replace("<span class=\"muted\">", " ").replace("</span>", " ").split())


class ListFeatureTests(TestCase):
    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    def test_r1_only_active_products_are_listed(self):
        # 판매 중 5개 + 판매 중지 1개 → 5줄만 보이고 판매 중지 상품은 없다
        cake = make_category("케이크", "cake", 1)
        for i in range(1, 6):
            make_product(f"판매 {i}", cake)
        make_product("중지 상품", cake, is_active=False)
        response = self.client.get("/products/")
        rows = read_rows(response.content)
        self.assertEqual(len(rows), 5, f"판매 중 5개 + 판매 중지 1개 → 목록 {len(rows)}줄(5줄이어야 함)")
        self.assertNotIn("중지 상품", names(rows), "판매 중지 상품이 목록에 보인다")
        self.assertContains(response, "5개</span>")  # 제목 옆 개수도 같은 기준

    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-002
    def test_r1_inactive_hidden_in_category_list_too(self):
        # 종류를 고른 목록에서도 판매 중지 상품은 없다(판매 중 2개 + 중지 1개 → 2줄)
        cake = make_category("케이크", "cake", 1)
        make_product("판매 가", cake)
        make_product("판매 나", cake)
        make_product("중지 다", cake, is_active=False)
        rows = list_rows(self.client, "/products/?category=cake")
        self.assertEqual(names(rows), ["판매 가", "판매 나"], f"종류별 목록 {names(rows)}")

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    def test_r2_category_order_then_name_order(self):
        # 식빵(순서 2)을 먼저 등록하고 케이크(순서 1)를 나중에 등록한다.
        # 상품명만으로 정렬하면 「가나 식빵」이 맨 앞, 등록 순서대로면 「호두 롤」이 앞, 종류 이름순이면 식빵이 앞이다.
        bread = make_category("식빵", "bread", 2)
        cake = make_category("케이크", "cake", 1)
        make_product("가나 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        got = names(list_rows(self.client))
        self.assertEqual(got, ["녹차 롤", "호두 롤", "가나 식빵"], f"전체 목록 순서 {got}")

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-002
    def test_r2_name_order_inside_selected_category(self):
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("딸기 롤", cake)
        got = names(list_rows(self.client, "/products/?category=cake"))
        self.assertEqual(got, ["녹차 롤", "딸기 롤", "호두 롤"], f"종류별 목록 순서 {got}")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-001
    def test_r3_three_ingredients_all_shown(self):
        # 재료 3개 → 3개 모두 표시(「외 0개」가 붙지 않는다). 이름순과 다르게 넣는다.
        cake = make_category("케이크", "cake", 1)
        make_product("재료3", cake, ingredients=["호두", "밀가루", "버터"])
        got = by_name(list_rows(self.client))["재료3"]["ingredients"]
        self.assertEqual(got, "밀가루, 버터, 호두", f"재료 3개 → 「{got}」")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-002
    def test_r3_four_ingredients_cut_to_three_plus_more(self):
        # 재료 4개 → 가나다순 3개 + 「외 1개」
        cake = make_category("케이크", "cake", 1)
        make_product("재료4", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        got = by_name(list_rows(self.client))["재료4"]["ingredients"]
        self.assertEqual(got, "밀가루, 버터, 설탕 외 1개", f"재료 4개 → 「{got}」")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-003
    def test_r3_five_ingredients_count_the_rest(self):
        # 업무 규칙 예시: 재료 5개(호두, 버터, 밀가루, 설탕, 달걀) → 「달걀, 밀가루, 버터 외 2개」
        cake = make_category("케이크", "cake", 1)
        make_product("재료5", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        got = by_name(list_rows(self.client))["재료5"]["ingredients"]
        self.assertEqual(got, "달걀, 밀가루, 버터 외 2개", f"재료 5개 → 「{got}」")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    def test_r4_only_open_stores_are_summed(self):
        # 본점 3 + 강남점 4 + 수원점(휴업) 10 → 「7개」. 리뷰(숨김 포함 3개)가 있어도 합이 부풀지 않는다.
        # (재고와 리뷰를 한 쿼리에서 조인하면 합이 리뷰 수만큼 곱해지므로 리뷰가 있는 상품으로 확인한다)
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("재고합", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, (1, True)])
        got = by_name(list_rows(self.client))["재고합"]["stock"]
        self.assertEqual(got, "7개", f"영업 3 + 4, 휴업 10 → 「{got}」(7개여야 함)")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-002
    def test_r4_soldout_boundary(self):
        # 영업 매장 재고 0개 → 「품절」 / 1개 → 「1개」 / 휴업 매장에만 5개 → 「품절」 / 영업 0 + 휴업 5 → 「품절」
        cake = make_category("케이크", "cake", 1)
        open_store, closed = make_store("본점"), make_store("수원점", is_open=False)
        make_product("영업0", cake, stocks=[(open_store, 0)])
        make_product("영업1", cake, stocks=[(open_store, 1)])
        make_product("휴업만", cake, stocks=[(closed, 5)])
        make_product("영업0휴업5", cake, stocks=[(open_store, 0), (closed, 5)])
        make_product("재고행없음", cake)
        rows = by_name(list_rows(self.client))
        got = {name: rows[name]["stock"] for name in rows}
        self.assertEqual(
            got,
            {"영업0": "품절", "영업1": "1개", "휴업만": "품절", "영업0휴업5": "품절", "재고행없음": "품절"},
            f"재고 칸 {got}",
        )

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-001
    def test_r5_hidden_review_excluded_and_half_up(self):
        # 보이는 리뷰 4 · 4 · 5 · 4점 + 숨김 1점 → 평균 4.25 → 「4.3 (4)」(Python round는 4.2)
        cake = make_category("케이크", "cake", 1)
        make_product("별점", cake, reviews=[4, 4, 5, 4, (1, True)])
        got = by_name(list_rows(self.client))["별점"]["rating"]
        self.assertEqual(got, "4.3 (4)", f"보이는 4·4·5·4 + 숨김 1 → 「{got}」(4.3 (4)여야 함)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-002
    def test_r5_just_below_half_rounds_down(self):
        # 5점 6개 + 4점 19개 = 106 ÷ 25 = 4.24 → 「4.2 (25)」(한 칸 넘은 값: 무조건 올림하면 4.3)
        cake = make_category("케이크", "cake", 1)
        make_product("별점424", cake, reviews=[5] * 6 + [4] * 19)
        got = by_name(list_rows(self.client))["별점424"]["rating"]
        self.assertEqual(got, "4.2 (25)", f"평균 4.24 → 「{got}」(4.2 (25)여야 함)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-003
    def test_r5_no_visible_review(self):
        # 리뷰 0개 → 「리뷰 없음」 / 숨김 리뷰만 있어도 → 「리뷰 없음」
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰0", cake)
        make_product("숨김만", cake, reviews=[(2, True)])
        rows = by_name(list_rows(self.client))
        got = {name: rows[name]["rating"] for name in rows}
        self.assertEqual(got, {"리뷰0": "리뷰 없음", "숨김만": "리뷰 없음"}, f"별점 칸 {got}")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-004
    def test_r5_single_review(self):
        # 리뷰 1개(5점) → 「5.0 (1)」
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰1", cake, reviews=[5])
        got = by_name(list_rows(self.client))["리뷰1"]["rating"]
        self.assertEqual(got, "5.0 (1)", f"리뷰 1개(5점) → 「{got}」")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다 (R6) · F-CATALOG-006 · T-CATALOG-006-FUNC-001
    def test_r6_name_links_to_detail(self):
        # slug가 cake-001이면 /products/cake-001/ 이고, 그 주소를 열면 그 상품의 상세 화면이다
        cake = make_category("케이크", "cake", 1)
        make_product("링크 상품", cake, slug="cake-001")
        make_product("다른 상품", cake, slug="cake-002")
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["링크 상품"]["href"], "/products/cake-001/", f"링크 {rows['링크 상품']['href']}")
        self.assertEqual(rows["다른 상품"]["href"], "/products/cake-002/", f"링크 {rows['다른 상품']['href']}")
        detail = self.client.get(rows["링크 상품"]["href"])
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, '<h1 id="product-name">링크 상품</h1>')

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) · F-CATALOG-007 · T-CATALOG-007-FUNC-001
    def test_r7_stock_change_shows_on_next_request(self):
        # 본점 재고 3 → 8로 바꾼 뒤 새로 고침 → 「12개」(8 + 4). 바꾸기 전 요청은 「7개」
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고변경", cake, stocks=[(main, 3), (gangnam, 4)])
        before = by_name(list_rows(self.client))["재고변경"]["stock"]
        self.assertEqual(before, "7개", f"바꾸기 전 「{before}」(7개여야 함)")
        Stock.objects.filter(store=main, product=product).update(quantity=8)
        after = by_name(list_rows(self.client))["재고변경"]["stock"]
        self.assertEqual(after, "12개", f"재고를 바꾼 뒤 새로 고침 → 「{after}」(12개여야 함: 예전 값이면 7개)")

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) · F-CATALOG-007 · T-CATALOG-007-FUNC-002
    def test_r7_review_change_shows_on_next_request(self):
        # 리뷰 4 · 4 → 「4.0 (2)」, 5점 리뷰를 더하면 「4.3 (3)」, 그 리뷰를 숨기면 다시 「4.0 (2)」
        cake = make_category("케이크", "cake", 1)
        product = make_product("리뷰변경", cake, reviews=[4, 4])
        step1 = by_name(list_rows(self.client))["리뷰변경"]["rating"]
        review = Review.objects.create(product=product, rating=5)
        step2 = by_name(list_rows(self.client))["리뷰변경"]["rating"]
        Review.objects.filter(pk=review.pk).update(is_hidden=True)
        step3 = by_name(list_rows(self.client))["리뷰변경"]["rating"]
        self.assertEqual((step1, step2, step3), ("4.0 (2)", "4.3 (3)", "4.0 (2)"), f"새로 고침마다 별점 {step1} → {step2} → {step3}")


class DetailFeatureTests(TestCase):
    # 기능: 상품 상세의 별점도 목록과 같게 보인다 (C1) · F-CATALOG-008 · T-CATALOG-008-FUNC-001
    def test_c1_detail_rating_matches_list(self):
        # 4 · 4 · 5 · 4 + 숨김 1 → 「4.3 (4)」 / 리뷰 없음 → 「리뷰 없음」 / 5점 1개 → 「5.0 (1)」 / 4.24 → 「4.2 (25)」
        cake = make_category("케이크", "cake", 1)
        cases = {
            "상세 4.3": (make_product("상세 4.3", cake, reviews=[4, 4, 5, 4, (1, True)]), "4.3 (4)"),
            "상세 없음": (make_product("상세 없음", cake), "리뷰 없음"),
            "상세 5.0": (make_product("상세 5.0", cake, reviews=[5]), "5.0 (1)"),
            "상세 4.2": (make_product("상세 4.2", cake, reviews=[5] * 6 + [4] * 19), "4.2 (25)"),
        }
        rows = by_name(list_rows(self.client))
        got = {name: (rating_head(self.client, product), rows[name]["rating"]) for name, (product, _) in cases.items()}
        want = {name: (expected, expected) for name, (_, expected) in cases.items()}
        self.assertEqual(got, want, f"(상세, 목록) 별점 {got}")

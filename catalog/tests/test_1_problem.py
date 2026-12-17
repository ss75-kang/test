"""문제 1 상품 목록이 느리다 — 재현 테스트: 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

테스트 이름의 첫 토막(g1)이 harness/CONTRACT-1.md 「재현 테스트」 표의 번호다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8  # 통과 기준: 상품 수와 무관하게 이 개수 이하


def count_queries(client, url="/products/"):
    with CaptureQueriesContext(connection) as captured:
        response = client.get(url)
    assert response.status_code == 200
    return len(captured.captured_queries), response.content.count(b"data-product=")


class ProductListQueryTests(TestCase):
    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-009 · T-CATALOG-009-REG-001
    def test_g1_query_count_does_not_grow_with_products(self):
        category = make_category("대량", "bulk", display_order=99)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        small, small_rows = count_queries(self.client)
        make_products(20, category, stores)  # 모두 25개
        large, large_rows = count_queries(self.client)
        self.assertEqual((small_rows, large_rows), (5, 25), f"화면에 보인 행 {small_rows}줄 · {large_rows}줄(5줄 · 25줄이어야 함)")
        message = f"상품 {small_rows}개 → 쿼리 {small}개, 상품 {large_rows}개 → 쿼리 {large}개({large - small}개 증가)"
        self.assertEqual(small, large, message)
        self.assertLessEqual(large, MAX_QUERIES, f"{message} — {MAX_QUERIES}개 이하여야 함")

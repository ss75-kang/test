"""문제 3 픽업 예약 — 지킬 기능(회귀 테스트): 고치기 전후 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
검사는 화면에 보이는 글자(결과 문구, 「예약 현황」 표)와 저장된 수(예약 · 알림)로 한다.
테스트 이름의 첫 토막(ok · rp2 · prio …)이 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.

지금 시각은 2026-12-01(화) 14:00(서울)으로 고정한다. 본점 08:00~20:00, 월요일 휴무.
날짜는 화~토요일로 잡는다 — 월요일 · 일요일은 이번에 고칠 휴무 요일 판단(재현 C1)이 걸려 있다
(예외: PRIO의 12-14(월)은 날짜 범위가 먼저 걸려 휴무 판단까지 가지 않는다).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
DONE = "예약 완료"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_OVER2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


def check_result(test, result, expected, before):
    """결과 문구와 저장 수를 확인한다. 완료면 예약 1건 · 알림 1건이 늘고, 거절이면 안내 그대로 보이고 저장 0건이다."""
    after = saved_counts()
    if expected == DONE:
        test.assertTrue(result["message"].startswith("예약 완료: 확인 번호 P"), f"예약 완료여야 함 → 화면 「{result['message']}」")
        test.assertEqual(after["reservations"] - before["reservations"], 1, "예약 1건이 늘어야 함")
        test.assertEqual(after["notifications"] - before["notifications"], 1, "매장 알림 1건이 늘어야 함")
    else:
        test.assertEqual(result["message"], expected)
        test.assertEqual(after, before, "거절하면 아무것도 저장하지 않는다")


def status_rows(html):
    """「예약 현황」 표의 행을 칸 이름(date · store · product · total · limit · state)별 화면 글자로 읽는다."""
    table = html.split('id="reservation-status"', 1)[1].split("</table>", 1)[0]
    rows = []
    for tr in re.findall(r"<tr>(.*?)</tr>", table, flags=re.S):
        cells = re.findall(r'data-col="(\w+)">(.*?)</td>', tr, flags=re.S)
        if cells:
            rows.append({name: " ".join(re.sub(r"<[^>]+>", "", text).split()) for name, text in cells})
    return rows


class PickupFeatureTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)

    def limit_12(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_is_saved_with_notification(self):
        # Given: 규칙을 모두 지키는 예약(수요일 11:00, 2개), 저장된 것은 아직 없다
        before = saved_counts()
        # When: 픽업 예약 화면에 보낸다
        with frozen_now(NOW):
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        # Then: 「예약 완료」 글자, 예약 1건 · 알림 1건, 저장된 수량 2개
        check_result(self, result, DONE, before)
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})
        self.assertEqual(Reservation.objects.get().quantity, 2)

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_opening_hours_until_30min_before_close(self):
        rows = [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]  # 정답 데이터셋 한 줄 = subTest 한 행
        for pickup_time, expected in rows:
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()  # Given: 본점 08:00~20:00, 수요일, 2개
                with frozen_now(NOW):  # When: 그 시각으로 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)
                check_result(self, result, expected, before)  # Then: 완료 또는 영업시간 안내

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_after_now(self):
        rows = [("16:00", DONE), ("15:59", MSG_LEAD)]
        for pickup_time, expected in rows:
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()  # Given: 지금 14:00(화), 오늘 날짜 픽업, 2개
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)
                check_result(self, result, expected, before)  # Then: 16:00은 완료, 15:59는 2시간 안내

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        rows = [("2026-12-08", DONE), ("2026-12-09", MSG_DAYS)]  # 12-08 = 오늘 + 7일(화), 12-09 = 8일째(수)
        for pickup_date, expected in rows:
            with self.subTest(pickup_date=pickup_date):
                before = saved_counts()  # Given: 오늘 12-01, 11:00, 2개
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                check_result(self, result, expected, before)  # Then: 7일째는 완료, 8일째는 7일 안내

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        rows = [(0, MSG_QTY), (1, DONE), (10, DONE), (11, MSG_QTY)]
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                before = saved_counts()  # Given: 수요일 11:00 (한도 행 없음 = 20개)
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                check_result(self, result, expected, before)  # Then: 1 · 10개는 완료, 0 · 11개는 수량 안내

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_crowd_over_daily_limit_is_refused_with_remaining(self):
        # (먼저 있던 예약 날짜 · 시각, 수량) → (이번 날짜 · 시각, 수량) → 정답. 한도 12개.
        rows = [
            ("2026-12-02", "12:00", 10, "2026-12-02", "12:00", 3, MSG_OVER2),  # 10 + 3 = 13 > 12
            ("2026-12-03", "12:00", 10, "2026-12-03", "12:00", 2, DONE),  # 10 + 2 = 12, 한도를 딱 채운다
            ("2026-12-04", "11:00", 10, "2026-12-05", "12:00", 10, DONE),  # 다른 날의 예약은 세지 않는다: 0 + 10 ≤ 12
        ]
        for prior_date, prior_time, prior_qty, date, time, quantity, expected in rows:
            with self.subTest(prior=f"{prior_date} {prior_time} {prior_qty}개", now=f"{date} {time} {quantity}개"):
                if not DailyCapacity.objects.exists():
                    self.limit_12()  # Given: 본점 · 호두 깜빠뉴 하루 한도 12개
                with frozen_now(NOW):  # Given: 먼저 있던 예약을 화면으로 넣는다
                    prior = reserve(self.client, self.store, SLUG, prior_qty, prior_date, prior_time)
                self.assertTrue(prior["ok"], f"먼저 있던 예약이 들어가야 함 → 화면 「{prior['message']}」")
                before = saved_counts()
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, quantity, date, time)
                check_result(self, result, expected, before)  # Then: 남은 수량 안내로 거절 또는 완료

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_is_shown(self):
        # Given: 한도 12개, 12-01 15:00에 10개가 이미 있다(그 시각을 아직 받던 10:00에 넣는다)
        self.limit_12()
        with frozen_now("2026-12-01 10:00"):
            prior = reserve(self.client, self.store, SLUG, 10, "2026-12-01", "15:00")
        self.assertTrue(prior["ok"], f"먼저 있던 예약이 들어가야 함 → 화면 「{prior['message']}」")
        # (함께 어기는 규칙, 수량, 날짜, 시각, 보여야 할 안내)
        rows = [
            ("RP5+RP4", 11, "2026-12-09", "11:00", MSG_QTY),  # 수량이 날짜보다 먼저
            ("RP4+RP2", 2, "2026-12-09", "19:45", MSG_DAYS),  # 날짜 범위가 영업시간보다 먼저
            ("RP4+RP1", 2, "2026-12-14", "11:00", MSG_DAYS),  # 날짜 범위가 휴무(월요일)보다 먼저
            ("RP2+RP3", 2, "2026-12-01", "07:00", MSG_HOURS),  # 영업시간이 2시간보다 먼저
            ("RP3+RP6", 3, "2026-12-01", "15:00", MSG_LEAD),  # 2시간이 한도(10 + 3 > 12)보다 먼저
        ]
        for broken, quantity, date, time, expected in rows:
            with self.subTest(broken=broken):
                before = saved_counts()
                with frozen_now(NOW):  # When: 지금 14:00에 보낸다
                    result = reserve(self.client, self.store, SLUG, quantity, date, time)
                check_result(self, result, expected, before)  # Then: 처음 걸린 규칙의 안내 하나만 보이고 저장 0건

    # 기능: 예약한 뒤 같은 화면의 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 하루 한도, 한도 초과를 보여 준다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_status_table_after_reservation_shows_day_total_and_limit(self):
        # Given: 한도 12개, 12-02(수) 11:00에 2개가 있다
        self.limit_12()
        with frozen_now(NOW):
            first = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        self.assertTrue(first["ok"], f"먼저 있던 예약이 들어가야 함 → 화면 「{first['message']}」")
        # When: 같은 날 12:00에 3개를 예약해 완료 화면을 연다
        with frozen_now(NOW):
            response = self.client.post(
                "/reservations/new/",
                {"store": self.store.pk, "product": SLUG, "quantity": 3, "pickup_date": "2026-12-02", "pickup_time": "12:00"},
            )
        # Then: 완료 화면의 표에 12-02(수) 한 줄: 합계 5개(2 + 3) · 한도 12개 · 정상
        self.assertContains(response, "예약 완료: 확인 번호 P")
        rows = status_rows(response.content.decode("utf-8"))
        self.assertEqual(len(rows), 1, f"표 {len(rows)}줄(날짜 · 매장 · 상품이 같으면 한 줄)")
        self.assertEqual(rows[0]["date"], "12-02(수)")
        self.assertEqual(rows[0]["store"], "본점 (08:00~20:00, 월요일 휴무)")
        self.assertEqual(rows[0]["product"], "호두 깜빠뉴")
        self.assertEqual((rows[0]["total"], rows[0]["limit"], rows[0]["state"]), ("5개", "12개", "정상"))

    # 기능: 예약한 뒤 같은 화면의 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 하루 한도, 한도 초과를 보여 준다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-002
    def test_st_status_table_marks_over_limit_only_above_limit(self):
        # Given: 한도 12개, 저장된 합계 — 12-02(수) 12개 · 12-03(목) 13개
        self.limit_12()
        for pickup, quantity in [("2026-12-02 11:00", 12), ("2026-12-03 11:00", 13)]:
            Reservation.objects.create(store=self.store, product=self.product, quantity=quantity, pickup_at=at(pickup), created_at=at(NOW))
        # When: 픽업 예약 화면을 연다
        with frozen_now(NOW):
            html = self.client.get("/reservations/new/").content.decode("utf-8")
        # Then: 합계가 한도와 같으면 「정상」, 넘으면 「한도 초과」
        by_date = {row["date"]: row for row in status_rows(html)}
        for date, total, state in [("12-02(수)", "12개", "정상"), ("12-03(목)", "13개", "한도 초과")]:
            with self.subTest(date=date):
                self.assertEqual((by_date[date]["total"], by_date[date]["limit"], by_date[date]["state"]), (total, "12개", state))

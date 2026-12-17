"""문제 3 픽업 예약 — 재현 테스트: 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

C1 · C2는 지금 틀린 알려진 버그다. 맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다
(지금 화면의 결과 — 월요일 예약 완료 · 한도를 넘긴 예약 완료 — 를 정답으로 옮겨 적지 않는다).
테스트 이름의 첫 토막(c1 · c2)이 harness/CONTRACT-3.md 「재현 테스트」 표의 번호다.

지금 시각은 2026-12-01(화) 14:00(서울)으로 고정한다. 본점 08:00~20:00, 월요일 휴무.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
SLUG = "walnut-campagne"
DONE = "예약 완료"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."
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


class PickupProblemTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), slug=SLUG)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_refused_and_other_days_accepted(self):
        rows = [("2026-12-07", MSG_CLOSED), ("2026-12-06", DONE)]  # 12-07 = 월요일(휴무), 12-06 = 일요일(휴무 아님)
        for pickup_date, expected in rows:
            with self.subTest(pickup_date=pickup_date):
                before = saved_counts()  # Given: 본점(월요일 휴무), 11:00, 2개
                with frozen_now(NOW):  # When: 그 날짜로 예약한다
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                check_result(self, result, expected, before)  # Then: 월요일은 휴무 안내로 저장 0건, 일요일은 예약 완료

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        # Given: 본점 · 호두 깜빠뉴 하루 한도 12개
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        rows = [("2026-12-02", 3, MSG_OVER2), ("2026-12-03", 2, DONE)]  # 10 + 3 = 13 > 12 / 10 + 2 = 12, 한도를 딱 채운다
        for date, quantity, expected in rows:
            with self.subTest(date=date, quantity=quantity):
                with frozen_now(NOW):  # Given: 같은 날 11:00에 10개가 이미 있다
                    prior = reserve(self.client, self.store, SLUG, 10, date, "11:00")
                self.assertTrue(prior["ok"], f"먼저 있던 예약이 들어가야 함 → 화면 「{prior['message']}」")
                before = saved_counts()
                with frozen_now(NOW):  # When: 12:00(다른 시각)에 예약한다
                    result = reserve(self.client, self.store, SLUG, quantity, date, "12:00")
                check_result(self, result, expected, before)  # Then: 3개는 「남은 수량 2개」로 거절, 2개는 예약 완료

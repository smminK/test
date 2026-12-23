"""문제 3 재현 테스트 — 고치기 전에는 실패하는 것이 정상, 고친 뒤 통과. 기준: harness/CONTRACT-3.md 「재현 테스트」.

맞는 결과는 업무 규칙(docs/rules-3.md)으로 정하고, 화면 안내와 저장된 예약 · 알림 수로 확인한다.
지금 시각은 2026-12-01(화) 14:00(서울)으로 고정한다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
DONE = "예약 완료"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_MONDAY = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_SUNDAY = "선택한 날(일요일)은 강남점 휴무일입니다."


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupProblemTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.walnut = make_product("호두 깜빠뉴", make_category("식빵", "bread"), slug="walnut-campagne")
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def add_reserved(self, when, quantity):
        """먼저 저장돼 있던 예약(화면을 거치지 않아 알림은 없다)."""
        Reservation.objects.create(store=self.store, product=self.walnut, quantity=quantity,
                                   pickup_at=at(when), created_at=at(NOW))

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    @frozen_now(NOW)
    def test_c1_closed_weekday(self):
        gangnam = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=6)  # 일요일 휴무
        rows = [
            # (무엇, 매장, 날짜, 시각, 수량, 정답)
            ("본점 월요일은 휴무", self.store, "2026-12-07", "11:00", 2, MSG_MONDAY),
            ("본점 일요일은 접수", self.store, "2026-12-06", "11:00", 2, DONE),
            ("강남점 일요일은 휴무", gangnam, "2026-12-06", "11:00", 2, MSG_SUNDAY),
            ("강남점 토요일은 접수", gangnam, "2026-12-05", "11:00", 2, DONE),
            ("수량 > 휴무", self.store, "2026-12-07", "11:00", 11, MSG_QUANTITY),
            ("날짜 범위 > 휴무", self.store, "2026-12-14", "11:00", 2, MSG_DAYS),
            ("휴무 > 영업시간", self.store, "2026-12-07", "19:45", 2, MSG_MONDAY),
        ]
        for what, store, date, time, quantity, expected in rows:
            with self.subTest(what):
                Reservation.objects.all().delete()  # Given
                shown = reserve(self.client, store, "walnut-campagne", quantity, date, time)["message"]  # When
                self.assertEqual(shown.split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": int(expected == DONE), "notifications": int(expected == DONE)})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    @frozen_now(NOW)
    def test_c2_daily_limit_across_times(self):
        rows = [
            # (무엇, 먼저 있던 예약 (일시, 수량), 이번 수량(12-02 12:00), 정답)
            ("다른 시각 10 + 3 > 12", ("2026-12-02 11:00", 10), 3, msg_over(2)),
            ("다른 시각 10 + 2 = 12", ("2026-12-02 11:00", 10), 2, DONE),
            ("다른 시각 10 + 10 > 12", ("2026-12-02 11:00", 10), 10, msg_over(2)),
            ("다른 날의 예약은 세지 않음", ("2026-12-03 11:00", 10), 10, DONE),
            ("그날 08:00 예약도 더함", ("2026-12-02 08:00", 10), 3, msg_over(2)),
            ("다음 날 08:00 예약은 세지 않음", ("2026-12-03 08:00", 10), 10, DONE),
        ]
        for what, (when, reserved), quantity, expected in rows:
            with self.subTest(what):
                Reservation.objects.all().delete()  # Given
                self.add_reserved(when, reserved)
                shown = reserve(self.client, self.store, "walnut-campagne", quantity, "2026-12-02", "12:00")["message"]  # When
                self.assertEqual(shown.split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": 1 + (expected == DONE), "notifications": int(expected == DONE)})

"""문제 3 회귀 테스트 — 고치기 전후에 모두 통과해야 한다. 기준: harness/CONTRACT-3.md 「지킬 기능」.

맞는 결과는 업무 규칙(docs/rules-3.md)으로 정하고, 화면 안내 · 저장된 예약과 알림 수 · 「예약 현황」 표 글자로 확인한다.
지금 시각은 2026-12-01(화) 14:00(서울)으로 고정한다. 픽업 날짜는 화~토요일로 잡는다(11-30은 7일 범위 판단이 먼저 걸리는 「어제」).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
DONE = "예약 완료"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."


def msg_over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        category = make_category("식빵", "bread")
        self.walnut = make_product("호두 깜빠뉴", category, slug="walnut-campagne")
        self.plain = make_product("우유 식빵", category, slug="plain-loaf")  # 한도를 따로 정하지 않은 상품(20개)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def add_reserved(self, when, quantity, store=None, product=None):
        """먼저 저장돼 있던 예약(화면을 거치지 않아 알림은 없다)."""
        Reservation.objects.create(store=store or self.store, product=product or self.walnut, quantity=quantity,
                                   pickup_at=at(when), created_at=at(NOW))

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    @frozen_now(NOW)
    def test_ok_saves_reservation_and_notification(self):
        for date, time, quantity in [("2026-12-02", "11:00", 2)]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(date=date, time=time, quantity=quantity):
                Reservation.objects.all().delete()  # Given
                shown = reserve(self.client, self.store, "walnut-campagne", quantity, date, time)["message"]  # When
                self.assertRegex(shown, r"^예약 완료: 확인 번호 P\d{5}$")  # Then
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    @frozen_now(NOW)
    def test_rp2_opening_hours(self):
        rows = [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS), ("19:45", MSG_HOURS)]
        for time, expected in rows:
            with self.subTest(time=time):
                Reservation.objects.all().delete()  # Given
                shown = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-02", time)["message"]  # When
                self.assertEqual(shown.split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": int(expected == DONE), "notifications": int(expected == DONE)})

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    @frozen_now(NOW)
    def test_rp3_two_hours_ahead(self):
        for time, expected in [("16:00", DONE), ("15:59", MSG_LEAD), ("15:30", MSG_LEAD)]:
            with self.subTest(time=time):
                Reservation.objects.all().delete()  # Given
                shown = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-01", time)["message"]  # When
                self.assertEqual(shown.split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": int(expected == DONE), "notifications": int(expected == DONE)})

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    @frozen_now(NOW)
    def test_rp4_within_seven_days(self):
        rows = [("2026-12-08", "11:00", DONE), ("2026-12-09", "11:00", MSG_DAYS),
                ("2026-12-01", "17:00", DONE), ("2026-11-30", "17:00", MSG_DAYS)]
        for date, time, expected in rows:
            with self.subTest(date=date):
                Reservation.objects.all().delete()  # Given
                shown = reserve(self.client, self.store, "walnut-campagne", 2, date, time)["message"]  # When
                self.assertEqual(shown.split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": int(expected == DONE), "notifications": int(expected == DONE)})

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    @frozen_now(NOW)
    def test_rp5_quantity_one_to_ten(self):
        for quantity, expected in [(1, DONE), (10, DONE), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]:
            with self.subTest(quantity=quantity):
                Reservation.objects.all().delete()  # Given
                shown = reserve(self.client, self.store, "walnut-campagne", quantity, "2026-12-02", "11:00")["message"]  # When
                self.assertEqual(shown.split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": int(expected == DONE), "notifications": int(expected == DONE)})

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    @frozen_now(NOW)
    def test_rp6_same_time_daily_limit(self):
        other_store = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=6)
        mine = {}
        rows = [
            # (무엇, 먼저 있던 수량, 그 예약의 매장·상품, 이번 상품, 이번 수량, 정답)
            ("한도를 딱 채움", 10, mine, "walnut-campagne", 2, DONE),
            ("한도를 1개 넘음", 10, mine, "walnut-campagne", 3, msg_over(2)),
            ("남은 수량 없음", 12, mine, "walnut-campagne", 1, msg_over(0)),
            ("한도 행이 없으면 20개까지", 18, {"product": self.plain}, "plain-loaf", 2, DONE),
            ("한도 행이 없으면 21개는 거절", 18, {"product": self.plain}, "plain-loaf", 3, msg_over(2)),
            ("다른 상품은 세지 않음", 12, {"product": self.plain}, "walnut-campagne", 10, DONE),
            ("다른 매장은 세지 않음", 12, {"store": other_store}, "walnut-campagne", 10, DONE),
        ]
        for what, reserved, owner, slug, quantity, expected in rows:
            with self.subTest(what):
                Reservation.objects.all().delete()  # Given
                self.add_reserved("2026-12-02 12:00", reserved, **owner)
                shown = reserve(self.client, self.store, slug, quantity, "2026-12-02", "12:00")["message"]  # When
                self.assertEqual(shown.split(": 확인 번호")[0], expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": 1 + (expected == DONE), "notifications": int(expected == DONE)})

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    @frozen_now(NOW)
    def test_prio_first_violation_only(self):
        rows = [
            # (무엇, 먼저 12개를 저장해 둘 시각, 날짜, 시각, 수량, 정답)
            ("수량 > 날짜 범위", None, "2026-12-09", "11:00", 11, MSG_QUANTITY),
            ("수량 > 날짜 범위 · 영업시간", None, "2026-12-09", "19:45", 0, MSG_QUANTITY),
            ("날짜 범위 > 영업시간", None, "2026-12-09", "19:45", 2, MSG_DAYS),
            ("영업시간 > 2시간", None, "2026-12-01", "07:00", 2, MSG_HOURS),
            ("영업시간 > 한도", "2026-12-02 19:45", "2026-12-02", "19:45", 2, MSG_HOURS),
            ("2시간 > 한도", "2026-12-01 15:00", "2026-12-01", "15:00", 2, MSG_LEAD),
        ]
        for what, full_at, date, time, quantity, expected in rows:
            with self.subTest(what):
                Reservation.objects.all().delete()  # Given
                if full_at:
                    self.add_reserved(full_at, 12)
                shown = reserve(self.client, self.store, "walnut-campagne", quantity, date, time)["message"]  # When
                self.assertEqual(shown, expected)  # Then
                self.assertEqual(saved_counts(), {"reservations": 1 if full_at else 0, "notifications": 0})

    # 기능: 「예약 현황」 표는 받은 예약만 날짜 · 매장 · 상품별로 더해 보여 준다 (C3) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    @frozen_now(NOW)
    def test_c3_status_table(self):
        store = "본점 (08:00~20:00, 월요일 휴무)"

        def line(date, total, state="정상", product="호두 깜빠뉴", limit="12개"):
            return [date, store, product, total, limit, state]

        rows = [
            # (무엇, 먼저 저장된 예약, 화면에서 보낸 예약 (날짜, 시각, 수량), 표에 보여야 하는 줄)
            ("예약이 없으면 빈 표", [], [], []),
            ("거절한 예약은 쌓이지 않음", [], [("2026-12-02", "11:00", 11)], []),
            ("같은 날은 시각이 달라도 한 줄", [], [("2026-12-02", "08:00", 2), ("2026-12-02", "11:00", 3)],
             [line("12-02(수)", "5개")]),
            ("다른 날은 다른 줄", [], [("2026-12-02", "11:00", 2), ("2026-12-03", "11:00", 3)],
             [line("12-02(수)", "2개"), line("12-03(목)", "3개")]),
            ("합계가 한도와 같으면 정상", [], [("2026-12-02", "11:00", 10), ("2026-12-02", "11:00", 2)],
             [line("12-02(수)", "12개")]),
            ("합계가 한도를 1개 넘으면 한도 초과", [("2026-12-02 11:00", 13, None)], [],
             [line("12-02(수)", "13개", "한도 초과")]),
            ("상품이 다르면 다른 줄", [("2026-12-02 11:00", 4, None), ("2026-12-02 12:00", 5, self.plain)], [],
             [line("12-02(수)", "4개"), line("12-02(수)", "5개", product="우유 식빵", limit="20개")]),
        ]
        for what, reserved, requests, expected in rows:
            with self.subTest(what):
                Reservation.objects.all().delete()  # Given
                for when, quantity, product in reserved:
                    self.add_reserved(when, quantity, product=product)
                for date, time, quantity in requests:
                    reserve(self.client, self.store, "walnut-campagne", quantity, date, time)
                html = self.client.get("/reservations/new/").content.decode("utf-8")  # When
                table = re.search(r'<table[^>]*id="reservation-status">(.*?)</table>', html, re.S).group(1)
                seen = [[re.sub(r"<[^>]+>", "", cell).strip() for cell in re.findall(r"<td[^>]*data-col=[^>]*>(.*?)</td>", tr, re.S)]
                        for tr in re.findall(r"<tr>(.*?)</tr>", table, re.S)]
                self.assertEqual([cells for cells in seen if cells], expected)  # Then

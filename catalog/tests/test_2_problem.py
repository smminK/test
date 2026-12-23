"""문제 2 재현 테스트 — 고치기 전에는 실패가 정상이고, 고친 뒤 통과한다. 기준: harness/CONTRACT-2.md 「재현 테스트」."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def walnut(self):
        return make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail(self):
        product = self.walnut()  # Given
        seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When
        self.assertEqual((seen["detail"], seen["cart_unit"]), ("3,910원", "3,910원"))  # Then
        self.assertEqual((seen["cart_total"], seen["order_total"]), ("7,820원", "7,820원"))

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    @override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15})
    def test_g1_screens_follow_rate_setting(self):
        product = self.walnut()  # Given
        report = follow_report(screen_prices(self.client, product.slug, quantity=2, tier="gold"))  # When
        self.assertEqual({name: value for name, (ok, value) in report.items() if not ok}, {})  # Then

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_in_one_place(self):
        # Given: 지금 앱 코드
        found = source_report()  # When
        self.assertEqual((len(found["setting_reads"]), found["literals"]), (1, []), found)  # Then

"""문제 2 회귀 테스트 — 고치기 전후에 모두 통과해야 한다. 기준: harness/CONTRACT-2.md 「지킬 기능」.

맞는 값은 업무 규칙(docs/rules-2.md)으로 정하고, 화면에 보이는 글자와 저장된 수로 확인한다.
골드 등급의 장바구니 단가는 이번에 고칠 문제라 재현 테스트(C1)가 맡는다.
"""

import re

from django.test import TestCase

from catalog.models import Order
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import read_rows
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class MemberPriceFeatureTest(TestCase):
    def page(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.content.decode("utf-8")

    def order(self, items):
        """장바구니를 비우고 [(상품, 수량)]을 담아 주문한 뒤 (장바구니 화면, 주문 완료 화면)."""
        self.client.post("/cart/clear/")
        for product, quantity in items:
            self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
        cart = self.page("/cart/")
        return cart, self.client.post("/order/", follow=True).content.decode("utf-8")

    def every_screen(self, product):
        """머리글이 있는 모든 화면 {화면 이름: HTML}. 상품 1개를 담아 주문까지 간다."""
        screens = {name: self.page(url) for name, url in [
            ("홈", "/"), ("목록", "/products/"), ("상세", f"/products/{product.slug}/"), ("픽업 예약", "/reservations/new/")]}
        screens["장바구니"], screens["주문 완료"] = self.order([(product, 1)])
        return screens

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price(self):
        category = make_category(slug="bread")  # Given
        walnut = make_product("호두 깜빠뉴", category, price=4350)
        odd = make_product("끝자리 빵", category, price=2995)
        cases = [  # 정답 데이터셋 한 줄 = 한 행: (상품, 등급, 수량, 단가, 줄 금액)
            (walnut, "basic", 2, "4,350원", "8,700원"),
            (walnut, "gold", 2, "3,910원", "7,820원"),
            (odd, "basic", 3, "2,995원", "8,985원"),
        ]
        for product, tier, quantity, unit, line in cases:
            with self.subTest(product=product.name, tier=tier):
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)  # When
                self.assertEqual((seen["list"], seen["detail"], seen["order_unit"], seen["order_total"]),  # Then
                                 (unit, unit, unit, line))
                if tier == "basic":
                    self.assertEqual((seen["cart_unit"], seen["cart_line"], seen["cart_total"], seen["banner"]),
                                     (unit, line, line, ""))

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_is_floored(self):
        for price, expected in [(4350, "3,910원"), (5000, "4,500원")]:  # 정답 데이터셋 한 줄 = 한 행
            with self.subTest(price=price):
                product = make_product(f"빵 {price}", make_category(slug=f"c{price}"), price=price)  # Given
                seen = screen_prices(self.client, product.slug, tier="gold")  # When
                self.assertEqual((seen["list"], seen["detail"], seen["order_unit"]), (expected,) * 3)  # Then

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_and_total(self):
        category = make_category(slug="bread")  # Given
        walnut = make_product("호두 깜빠뉴", category, price=4350)
        round_bread = make_product("오천원 빵", category, price=5000)
        small = make_product("작은 빵", category, price=2990)
        cases = [  # (담는 것, 줄 금액, 합계, 장바구니도 보는가)
            ([(walnut, 2)], ["7,820원"], "7,820원", False),
            ([(walnut, 2), (round_bread, 1)], ["7,820원", "4,500원"], "12,320원", False),
            # 더한 행: 골드 장바구니 금액이 지금도 규칙과 같은 정가로 장바구니의 곱셈 · 덧셈을 지킨다
            ([(round_bread, 2), (small, 1)], ["9,000원", "2,690원"], "11,690원", True),
        ]
        set_tier(self.client, "gold")
        for items, lines, total, check_cart in cases:
            with self.subTest(items=[(product.name, quantity) for product, quantity in items]):
                cart, done = self.order(items)  # When
                self.assertEqual([row["line_total"] for row in _rows(done, "data-line")], lines)  # Then
                self.assertEqual(_text(done, "order-total"), total)
                if check_cart:
                    self.assertEqual([row["line_total"] for row in _rows(cart, "data-line")], lines)
                    self.assertEqual(_text(cart, "cart-total"), total)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        product = make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350)  # Given
        for tier, banner in [("gold", "골드 회원 10% 할인"), ("basic", "")]:  # 정답 한 줄 + 더한 일반 행
            with self.subTest(tier=tier):
                set_tier(self.client, tier)
                screens = self.every_screen(product)  # When
                seen = {name: _text(html, "member-banner") for name, html in screens.items()}
                self.assertEqual(seen, dict.fromkeys(screens, banner))  # Then

    # 기능: 상품 목록 화면이 열리고 판매 상품이 보인다 (C2) · F-COMMON-001 · T-COMMON-001-FUNC-001
    def test_c2_product_list_opens(self):
        make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350)  # Given
        for tier in ["basic", "gold"]:
            with self.subTest(tier=tier):
                set_tier(self.client, tier)
                html = self.page("/products/")  # When
                self.assertEqual([row["name"] for row in read_rows(html)], ["호두 깜빠뉴"])  # Then

    # 기능: 상품 상세에 재료 · 영업 매장 재고 · 리뷰 · 별점이 보인다 (C3) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_c3_detail_information(self):
        category = make_category(slug="bread")  # Given
        full =make_product("호두 깜빠뉴", category, ingredients=["밀가루", "달걀"],
                            stocks=[(make_store("본점"), 3), (make_store("휴업점", is_open=False), 7)],
                            reviews=[4, 5, (1, True)])
        empty = make_product("빈 빵", category)
        cases = [
            (full, ["재료: 달걀, 밀가루", "본점: 3개", "4.5 (2)", "★4", "★5"], ["휴업점", "★1"]),
            (empty, ["등록된 재료 없음", "품절", "리뷰 없음"], ["★"]),
        ]
        for product, shown, hidden in cases:
            with self.subTest(product=product.name):
                html = self.page(f"/products/{product.slug}/")  # When
                for text in shown:
                    self.assertIn(text, html)  # Then
                for text in hidden:
                    self.assertNotIn(text, html)

    # 기능: 목록 · 장바구니의 상품명을 누르면 그 상품 상세로 간다 (C4) · F-COMMON-003 · T-COMMON-003-FUNC-001
    def test_c4_name_links_to_detail(self):
        product = make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350)  # Given
        self.client.post(f"/cart/add/{product.slug}/", {"quantity": 1})
        for screen, url in [("목록", "/products/"), ("장바구니", "/cart/")]:
            with self.subTest(screen=screen):
                html = self.page(url)
                row = (read_rows(html) if screen == "목록" else _rows(html, "data-line"))[0]
                detail = self.page(row["href"])  # When
                self.assertEqual(_text(detail, "product-name"), "호두 깜빠뉴")  # Then

    # 기능: 장바구니는 담은 수량을 보여 주고, 비우면 빈 장바구니 안내가 보인다 (C5) · F-COMMON-004 · T-COMMON-004-FUNC-001
    def test_c5_cart_add_and_clear(self):
        product = make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350)  # Given
        add =f"/cart/add/{product.slug}/"
        empty = "장바구니가 비어 있습니다."
        cases = [  # 차례로 이어지는 동작: (동작, 주소, 보낼 값, 수량 칸, 안내)
            ("처음", None, None, [], empty),
            ("2개 담기", add, {"quantity": 2}, ["2"], ""),
            ("1개 더", add, {"quantity": 1}, ["3"], ""),
            ("비우기", "/cart/clear/", {}, [], empty),
        ]
        for action, url, data, quantities, message in cases:
            with self.subTest(action=action):
                html = self.client.post(url, data, follow=True).content.decode("utf-8") if url else self.page("/cart/")  # When
                self.assertEqual([row["quantity"] for row in _rows(html, "data-line")], quantities)  # Then
                self.assertEqual(_text(html, "cart-empty"), message)

    # 기능: 주문하면 장바구니가 비고, 빈 장바구니는 주문되지 않는다 (C6) · F-COMMON-005 · T-COMMON-005-FUNC-001
    def test_c6_order_empties_cart(self):
        product = make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350)  # Given
        for quantity, orders in [(0, 0), (2, 1)]:  # (담은 수량, 저장된 주문 수)
            with self.subTest(quantity=quantity):
                if quantity:
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                after = self.client.post("/order/", follow=True).content.decode("utf-8")  # When
                self.assertEqual(Order.objects.count(), orders)  # Then
                self.assertEqual(_text(after, "nav-cart"), "장바구니 (0)")
                self.assertEqual(_text(self.page("/cart/"), "cart-empty"), "장바구니가 비어 있습니다.")

    # 기능: 모든 화면 머리글에 고른 회원 등급과 장바구니 수가 보인다 (C7) · F-COMMON-006 · T-COMMON-006-FUNC-001
    def test_c7_header_tier_and_cart_count(self):
        product = make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350)  # Given
        for tier, label in [("basic", "일반"), ("gold", "골드")]:
            with self.subTest(tier=tier):
                set_tier(self.client, tier)
                screens = self.every_screen(product)  # When
                chosen = {name: re.findall(r"<option[^>]*selected[^>]*>([^<]*)<", html.split('id="tier-select"')[1].split("</select>")[0])
                          for name, html in screens.items()}
                self.assertEqual(chosen, dict.fromkeys(screens, [label]))  # Then
                # 주문 전에 연 화면은 앞 행이 주문까지 마쳐 0개, 장바구니는 1개, 주문 완료는 다시 0개
                counts = {name: _text(html, "nav-cart") for name, html in screens.items()}
                self.assertEqual(counts, {**dict.fromkeys(screens, "장바구니 (0)"), "장바구니": "장바구니 (1)"})

    # 기능: 회원가 칸과 회원 등급 이름은 등급에 맞게 보인다 (C8) · F-COMMON-007 · T-COMMON-007-FUNC-001
    def test_c8_member_price_shown_by_tier(self):
        product = make_product("호두 깜빠뉴", make_category(slug="bread"), price=4350)  # Given
        self.client.post(f"/cart/add/{product.slug}/", {"quantity": 1})
        for tier, label, shown in [("basic", "일반", False), ("gold", "골드", True)]:
            with self.subTest(tier=tier):
                set_tier(self.client, tier)
                listing, detail, cart = (self.page(url) for url in ["/products/", f"/products/{product.slug}/", "/cart/"])  # When
                self.assertEqual((f"{label} 회원가</th>" in listing, f"{label} 회원가 <strong" in detail), (shown, shown))  # Then
                self.assertEqual(("member_price" in read_rows(listing)[0], bool(_text(detail, "member-price"))), (shown, shown))
                self.assertIn(f"({label} 회원)", cart)

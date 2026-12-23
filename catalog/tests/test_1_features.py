"""문제 1 회귀 테스트 — 고치기 전후에 모두 통과해야 한다. 기준: harness/CONTRACT-1.md 「지킬 기능」.

맞는 값은 업무 규칙(docs/rules-1.md)으로 정하고, 화면에 보이는 글자로 확인한다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


class ProductListFeatureTest(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return read_rows(response.content)

    def cell(self, column):
        """{상품명: 그 칸의 글자}"""
        return {name: row[column] for name, row in by_name(self.rows()).items()}

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = re.search(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", html, re.S)
        self.assertIsNotNone(found, f"{product.name}: 상세 화면에 리뷰 평균이 없다")
        return " ".join(found.group(1).split())

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        cake = make_category("케이크", "cake")
        for i in range(1, 6):
            make_product(f"판매 {i}", cake)
        make_product("중지 상품", cake, is_active=False)
        self.assertEqual(names(self.rows()), ["판매 1", "판매 2", "판매 3", "판매 4", "판매 5"])

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        cake = make_category("케이크", "cake", display_order=1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("밤 식빵", bread)
        make_product("녹차 롤", cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "밤 식빵", "우유 식빵"])

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_and_four_ingredients(self):
        cake = make_category()
        make_product("셋", cake, ingredients=["밀가루", "버터", "달걀"])
        make_product("넷", cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        self.assertEqual(self.cell("ingredients"), {"셋": "달걀, 밀가루, 버터", "넷": "달걀, 밀가루, 버터 외 1개"})

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_sorted_not_insert_order(self):
        cake = make_category()
        # 먼저 만든 재료일수록 가나다순 뒤에 오게 넣는다
        make_product("다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("둘", cake, ingredients=["우유", "소금"])
        self.assertEqual(self.cell("ingredients"), {"다섯": "달걀, 밀가루, 버터 외 2개", "둘": "소금, 우유"})

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_and_one(self):
        cake = make_category()
        store = make_store("본점")
        make_product("영", cake, stocks=[(store, 0)])
        make_product("하나", cake, stocks=[(store, 1)])
        make_product("재고 행 없음", cake)
        self.assertEqual(self.cell("stock"), {"영": "품절", "하나": "1개", "재고 행 없음": "품절"})

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_excluded(self):
        cake = make_category()
        main, gangnam = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        # 리뷰를 여러 개 두어, 재고와 리뷰를 함께 JOIN해 합계가 부풀려지는 실수도 드러나게 한다
        make_product("합산", cake, stocks=[(main, 3), (gangnam, 4), (closed, 10)], reviews=[4, 5, 3])
        make_product("휴업만", cake, stocks=[(closed, 5)])
        self.assertEqual(self.cell("stock"), {"합산": "7개", "휴업만": "품절"})

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_excluded_and_half_up(self):
        cake = make_category()
        make_product("반올림", cake, reviews=[4, 4, 5, 4, (1, True)])  # 17/4 = 4.25
        make_product("내림", cake, reviews=[4] * 13 + [5] * 4)  # 72/17 = 4.235...
        self.assertEqual(self.cell("rating"), {"반올림": "4.3 (4)", "내림": "4.2 (17)"})

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_zero_and_one_review(self):
        cake = make_category()
        make_product("없음", cake)
        make_product("하나", cake, reviews=[5])
        self.assertEqual(self.cell("rating"), {"없음": "리뷰 없음", "하나": "5.0 (1)"})

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_only_hidden_reviews(self):
        cake = make_category()
        make_product("숨김만", cake, reviews=[(1, True), (5, True)])
        self.assertEqual(self.cell("rating"), {"숨김만": "리뷰 없음"})

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category()
        make_product("녹차 롤", cake, slug="cake-001")
        make_product("호두 롤", cake, slug="cake-002")
        rows = by_name(self.rows())
        self.assertEqual({n: r["href"] for n, r in rows.items()},
                         {"녹차 롤": "/products/cake-001/", "호두 롤": "/products/cake-002/"})
        for name, row in rows.items():
            self.assertContains(self.client.get(row["href"]), f'<h1 id="product-name">{name}</h1>', html=True)

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_visible(self):
        cake = make_category()
        main, gangnam = make_store("본점"), make_store("강남점")
        changed = make_product("변경", cake, stocks=[(main, 3), (gangnam, 4)])
        restocked = make_product("입고", cake, stocks=[(main, 0)])
        self.assertEqual(self.cell("stock"), {"변경": "7개", "입고": "품절"})
        Stock.objects.filter(product=changed, store=main).update(quantity=8)
        Stock.objects.filter(product=restocked, store=main).update(quantity=1)
        self.assertEqual(self.cell("stock"), {"변경": "12개", "입고": "1개"})

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_visible(self):
        product = make_product("리뷰", make_category())
        self.assertEqual(self.cell("rating"), {"리뷰": "리뷰 없음"})
        review = Review.objects.create(product=product, rating=5)
        self.assertEqual(self.cell("rating"), {"리뷰": "5.0 (1)"})
        Review.objects.filter(pk=review.pk).update(is_hidden=True)
        self.assertEqual(self.cell("rating"), {"리뷰": "리뷰 없음"})

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_c1_detail_rating_matches_list(self):
        cake = make_category()
        cases = [
            (make_product("반올림", cake, reviews=[4, 4, 5, 4, (1, True)]), "4.3 (4)"),
            (make_product("없음", cake), "리뷰 없음"),
            (make_product("하나", cake, reviews=[5]), "5.0 (1)"),
        ]
        listed = self.cell("rating")
        for product, expected in cases:
            with self.subTest(product=product.name):
                self.assertEqual(self.detail_rating(product), expected)
                self.assertEqual(listed[product.name], expected)

    # 목록의 종류 칸에 그 상품의 종류 이름이 보인다
    def test_c2_category_column(self):
        make_product("녹차 롤", make_category("케이크", "cake", display_order=1))
        make_product("우유 식빵", make_category("식빵", "bread", display_order=2))
        self.assertEqual(self.cell("category"), {"녹차 롤": "케이크", "우유 식빵": "식빵"})

    # 종류를 고르면 그 종류만 보이고, 상품 수(N개)가 나온다
    def test_c3_category_filter_and_count(self):
        cake = make_category("케이크", "cake", display_order=1)
        bread = make_category("식빵", "bread", display_order=2)
        make_product("녹차 롤", cake)
        make_product("호두 롤", cake)
        make_product("중지 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        for url, expected in [("/products/?category=cake", ["녹차 롤", "호두 롤"]),
                              ("/products/?category=bread", ["우유 식빵"]),
                              ("/products/", ["녹차 롤", "호두 롤", "우유 식빵"])]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(names(read_rows(response.content)), expected)
                self.assertContains(response, f'<span class="muted" id="row-count">{len(expected)}개</span>', html=True)

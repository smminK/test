# 기능 · 코드 · 테스트 매핑

- 읽는 법: 고친 파일(`git status --short -uall`)을 「코드」 칸에서 찾아, 그 행의 테스트를 먼저 돌린다.
- 고친 파일이 여기 없거나 「공용」이면 테스트를 전부 돌린다. 어느 쪽이든 끝에는 `check.py all`을 돌린다.
- `test_N_ids.py`가 이 표의 ID 형식 · 중복 · 테스트와의 어긋남을 검사한다. 테스트 칸의 꼴(`테스트 ID → 파일:테스트 이름`, 여러 개면 `<br>`)을 지킨다.
- 「검증 기준 번호」는 그 문제의 `harness/CONTRACT-N.md` 번호다. 문제 2의 코드 칸은 수정한 실제 코드 기준이고, 문제 3의 코드 칸은 원인 분석 추천안 기준이다(수정 뒤 실제 코드에 맞춰 고친다).

## 기능 표

| 기능 ID | 기능 | 코드 (파일:함수) | 테스트 (ID → 파일:이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → `catalog/tests/test_1_features.py:test_r1_only_active_products` | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → `catalog/tests/test_1_features.py:test_r2_category_order_then_name` | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html`<br>`catalog/models.py:Product.ingredient_names` · `list_prefetches` · `_sorted_ingredients` | T-CATALOG-003-FUNC-001 → `catalog/tests/test_1_features.py:test_r3_three_and_four_ingredients`<br>T-CATALOG-003-FUNC-002 → `catalog/tests/test_1_features.py:test_r3_sorted_not_insert_order` | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html`<br>`catalog/models.py:Product.stock_total` · `list_prefetches` · `_open_stocks` | T-CATALOG-004-FUNC-001 → `catalog/tests/test_1_features.py:test_r4_zero_and_one`<br>T-CATALOG-004-FUNC-002 → `catalog/tests/test_1_features.py:test_r4_closed_store_excluded` | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html`<br>`catalog/models.py:Product.rating_summary` · `list_prefetches` · `_visible_reviews` | T-CATALOG-005-FUNC-001 → `catalog/tests/test_1_features.py:test_r5_hidden_excluded_and_half_up`<br>T-CATALOG-005-FUNC-002 → `catalog/tests/test_1_features.py:test_r5_zero_and_one_review`<br>T-CATALOG-005-FUNC-003 → `catalog/tests/test_1_features.py:test_r5_only_hidden_reviews` | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html`<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/product_detail.html` | T-CATALOG-006-FUNC-001 → `catalog/tests/test_1_features.py:test_r6_name_links_to_detail` | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html`<br>`catalog/models.py:Product.stock_total` · `rating_summary` · `list_prefetches` · `_open_stocks` · `_visible_reviews` | T-CATALOG-007-FUNC-001 → `catalog/tests/test_1_features.py:test_r7_stock_change_visible`<br>T-CATALOG-007-FUNC-002 → `catalog/tests/test_1_features.py:test_r7_review_change_visible` | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/models.py:Product.rating_summary` · `list_prefetches` · `_visible_reviews`<br>`catalog/views.py:product_list`<br>`catalog/shop_views.py:product_detail`<br>`templates/catalog/product_list.html`<br>`templates/catalog/product_detail.html` | T-CATALOG-008-FUNC-001 → `catalog/tests/test_1_features.py:test_c1_detail_rating_matches_list` | C1 |
| F-CATALOG-009 | 목록의 종류 칸에 그 상품의 종류 이름이 보인다 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-009-FUNC-001 → `catalog/tests/test_1_features.py:test_c2_category_column` | C2 |
| F-CATALOG-010 | 종류를 고르면 그 종류만 보이고, 상품 수(N개)가 나온다 | `catalog/views.py:product_list` · `category_nav`<br>`templates/catalog/product_list.html` | T-CATALOG-010-FUNC-001 → `catalog/tests/test_1_features.py:test_c3_category_filter_and_count` | C3 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `category_nav`<br>`templates/catalog/product_list.html`<br>`catalog/models.py:Product.list_prefetches` · `ingredient_names` · `stock_total` · `rating_summary` · `_sorted_ingredients` · `_open_stocks` · `_visible_reviews` | T-CATALOG-011-REG-001 → `catalog/tests/test_1_problem.py:test_g1_query_count_independent_of_products` | G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/pricing.py:member_price` 「공용」<br>`catalog/templatetags/member.py:member_price`<br>`catalog/shop_views.py:product_detail` · `cart_view` · `order_create`<br>`templates/catalog/product_list.html`<br>`templates/catalog/product_detail.html`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-001-FUNC-001 → `catalog/tests/test_2_features.py:test_p1_basic_sees_list_price` | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/pricing.py:member_price` · `discount_rate` 「공용」<br>`catalog/templatetags/member.py:member_price`<br>`catalog/shop_views.py:product_detail` · `cart_view` · `order_create`<br>`templates/catalog/product_list.html`<br>`templates/catalog/product_detail.html`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-002-FUNC-001 → `catalog/tests/test_2_features.py:test_p2_gold_price_is_floored` | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `order_create`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → `catalog/tests/test_2_features.py:test_p3_line_amount_and_total` | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `catalog/pricing.py:discount_rate` 「공용」<br>`catalog/context_processors.py:member` 「공용」<br>`templates/partials/header_extra.html` 「공용」 | T-PRICING-004-FUNC-001 → `catalog/tests/test_2_features.py:test_p4_banner_shows_applied_rate` | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/pricing.py:member_price` 「공용」<br>`catalog/shop_views.py:product_detail` · `cart_view` · `order_create`<br>`templates/catalog/product_detail.html`<br>`templates/catalog/cart.html` | T-PRICING-005-REG-001 → `catalog/tests/test_2_problem.py:test_c1_cart_unit_matches_detail` | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/pricing.py:member_price` · `discount_rate` 「공용」<br>`catalog/templatetags/member.py:member_price`<br>`catalog/shop_views.py:product_detail` · `cart_view` · `order_create`<br>`catalog/context_processors.py:member` 「공용」<br>`templates/partials/header_extra.html` 「공용」<br>`templates/catalog/product_list.html`<br>`templates/catalog/product_detail.html`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-006-REG-001 → `catalog/tests/test_2_problem.py:test_g1_screens_follow_rate_setting` | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/pricing.py:discount_rate` 「공용」<br>`catalog/templatetags/member.py:member_price`<br>`catalog/shop_views.py:product_detail` · `cart_view` · `order_create`<br>`catalog/context_processors.py:member` 「공용」<br>`templates/partials/header_extra.html` 「공용」 | T-PRICING-007-REG-001 → `catalog/tests/test_2_problem.py:test_g2_rate_read_in_one_place` | G2 |
| F-COMMON-001 | 상품 목록 화면이 열리고 판매 상품이 보인다 | `catalog/views.py:product_list` · `category_nav`<br>`catalog/pricing.py:member_price` 「공용」<br>`catalog/templatetags/member.py:member_price`<br>`templates/catalog/product_list.html` | T-COMMON-001-FUNC-001 → `catalog/tests/test_2_features.py:test_c2_product_list_opens` | C2 |
| F-COMMON-002 | 상품 상세에 재료 · 영업 매장 재고 · 리뷰 · 별점이 보인다 | `catalog/shop_views.py:product_detail`<br>`templates/catalog/product_detail.html`<br>`catalog/models.py:Product.rating_summary` | T-COMMON-002-FUNC-001 → `catalog/tests/test_2_features.py:test_c3_detail_information` | C3 |
| F-COMMON-003 | 목록 · 장바구니의 상품명을 누르면 그 상품 상세로 간다 | `catalog/views.py:product_list`<br>`catalog/shop_views.py:product_detail` · `cart_view`<br>`templates/catalog/product_list.html`<br>`templates/catalog/cart.html`<br>`templates/catalog/product_detail.html` | T-COMMON-003-FUNC-001 → `catalog/tests/test_2_features.py:test_c4_name_links_to_detail` | C4 |
| F-COMMON-004 | 장바구니는 담은 수량을 보여 주고, 비우면 빈 장바구니 안내가 보인다 | `catalog/shop_views.py:cart_add` · `cart_clear` · `cart_view`<br>`templates/catalog/cart.html` | T-COMMON-004-FUNC-001 → `catalog/tests/test_2_features.py:test_c5_cart_add_and_clear` | C5 |
| F-COMMON-005 | 주문하면 장바구니가 비고, 빈 장바구니는 주문되지 않는다 | `catalog/shop_views.py:order_create`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html`<br>`templates/partials/nav_extra.html` 「공용」 | T-COMMON-005-FUNC-001 → `catalog/tests/test_2_features.py:test_c6_order_empties_cart` | C6 |
| F-COMMON-006 | 모든 화면 머리글에 고른 회원 등급과 장바구니 수가 보인다 | `catalog/shop_views.py:set_tier`<br>`catalog/context_processors.py:member` 「공용」<br>`templates/partials/header_extra.html` 「공용」<br>`templates/partials/nav_extra.html` 「공용」<br>`templates/base.html` 「공용」 | T-COMMON-006-FUNC-001 → `catalog/tests/test_2_features.py:test_c7_header_tier_and_cart_count` | C7 |
| F-COMMON-007 | 회원가 칸과 회원 등급 이름은 등급에 맞게 보인다 | `catalog/context_processors.py:member` 「공용」<br>`catalog/pricing.py:member_price` 「공용」<br>`catalog/shop_views.py:product_detail`<br>`catalog/templatetags/member.py:member_price`<br>`templates/catalog/product_list.html`<br>`templates/catalog/product_detail.html`<br>`templates/catalog/cart.html` | T-COMMON-007-FUNC-001 → `catalog/tests/test_2_features.py:test_c8_member_price_shown_by_tier` | C8 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new`<br>`templates/reservations/done.html` | T-PICKUP-001-FUNC-001 → `reservations/tests/test_3_features.py:test_ok_saves_reservation_and_notification` | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html` | T-PICKUP-002-FUNC-001 → `reservations/tests/test_3_features.py:test_rp2_opening_hours` | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html` | T-PICKUP-003-FUNC-001 → `reservations/tests/test_3_features.py:test_rp3_two_hours_ahead` | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html` | T-PICKUP-004-FUNC-001 → `reservations/tests/test_3_features.py:test_rp4_within_seven_days` | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html` | T-PICKUP-005-FUNC-001 → `reservations/tests/test_3_features.py:test_rp5_quantity_one_to_ten` | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html` | T-PICKUP-006-FUNC-001 → `reservations/tests/test_3_features.py:test_rp6_same_time_daily_limit` | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html` | T-PICKUP-007-FUNC-001 → `reservations/tests/test_3_features.py:test_prio_first_violation_only` | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html`<br>`templates/reservations/done.html` | T-PICKUP-008-REG-001 → `reservations/tests/test_3_problem.py:test_c1_closed_weekday` | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new`<br>`templates/reservations/new.html`<br>`templates/reservations/done.html` | T-PICKUP-009-REG-001 → `reservations/tests/test_3_problem.py:test_c2_daily_limit_across_times` | C2 |
| F-PICKUP-010 | 「예약 현황」 표는 받은 예약만 날짜 · 매장 · 상품별로 더해 보여 준다 | `reservations/views.py:reservation_new`<br>`reservations/status.py:daily_status`<br>`templates/reservations/_status.html` | T-PICKUP-010-FUNC-001 → `reservations/tests/test_3_features.py:test_c3_status_table` | C3 |

## 공용 코드 — 바뀌면 테스트를 전부 돌린다

모든 화면이 실행하는 파일이다. 위 표의 행마다 되풀이하지 않고 여기에만 적는다. 다른 기능 행의 코드로 적을 때도 뒤에 「공용」을 붙인다.

| 파일 | 하는 일 |
|---|---|
| `templates/base.html` 「공용」 | 모든 화면의 틀 · 메뉴 |
| `templates/partials/header_extra.html` 「공용」 | 머리글의 회원 등급 선택 |
| `templates/partials/nav_extra.html` 「공용」 | 장바구니 · 픽업 예약 메뉴 |
| `catalog/context_processors.py` 「공용」 | 모든 화면의 등급 · 장바구니 수 |
| `bakery/settings.py` 「공용」 | 설정 |
| `bakery/urls.py` 「공용」 | 전체 주소 |
| `catalog/urls.py` 「공용」 | 카탈로그 주소(base의 메뉴가 쓴다) |
| `reservations/urls.py` 「공용」 | 예약 주소(base의 메뉴가 쓴다) |
| `bakery/diagnostics.py` 「공용」 | 모든 요청을 지나는 미들웨어 |
| `catalog/pricing.py` 「공용」 | 회원가 · 할인율 계산 |

`catalog/templatetags/member.py`는 상품 목록 화면이 불러 쓴다(`product_list.html:2`). 바뀌면 F-CATALOG 목록 행도 함께 걸리므로 테스트를 전부 돌린다.

`catalog/models.py`는 위 표에 함수 단위로 적었다. 모델 필드를 바꾸면 여러 화면이 쓰므로 「공용」처럼 전부 돌린다.

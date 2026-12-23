# 원인 분석 1 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」과 아래의 파일:줄.

## 1. 요청이 지나가는 길

1. 주소 `/products/` → `catalog/urls.py:9` → `catalog.views.product_list`
2. 뷰 `catalog/views.py:27-40`
   - `:29` 판매 중인 상품을 종류 순서 · 이름 순으로 고르는 조회를 만든다(`select_related` · `prefetch_related` 없음).
   - `:33` 종류를 골랐으면 그 종류를 1번 조회한다.
   - `:37` `category_nav()`(`:9-13`)는 종류별 상품 수까지 한 번에 센다.
3. 템플릿 `templates/catalog/product_list.html`
   - `:5` `products|length`가 상품 조회를 실행한다(결과는 `:17` 반복에서 다시 쓴다).
   - `:20` `product.category.name` · `:23` `product.ingredient_names` · `:24` `product.stock_total` · `:27` `product.rating_summary`(두 번)
4. 모델 `catalog/models.py`
   - `:43` `category`는 외래 키라, 미리 읽지 않으면 상품마다 조회한다.
   - `:52-57` `ingredient_names`: `self.ingredients.order_by("name")` — 조회 1번
   - `:60-63` `stock_total`: `self.stocks.filter(...).aggregate(...)` — 조회 1번
   - `:66-72` `rating_summary`: `self.reviews.filter(...).aggregate(...)` — 부를 때마다 조회 1번(값을 기억하지 않는다)

머리글(`catalog/context_processors.py`)은 서명한 쿠키만 읽어서 조회하지 않는다.

## 2. 원인

목록이 상품 한 줄을 그릴 때마다 조회를 5번 따로 보낸다(N+1 쿼리).

| 상품 1개마다 | 코드 | 조회 수 |
|---|---|---|
| 종류 이름 | `product_list.html:20` → `models.py:43` | 1 |
| 주요 재료 | `product_list.html:23` → `models.py:54` | 1 |
| 재고 합계 | `product_list.html:24` → `models.py:62` | 1 |
| 별점(칸의 색을 정할 때) | `product_list.html:27`의 `{% if %}` → `models.py:68` | 1 |
| 별점(글자를 쓸 때) | `product_list.html:27`의 `{{ }}` → `models.py:68` | 1 |
| 합계 | | **5** |

고정 조회: 상품 목록 1번(`views.py:29`) + 종류 필터 1번(`views.py:37`) = 2번. 종류를 고르면 `views.py:33`이 1번 더해져 3번.

### 계산한 값과 잰 값

| 화면 | 코드로 계산 | 잰 쿼리 수 | 같나 |
|---|---|---|---|
| 케이크 | 20 × 5 + 3 = 103 | 103 | 같다 |
| 식빵·하드빵 | 120 × 5 + 3 = 603 | 603 | 같다 |
| 전체 | 600 × 5 + 2 = 3,002 | 3,002 | 같다 |

쿼리 수는 맞는다. 시간(전체 약 3.4초)이 주로 이 조회들 때문이라는 것은 추측이다 — 구간별 시간은 재지 않았고, 고친 뒤 시간을 다시 재서 확인한다.

## 3. 고칠 방법 두 가지

두 방법 모두 화면 값은 그대로이고, 페이지 나누기나 저장해 두기를 쓰지 않는다(제약 1 · 2).

### 방법 A — 필요한 행을 미리 한꺼번에 읽고, 모델 속성이 그것을 쓴다 (추천)

- `views.py`: `select_related("category")`와 `prefetch_related`(재료는 이름순, 재고는 영업 매장만, 리뷰는 숨김 제외)
- `models.py`: 세 속성이 미리 읽은 행이 있으면 그것으로 계산하고, 없으면 지금처럼 조회한다(상품 상세가 이 길을 탄다). 미리 읽는 조건(`store__is_open=True`, `is_hidden=False`)은 `models.py`에 두어 규칙을 한 곳에 둔다.
- 예상 쿼리 수: 전체 5번(종류 필터 1 · 상품+종류 1 · 재료 1 · 재고 1 · 리뷰 1), 종류 선택 6번

### 방법 B — DB가 합계를 계산해서 상품과 함께 돌려준다

- `views.py`: 재고 합계 · 별점 합 · 리뷰 수를 `annotate` + `Subquery`로 붙이고, 재료만 `prefetch_related`
- `models.py`: 속성이 붙어 온 값이 있으면 그것을 쓴다.
- 예상 쿼리 수: 전체 3번, 종류 선택 4번

### 비교

| 항목 | A | B |
|---|---|---|
| 바꾸는 파일 | 2개(`views.py` · `models.py`) | 2개(`views.py` · `models.py`) |
| 쿼리 수(전체 / 종류) | 5 / 6 | 3 / 4 |
| 검증 기준 G1(8개 이하) | 만족(예상) | 만족(예상) |
| 읽어 오는 양 | 재고 · 리뷰 행을 모두 읽는다(수천 행) | 상품마다 합계만 |
| 코드 | 계산식이 지금과 같다 | 하위 조회 3개를 새로 쓴다. 재고와 리뷰를 한 번에 JOIN하면 합계가 부풀려진다 |

파일 수는 같다. **A를 추천한다** — 반올림(R5)과 「품절」(R4)을 계산하는 코드가 거의 그대로이고, 합계가 부풀려지는 실수가 생길 자리가 없다. B는 상품이나 리뷰가 훨씬 많아져 읽어 오는 양이 문제가 될 때 낫다.

템플릿만 또는 뷰만 고치는 방법은 없다. 세 속성 안의 `order_by` · `filter` · `aggregate`는 미리 읽은 결과를 쓰지 않고 새로 조회하므로 `models.py`를 함께 고쳐야 한다.

## 4. 수정 범위

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/base.html` · `catalog/shop_views.py` · `catalog/urls.py` · `catalog/context_processors.py` · `catalog/templatetags/` · `reservations/` · `bakery/` · seed · `harness/`

## 5. 영향

### 함께 영향받는 화면

- 상품 상세 `/products/<slug>/`: 리뷰 제목 옆 평균 별점이 같은 `rating_summary`를 쓴다(`templates/catalog/product_detail.html:21`).
- `ingredient_names` · `stock_total`은 목록만 쓴다. 상세의 재료 · 매장 재고 · 리뷰 목록은 `shop_views.py:14-28`의 자체 조회라 바뀌지 않는다.
- 홈은 `category_nav()`를 쓰지만 이 함수는 바꾸지 않는다. 장바구니 · 주문 · 예약은 세 속성을 쓰지 않는다.

### 영향을 받는 기능

| 기능 | 검증 기준 번호 |
|---|---|
| 판매 중인 상품만 보인다 | R1 |
| 종류 순서, 같은 종류 안에서는 가나다순 | R2 |
| 주요 재료 3개까지 + 「외 N개」 | R3 |
| 영업 매장 재고 합계, 0이면 「품절」 | R4 |
| 목록의 평균 별점(리뷰 수), 「리뷰 없음」 | R5 |
| 상품명을 누르면 상세로 간다 | R6 |
| 재고 · 리뷰 변경이 다음 요청에 바로 보인다 | R7 |
| 목록의 종류 칸에 그 상품의 종류 이름이 보인다 | 새 기능 |
| 종류를 고르면 그 종류만 보이고, 제목에 상품 수(N개)가 나온다 | 새 기능 |
| 상품 상세의 평균 별점(리뷰 수) | 새 기능 |

## 6. 고칠 때 주의할 점

- 재료를 미리 읽을 때 이름순 정렬을 빠뜨리면 R3가 깨진다.
- 재고를 미리 읽을 때 영업 매장 조건을 빠뜨리면 R4가, 리뷰의 숨김 조건을 빠뜨리면 R5가 깨진다.
- `harness/problems/p1_product_list.py`의 뮤테이션은 `models.py`의 `store__is_open=True` · `ROUND_HALF_UP` · `if len(names) <= 3:` 글자를 찾아 바꾼다. 이 글자가 없어지면 뮤테이션을 넣지 못한다.

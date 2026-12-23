# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

## 사람이 본 것
호두 깜빠뉴(정가 4,350원, `catalog/seeding.py:35`)가 상세에서는 3,910원, 장바구니 단가는 3,920원.

## 요청 주소에서 코드까지
| 화면 | 주소 → 뷰 → 값을 만드는 곳 | 식 | 결과 |
|---|---|---|---|
| 목록 | `/products/` → `catalog/views.py:product_list` → `templates/catalog/product_list.html:22` → `catalog/templatetags/member.py:16-18` | 설정을 읽어 정수 계산 뒤 버림 | 3,910원 |
| 상세 | `/products/<slug>/` (`catalog/urls.py:10`) → `catalog/shop_views.py:14-28` → `product_detail.html:9` | `:17-19` 설정을 읽어 정수 계산 뒤 버림 | 3,910원 |
| 장바구니 | `/cart/` (`urls.py:12`) → `shop_views.py:59-75` → `cart.html:13-20` | `:70` `price * 0.9` 뒤 10원 단위 반올림 | 3,920원 / 7,840원 |
| 주문 | `/order/` (`urls.py:15`) → `shop_views.py:78-101` → `OrderLine` · `Order` → `order_complete.html:12-19` | `:92` `int(price * 0.9) // 10 * 10` | 3,910원 / 7,820원 |
| 배너 | 모든 화면 `base.html:57` → `partials/header_extra.html:11` | 「10%」 글자 | 골드 회원 10% 할인 |

금액 표시 `won`(`catalog/templatetags/bakery_format.py:8-12`)은 쉼표만 붙이고 값을 바꾸지 않는다.

## 원인
- 직접 원인: 장바구니만 반올림한다. 4,350 × 0.9 = 3915.0 → `Decimal.quantize(Decimal("1E1"), ROUND_HALF_UP)` = 3,920. 상세는 4,350 × 90 // 100 = 3,915 → 3,915 − 3,915 % 10 = 3,910. 사람이 본 두 금액이 그대로 나온다. 업무 규칙 P2는 버림이다.
- 배경 원인: 회원가 식이 네 곳(목록 · 상세 · 장바구니 · 주문)에 따로 있고 할인율을 적는 방식도 두 가지(설정 읽기, 숫자 `0.9` 직접 쓰기)다. 배너는 글자다.

## 할인율을 15%로 바꿀 때 고칠 곳 (지금 코드): 4곳
1. `bakery/settings.py:69` 설정 값
2. `catalog/shop_views.py:70` 장바구니의 0.9
3. `catalog/shop_views.py:92` 주문의 0.9
4. `templates/partials/header_extra.html:11` 배너의 10%

- 센 기준: 동작이 달라지도록 값을 고쳐야 하는 줄. 주석(`shop_views.py:69`), 테스트 도구의 설명 글, harness, docs는 뺐다.
- 설정만 바꾸면: 목록 · 상세 3,690원, 장바구니 3,920원, 주문 3,910원, 배너 10% (설정 반영 화면 2/5, `harness/results/2/measure-repro.json`).
- 장바구니는 0.85로만 바꿔도 3,697.5를 반올림해 3,700원이 된다(규칙 3,690원).

## 고칠 방법 비교
| 항목 | 방법 A: `catalog/pricing.py` 신설 (추천) | 방법 B: 기존 `templatetags/member.py:member_price` 재사용 |
|---|---|---|
| 바꾸는 파일 | 5 | 4 |
| 업무 규칙 · 제약 | 지킬 수 있다 | 지킬 수 있다. 설정 읽기 1곳을 지키려면 필터 모듈에 배너용 함수도 둔다 |
| 계산 위치 | 화면 코드 밖 | 템플릿 필터 모듈(뷰 · 컨텍스트 프로세서가 의존) |
| 실수할 자리 | 새 파일, 필터가 공용 함수를 부르게 바꾸기 | 필터 모듈을 뷰에서 가져다 쓰는 의존 방향 |

추천은 A. 파일은 하나 많지만 계산 규칙을 화면 코드 밖 한 곳에 둔다(제약 2).

### A의 모양
- `pricing.discount_rate(tier)`: `settings.MEMBER_DISCOUNT_RATES`를 읽는 유일한 줄.
- `pricing.member_price(price, tier)`: 일반 등급은 정가 그대로, 그 밖에는 `price * (100 - rate) // 100`의 일의 자리를 버린다.
- 상세 · 장바구니 · 주문 · 목록 필터가 `member_price`를 쓴다. 필터 이름은 그대로 둔다.
- 컨텍스트 프로세서가 `discount_rate(tier)`를 넘기고 배너는 `골드 회원 {{ ... }}% 할인`.

### 주의
- 일반 등급(할인율 0)에 버림을 적용하면 일의 자리가 있는 정가가 깎인다(4,355 → 4,350, P1 위반).
- 이미 저장된 주문의 금액(`OrderLine.unit_price`, `catalog/models.py:133`)은 다시 계산하지 않는다. 모델 · 마이그레이션 변경 없음.
- 설정 값은 바꾸지 않는다(제약 3). 테스트에서만 `override_settings`로 덮어쓴다.

## 범위
- 수정 파일: `catalog/pricing.py`(새) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py` · `catalog/models.py` · `catalog/views.py` · `catalog/urls.py` · `templates/catalog/` 화면 템플릿 · `templates/base.html` · `reservations/` · `templates/reservations/` · 테스트 · `harness/` · seed
- 함께 영향받는 화면: 목록(회원가 칸) · 상세 · 장바구니 · 주문 완료. 머리글과 컨텍스트 프로세서는 모든 화면(홈 · 픽업 예약 포함)이 쓴다.
- 영향 요약: 파일 5개를 바꾸면 목록 · 상세 · 장바구니 · 주문의 회원가와 금액, 모든 화면 머리글의 할인 배너가 영향을 받는다.

## 지킬 기능 후보
- 검증 기준 표: P1 ~ P4
- 새 기능(체크리스트에 없음): 주문하면 장바구니가 비고, 빈 장바구니는 주문되지 않는다 / 빈 장바구니 안내와 비우기 / 머리글의 등급 선택과 장바구니 수가 모든 화면에 보인다 / 상세의 재료 · 재고 · 리뷰 · 별점이 그대로 보인다

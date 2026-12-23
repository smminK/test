**결론: 필수 수정은 없습니다. 범위, 기능, 완료 조건을 모두 확인했고 통과했습니다.**

## 확인 결과

| 확인 항목 | 결과 | 근거 |
|---|---|---|
| 범위 | 통과 | `[범위] 통과 — baseline-2 뒤 수정 파일 5개 중 5개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`. `git status`의 그 밖 변경은 `notes/FEATURE_MAP.md`뿐이며, `CLAUDE.md`의 매핑 유지 규칙에 따른 기록입니다. |
| 기능 | 통과 | `[영향 범위] 바꿀 코드 7곳 → 영향을 받는 기능 14개 · 그중 테스트가 없는 기능 0개`<br>`[회귀 테스트] 11개 중 11개 통과`<br>`[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과` |
| 업무 규칙 P1~P3, 제약 2 | 위반 없음 | 일반 등급은 정가를 그대로 돌려줍니다(`catalog/pricing.py:13-14`). 골드는 정수 계산 뒤 10원 미만을 버립니다(`pricing.py:15-16`). 상세, 장바구니, 주문, 목록이 같은 함수를 씁니다(`catalog/shop_views.py:17,63,82`, `catalog/templatetags/member.py:17`). 테스트 데이터에 맞춘 분기나 상수는 없습니다. |
| P4, 제약 1·3 | 위반 없음 | 배너는 설정에서 읽은 값을 씁니다(`templates/partials/header_extra.html:11`, `catalog/context_processors.py:14`). 설정을 읽는 곳은 `pricing.py:8` 한 곳이고, `bakery/settings.py`는 바뀌지 않았습니다. |
| 완료: 다섯 화면의 금액이 P1~P4대로 같음 | 충족 | 장바구니 단가 3,910원, 상세 회원가 3,910원 (before는 장바구니 3,920원) |
| 완료: 설정 한 곳만 바꾸면 다섯 화면이 따라감 | 충족 | `[재현 테스트] 3개 중 3개 통과`. 설정 반영 화면은 2에서 5로, 하드코딩은 3곳에서 0곳으로, 설정 참조는 2곳에서 1곳으로 바뀌었습니다. |
| 다른 문제에 준 영향 (추가 확인) | 영향 없음 | `manage.py test`는 47개 중 8건이 실패했습니다. 모두 `reservations/tests/test_3_problem.py`의 두 테스트(휴무일, 일일 한도)입니다. 아직 고치지 않은 문제 3의 재현 테스트라 실패가 예상됩니다. |

## 지적

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | - | 없음 | - |
| 참고 | `catalog/context_processors.py:14` | 이제 모든 화면에서 `MEMBER_DISCOUNT_RATES[tier]`를 읽습니다. 설정에서 `basic` 키를 빼면 일반 회원의 모든 화면이 `KeyError`가 됩니다. 지금 설정에는 키가 둘 다 있고, 세션 등급도 두 값으로 제한되어 있어 현재는 문제가 없습니다. | 지금은 고칠 것이 없습니다. 설정을 바꿀 때 두 키를 유지하면 됩니다. |

- **실행하지 않은 검사:** `check.py all`은 돌리지 않았습니다.
- **검사가 남긴 파일:** `check.py 2 --label review`가 측정 기록 `C:\Users\soomin\Desktop\교육\AI_Agent_코딩_현대화_실전\lab\module\app\harness\results\2\measure-review.json`을 남겼습니다. 그 밖에 제가 고치거나 커밋한 것은 없습니다.

## 두 번째 리뷰 (requesting-code-review, `baseline-2..fixed-2`)

**결론: 필수 수정 없음 — `baseline-2..fixed-2`는 요청서 2의 완료 조건, P1~P4, 제약 1~4를 충족합니다(Ready to merge: Yes).**

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | - | 없음 | - |
| 참고 | `notes/FEATURE_MAP.md:31-35` (fixed-2 기준) | `product_detail` · `cart_view` · `order_create` · 컨텍스트 프로세서가 이제 `catalog/pricing.py`를 실행합니다. 그런데 F-COMMON-002~006 행의 「코드」 칸에는 이 파일이 없습니다(001 · 007 행에는 추가됨). `pricing.py`가 「공용」이라 선별 실행에는 영향이 없고, 기록만 부정확합니다. | 해당 행에 `catalog/pricing.py`를 추가합니다. 002~005는 `member_price`, 006은 `discount_rate`입니다. |
| 참고 | `catalog/context_processors.py:14`, `catalog/pricing.py:8` | 모든 화면에서 `MEMBER_DISCOUNT_RATES[tier]`를 읽습니다. 설정에서 `basic` 키를 빼면 일반 회원의 모든 화면이 `KeyError`가 됩니다. 지금 설정(`bakery/settings.py:69`)에는 두 키가 다 있어 현재는 문제가 없습니다. | 지금은 고칠 것이 없습니다. 설정을 바꿀 때 두 키를 유지하면 됩니다. |

**좋은 점:** 네 곳에 흩어져 있던 계산이 `catalog/pricing.py` 하나로 모였습니다. 정수 연산 뒤 10원 미만을 버려 실수 오차가 없습니다. 일반 등급은 정가를 그대로 돌려줍니다. 테스트 데이터에 맞춘 분기나 상수는 없습니다.

**판단에서 제외한 것**

- 할인율을 12.5 같은 소수로 설정하는 경우: 금액이 실수가 될 수 있습니다(추측, 실행 안 함). 규칙은 단위가 %라고만 하고 예시는 10 · 15뿐이라 제외했습니다.
- 할인율을 바꾼 뒤 과거 주문 완료 화면을 여는 경우: 금액은 저장된 옛 값이고 머리글 배너는 현재 할인율입니다(코드로 추론, 실행 안 함). 배너는 현재 적용율을 알리는 것으로 보아 제외했습니다.
- 「gold」 문자열로 배너를 가르는 조건(`templates/partials/header_extra.html:11`): 기존 코드이고, 등급은 일반 · 골드 둘뿐입니다.
- 비활성 상품이 장바구니 · 주문에 남는 동작: 이번 범위에서 바뀌지 않은 기존 동작입니다.

**확인한 것**

- `git diff baseline-2 fixed-2`: 앱 파일 변경은 CONTRACT의 「수정 파일」 5개와 일치합니다. 테스트 · `harness/` · `bakery/settings.py`는 diff에 없습니다. 그 밖의 변경은 `notes/FEATURE_MAP.md`와 `notes/review-2.md`뿐입니다.
- `git grep` (fixed-2): 할인율 설정은 `pricing.py:8`에서만 읽고, 앱 코드에 `0.9` · `10%`가 남아 있지 않습니다.
- `.\.venv\Scripts\python.exe harness\check.py 2` (지금 HEAD에서 실행):
  - `[영향 범위] 바꿀 코드 7곳 → 영향을 받는 기능 14개 · 그중 테스트가 없는 기능 0개`
  - `[회귀 테스트] 11개 중 11개 통과`
  - `[재현 테스트] 3개 중 3개 통과`
  - `[그 밖의 테스트] test_2_ids.py — 3개 중 3개 통과`
- `--label after`는 결과 파일을 쓰므로 돌리지 않았습니다. 따라서 `[범위]` 줄은 직접 확인하지 않았고, 범위는 위 git diff로 확인했습니다. `check.py all`도 돌리지 않았습니다.
- 파일은 고치지 않았고, 실행 후 `git status`에 변경이 없습니다.

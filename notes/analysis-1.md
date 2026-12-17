# 원인 분석 1 — 상품 목록이 상품 수에 비례해 느려진다

코드는 고치지 않았다. 요청 주소 → 뷰 → 템플릿 → 모델 순서로 읽은 결과다.

## 1. 왜 느린가

### 따라간 길

| 단계 | 코드 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `products/` → `views.product_list` |
| 뷰 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by(...)` — 종류 · 재료 · 재고 · 리뷰를 미리 가져오지 않는다 |
| 뷰 | `catalog/views.py:37` | `category_nav()`로 종류 필터용 쿼리 1번 |
| 템플릿 | `templates/catalog/product_list.html:17` | 상품마다 한 줄씩 돌며 아래 값을 읽는다 |
| 모델 | `catalog/models.py:52-72` | 읽는 값마다 DB를 다시 묻는 속성 |

### 상품 1개당 쿼리 5개

| 템플릿 줄 | 읽는 값 | 쿼리 | 근거 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 1 | `select_related`가 없어 종류를 상품마다 가져온다 |
| `product_list.html:23` | `product.ingredient_names` | 1 | `models.py:54` `self.ingredients.order_by("name")` |
| `product_list.html:24` | `product.stock_total` | 1 | `models.py:62` `self.stocks.filter(...).aggregate(...)` |
| `product_list.html:27` | `product.rating_summary` (`== '리뷰 없음'` 비교) | 1 | `models.py:68` `self.reviews.filter(...).aggregate(...)` |
| `product_list.html:27` | `product.rating_summary` (표시) | 1 | 같은 속성을 한 줄에서 두 번 읽어 쿼리가 또 나간다(속성은 값을 저장해 두지 않는다) |

`product_list.html:5`의 `products|length`와 `:17`의 `for`는 같은 쿼리셋 결과를 같이 쓰므로 상품 목록 쿼리는 1번이다.

### 계산과 측정의 대조

쿼리 수 = 5 × 상품 수 + 고정 쿼리. 고정 쿼리는 상품 목록 1 + 종류 필터 `category_nav` 1 = 2, 종류를 고르면 `get_object_or_404(Category)`(`views.py:33`) 1이 더해진다. 세션은 서명 쿠키(`bakery/settings.py:31`)라 쿼리가 없다.

| 화면 | 상품 수 | 계산 | 계산값 | 측정값 (`harness/results/1/measure-repro.json`) | 일치 |
|---|---|---|---|---|---|
| 케이크 | 20 | 5×20 + 2 + 1 | 103 | 103 | O |
| 식빵·하드빵 | 120 | 5×120 + 2 + 1 | 603 | 603 | O |
| 전체 | 600 | 5×600 + 2 | 3,002 | 3,002 | O |

세 값이 모두 맞으므로 원인으로 본다: 목록의 상품마다 속성이 DB를 다시 묻는 N+1 문제다. 시간(전체 2,554ms)도 같은 비율로 늘어난다.

## 2. 어떻게 고칠까 — 두 방법

| | 방법 A: 한꺼번에 가져오고, 속성은 가져온 것을 쓰게 한다 | 방법 B: DB에서 값을 미리 계산해 붙인다 |
|---|---|---|
| 하는 일 | 뷰에서 `select_related("category")` + `prefetch_related`(재료 · 재고와 매장 · 리뷰). 모델 속성은 `.all()`로 읽어 파이썬에서 계산한다(가져온 것이 있으면 그것을 쓰고, 없으면 지금처럼 쿼리 1번) | 뷰에서 `annotate`로 재고 합 · 별점 합 · 리뷰 수를 붙이고, 재료는 `prefetch_related`. 템플릿은 붙인 값을 읽는다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py`(「외 N개」 · 반올림을 템플릿에서 하려면 필터가 필요) (3개) |
| 쿼리 수 | 상품 수와 무관하게 5개 (상품 · 재료 · 재고 · 리뷰 + 종류 필터. 종류 선택 시 +1) | 상품 수와 무관하게 3~4개 |
| 화면 값 | 속성의 계산식(R3 가나다순 · R4 영업 매장만 · R5 숨김 제외 · ROUND_HALF_UP)을 그대로 두고 입력만 바꾼다 | 재고 · 리뷰를 한 쿼리에서 함께 `annotate`하면 조인으로 행이 곱해져 합이 틀어질 수 있다(서브쿼리로 풀어야 한다). R4 · R5가 깨질 위험이 크다 |
| 제약 | 제약 1 (한 화면 전체) · 제약 2 (저장해 두지 않음) 지킴. 요청마다 새로 읽으므로 R7 지킴 | 같음 |
| 단점 | 리뷰를 모두 가져와 파이썬에서 거른다(상품 600개 규모에서는 부담이 작다) | 파일이 더 많고, 계산 규칙이 템플릿 · 필터 · 뷰로 흩어진다 |

**추천: 방법 A.** 바꾸는 파일이 2개로 적고, R3 · R4 · R5의 계산식을 그대로 두므로 화면 값이 바뀔 위험이 가장 작다. 템플릿은 그대로다.

방법 A의 주의점(수정 단계에서 지킨다)
- 가져온 것을 쓰려면 속성에서 `order_by` · `filter`를 쓰지 않고 `.all()`을 읽어야 한다(`order_by`나 `filter`를 붙이면 가져온 것을 버리고 쿼리를 새로 낸다).
- 재료 가나다순(R3)은 파이썬에서 이름으로 정렬한다.
- 재고는 `store.is_open`이 참인 것만(R4), 리뷰는 `is_hidden`이 거짓인 것만(R5) 파이썬에서 거른다.
- 평균 반올림은 지금의 `Decimal` + `ROUND_HALF_UP` 식을 그대로 쓴다(파이썬 `round` 금지 — `docs/rules-1.md` 용어).
- 재고 · 리뷰는 요청마다 새로 읽는다(R7). 결과를 저장해 두지 않는다.
- 상품 상세는 `rating_summary`를 읽기 때문에, 상세에서는 가져온 것이 없을 때 지금처럼 쿼리 1번으로 같은 값이 나와야 한다.

## 3. 고치면 어디까지 영향이 가나

### 바꿀 코드와 쓰는 곳 (검색 결과)

| 바꿀 코드 | 쓰는 곳 | 근거 |
|---|---|---|
| `catalog/views.py:product_list` | 주소 `products/` 한 곳 | `catalog/urls.py:9` |
| `models.py:Product.ingredient_names` | 상품 목록만 | `product_list.html:23` |
| `models.py:Product.stock_total` | 상품 목록만 | `product_list.html:24` |
| `models.py:Product.rating_summary` | 상품 목록 + **상품 상세** | `product_list.html:27` · `product_detail.html:21` |

`category_nav`(홈과 목록이 함께 쓴다)와 `shop_views.py`, 예약 화면(`reservations/`)은 바꾸지 않는다. 예약은 `Product` 모델만 가져다 쓰고 위 세 속성을 쓰지 않는다(`reservations/views.py:10`, 검색 결과에 없음).

### 영향을 받는 화면 · 기능

| 화면 | 기능 | 왜 | 체크리스트(`notes/keep-1.md`)에 있나 |
|---|---|---|---|
| 상품 목록 (전체 · 종류별) | R1 판매 중인 상품만 보이는 부분 | `product_list` 쿼리를 바꾼다 | 없음 → 추가 |
| 상품 목록 | R2 종류 순서 · 상품명 가나다순 | 같은 쿼리의 정렬을 건드린다 | 없음 → 추가 |
| 상품 목록 | R3 주요 재료 3개 · 「외 N개」 | `ingredient_names` | 없음 → 추가 |
| 상품 목록 | R4 영업 매장 재고 · 「품절」 | `stock_total` | 있음(예시 한 줄) · 경계 데이터 필요 |
| 상품 목록 | R5 별점 평균 · 리뷰 수 · 「리뷰 없음」 | `rating_summary` | 없음 → 추가 |
| 상품 목록 | R6 상품명 → 상세 링크 | 같은 표의 줄을 다루지만 코드는 그대로 | 없음 → 추가 |
| 상품 목록 | R7 재고 · 리뷰를 바꾸면 다음 요청에 바로 보임 | 가져오기를 요청 안에서만 한다 | 없음 → 추가 |
| **상품 상세** | 리뷰 머리의 별점(R5) | `rating_summary`를 상세도 쓴다 | 없음 → **새 기능**, 테스트로 지켜야 한다 |
| 상품 목록 | 종류 필터(종류별 판매 상품 수) | `category_nav`는 바꾸지 않지만 같은 화면 | 없음(변경 없음, 참고) |

**체크리스트에 없는 기능**: R1 · R2 · R3 · R5 · R6 · R7과 상품 상세의 별점이다. 모두 이번 수정으로 깨질 수 있어 테스트로 지켜야 한다.

## 4. 정리

- 수정 파일: `catalog/views.py` · `catalog/models.py`
- 건드리지 않을 파일: `templates/catalog/product_list.html` · `catalog/shop_views.py` · `catalog/templatetags/` · `reservations/` · `catalog/seeding.py` · `bakery/diagnostics.py`
- 같은 화면의 회원가 칸 · 픽업 예약은 다른 요청이라 이번에 건드리지 않는다(`notes/problems.md` 요청 1).
- 직접 실행해 확인하지는 않았다. 코드를 읽어 계산한 값과 측정값이 일치한다는 것까지 확인했다.

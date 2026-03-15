# CU 행사상품 API 분석 문서

> 분석일: 2026-03-16
> 대상 사이트: https://cu.bgfretail.com/event/plus.do?category=event&depth2=1&sf=N

---

## 1. API 개요

CU 행사상품 페이지는 **AJAX로 HTML 조각을 반환**하는 방식으로 동작합니다.
GS25와 달리 **CSRF 토큰 없이** 바로 호출할 수 있어 구현이 더 간단합니다.

> **핵심 발견**: 인증/토큰 없이 `requests`만으로 API 호출이 가능합니다.
> 단, 응답이 JSON이 아닌 HTML이므로 `BeautifulSoup` 등으로 파싱해야 합니다.

---

## 2. 핵심 엔드포인트

### 상품 목록 조회

```
POST https://cu.bgfretail.com/event/plusAjax.do
```

#### Headers

| Header | Value |
|--------|-------|
| Content-Type | `application/x-www-form-urlencoded; charset=UTF-8` |
| X-Requested-With | `XMLHttpRequest` |
| Referer | `https://cu.bgfretail.com/event/plus.do?category=event&depth2=1&sf=N` |

#### Request Body (Form Data)

| Parameter | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `pageIndex` | int | Y | 페이지 번호 (1부터 시작) | `1` |
| `listType` | int | Y | 리스트 타입 (0: 새로고침, 1: 추가로드) | `0` |
| `searchCondition` | string | Y | 행사 유형 필터 | `23` |
| `user_id` | string | N | 사용자 ID (빈 문자열 가능) | `""` |

#### searchCondition 값

| 값 | 설명 | 비고 |
|----|------|------|
| `""` (빈 문자열) | 전체 | 모든 행사 상품 |
| `23` | 1+1 행사 | |
| `24` | 2+1 행사 | |
| `49` | 기타 행사 | 현재 상품 없음 |

#### listType 값

| 값 | 설명 |
|----|------|
| `0` | 기존 목록을 지우고 새로 로드 (카테고리 변경 시) |
| `1` | 기존 목록 유지하고 추가 로드 (무한스크롤 시) |

> MCP 서버에서는 항상 `listType=0`으로 호출하면 됩니다.

---

## 3. Response 구조

응답은 **HTML 조각**으로 반환됩니다. (`Content-Type: text/html; charset=utf-8`)

### 페이지당 상품 수

- 고정 **40개**

### 상품 HTML 구조

```html
<li class="prod_list">
  <a class="prod_item" href="javascript:view(270);">
    <div class="prod_wrap">
      <div class="prod_img">
        <img src="//tqklhszfkvzk6518638.edge.naverncp.com/product/6921211104292.jpg"
             alt="6921211104292.jpg" class="prod_img">
      </div>
      <div class="prod_text">
        <div class="name"><p>농심)멘토스레인보우</p></div>
        <div class="price"><strong>900</strong><span class="won">원</span></div>
      </div>
    </div>
    <div class="badge">
      <span class="plus1">1+1</span>   <!-- plus1: 1+1 / plus2: 2+1 -->
    </div>
    <div class="tag">
      <span class="best"><img src="/images/icon/tag_best.png" alt="Best" /></span>  <!-- optional -->
      <span class="new"><img src="/images/icon/tag_new.png" alt="New" /></span>      <!-- optional -->
    </div>
  </a>
</li>
```

### 파싱할 데이터 필드

| CSS Selector | 데이터 | 예시 |
|-------------|--------|------|
| `.name p` | 상품명 | `농심)멘토스레인보우` |
| `.price strong` | 가격 (문자열, 콤마 포함) | `4,500` |
| `.prod_img img[src]` | 상품 이미지 URL | `//tqklhszfkvzk6518638.edge.naverncp.com/product/6921211104292.jpg` |
| `.badge span` | 행사 유형 | class=`plus1`(1+1), class=`plus2`(2+1) |
| `.badge span` text | 행사 유형 텍스트 | `1+1`, `2+1` |
| `.tag span.new` | 신상품 여부 | 존재 시 신상품 |
| `.tag span.best` | 베스트 여부 | 존재 시 베스트 |
| `a.prod_item[href]` | 상품 상세 링크 | `javascript:view(270);` |

### 상품 ID 추출

상품 상세 링크에서 `gdIdx` 추출:
```
javascript:view(270);  →  gdIdx = 270
```

상세 페이지 URL:
```
https://cu.bgfretail.com/product/view.do?category=event&gdIdx=270
```

### 페이지네이션 (다음 페이지 존재 여부)

- **총 상품 수는 API에서 제공하지 않음**
- 다음 페이지 존재 여부: 응답 HTML에 `.prodListBtn` 요소가 있으면 다음 페이지 존재
- 없으면 마지막 페이지

```html
<!-- 더보기 버튼 (다음 페이지 존재 시) -->
<div class="prodListBtn">
  <a href="javascript:nextPage(1);">더보기 +</a>
</div>
```

---

## 4. 호출 흐름

```
┌─────────────────────┐
│  1. API 호출          │
│  POST /event/        │
│  plusAjax.do          │
│  (인증 불필요)         │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  2. HTML 파싱         │
│  BeautifulSoup 사용   │
│  li.prod_list 추출    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  3. 다음 페이지 확인   │
│  .prodListBtn 존재?   │
│  → pageIndex++        │
└─────────────────────┘
```

---

## 5. 사용 예시 (Python)

```python
import requests
from bs4 import BeautifulSoup

session = requests.Session()

# 1+1 행사 상품 조회
response = session.post(
    "https://cu.bgfretail.com/event/plusAjax.do",
    data={
        "pageIndex": 1,
        "listType": 0,
        "searchCondition": "23",  # 1+1
        "user_id": ""
    },
    headers={
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Referer": "https://cu.bgfretail.com/event/plus.do?category=event&depth2=1&sf=N"
    }
)

soup = BeautifulSoup(response.text, 'html.parser')
products = soup.select('li.prod_list')

for product in products:
    name = product.select_one('.name p').text.strip()
    price = product.select_one('.price strong').text.strip()
    badge = product.select_one('.badge span')
    badge_text = badge.text.strip() if badge else "N/A"
    img = product.select_one('.prod_img img')['src']

    print(f"{name} - {price}원 - {badge_text}")

# 다음 페이지 확인
has_more = soup.select_one('.prodListBtn') is not None
```

---

## 6. 상품 이미지 URL 패턴

```
//tqklhszfkvzk6518638.edge.naverncp.com/product/{바코드번호}.{jpg|png}
```

- Naver Cloud Platform CDN 사용
- 프로토콜 없음 (`//`로 시작) → `https:` 접두사 필요
- 예: `https://tqklhszfkvzk6518638.edge.naverncp.com/product/6921211104292.jpg`

---

## 7. GS25와의 비교

| 항목 | CU | GS25 |
|------|-----|------|
| 엔드포인트 | `/event/plusAjax.do` | `/products/event-goods-search` |
| 인증 | **불필요** | CSRF 토큰 필요 |
| 응답 형식 | **HTML** | JSON (이중 파싱) |
| 페이지당 상품 | 40개 (고정) | 8개 (기본, 변경 가능) |
| 총 상품 수 | **제공 안 함** | pagination에 포함 |
| 검색 기능 | **없음** (행사상품 페이지) | searchWord 지원 |
| 행사 유형 | 전체, 1+1, 2+1, 기타 | 전체, 1+1, 2+1, 덤증정 |
| 이미지 CDN | Naver Cloud | woodongs.com |

---

## 8. 주의사항

1. **HTML 파싱 필요**: JSON이 아닌 HTML 조각을 반환하므로 BeautifulSoup 등 파서 필요
2. **총 상품 수 미제공**: 모든 상품을 가져오려면 `.prodListBtn` 없을 때까지 반복 호출
3. **검색 미지원**: 행사상품 페이지에서는 키워드 검색 불가 (클라이언트에서 필터링 필요)
4. **이미지 URL**: `//`로 시작하므로 `https:` 접두사 추가 필요
5. **가격 포맷**: 콤마 포함 문자열 (`"4,500"`) → 숫자 변환 시 콤마 제거 필요
6. **Rate Limit**: 명시적 제한 미확인, 과도한 요청 주의

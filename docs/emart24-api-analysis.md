# 이마트24 행사상품 API 분석 문서

> 분석일: 2026-03-16
> 대상 사이트: https://emart24.co.kr/goods/event

---

## 1. API 개요

이마트24 행사상품 페이지는 **서버 사이드 렌더링(SSR)** 방식으로 동작합니다.
별도의 AJAX 호출 없이, **GET 요청의 쿼리 파라미터**만으로 상품 목록을 조회합니다.

> **핵심 발견**: 세 편의점 중 가장 단순한 구조입니다.
> 인증 없이 GET 요청만으로 모든 데이터를 가져올 수 있고, 총 상품 수도 HTML 내 script에 포함됩니다.

---

## 2. 핵심 엔드포인트

### 상품 목록 조회

```
GET https://emart24.co.kr/goods/event
```

#### Query Parameters

| Parameter | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `search` | string | N | 검색 키워드 | `"콜라"` |
| `category_seq` | string | N | 행사 유형 필터 | `1` |
| `base_category_seq` | string | N | 상품 카테고리 필터 | `10` |
| `align` | string | N | 정렬 방식 | `""` |
| `page` | int | N | 페이지 번호 (1부터 시작) | `1` |

#### category_seq 값 (행사 유형)

| 값 | 설명 | 상품 수 (2026-03 기준) |
|----|------|----------------------|
| `""` (빈 문자열) | 전체 | 약 2,428개 |
| `1` | 1+1 | |
| `2` | 2+1 | |
| `3` | 3+1 | 약 7개 |
| `4` | 세일 | |
| `12` | 골라담기 | |

> **참고**: 이마트24는 GS25/CU와 달리 **3+1**, **세일**, **골라담기** 행사도 있습니다.

#### base_category_seq 값 (상품 카테고리)

| 값 | 설명 |
|----|------|
| `""` (빈 문자열) | 전체 |
| `10` | 간편식사 |
| `20` | 과자 |
| `30` | 음료 |
| `40` | 생활용품 |

---

## 3. Response 구조

응답은 **전체 HTML 페이지**로 반환됩니다. (`Content-Type: text/html;charset=UTF-8`)

### 페이지당 상품 수

- 고정 **20개**

### 총 상품 수 / 페이지네이션 정보

HTML 내 `<script>` 태그에 JavaScript 변수로 포함:

```javascript
const page = "1";
const search = "";
const categorySeq = "";
const baseCategorySeq = null;
const align = "";
const pageLength = "20";
const totalCount = "2428";
```

추출 정규식:
```python
import re
total = re.search(r'const\s+totalCount\s*=\s*"(\d+)"', html).group(1)
page_length = re.search(r'const\s+pageLength\s*=\s*"(\d+)"', html).group(1)
```

### 상품 HTML 구조

```html
<div class="itemWrap">
    <div class="itemTit">
        <span class="floatL" style="opacity: 0;">NEW</span>  <!-- NEW 뱃지 (opacity:0이면 비활성) -->
        <span class="gola floatR">골라담기</span>              <!-- 행사 유형 뱃지 -->
    </div>
    <div class="itemSpImg">
        <img src="https://msave.emart24.co.kr/cmsbo/upload/nHq/plu_image/500x500/8801021105833.JPG" alt="">
    </div>
    <span class="itemLine"></span>
    <div class="itemTxtWrap">
        <div class="itemtitle">
            <p><a href="#none">오비)한맥500ml</a></p>
        </div>
        <span>
            <a href="#none" class="priceOff">13,000 원</a>  <!-- 원가 (세일 상품만) -->
            <a href="#none" class="price">11,000 원</a>      <!-- 판매가 -->
        </span>
    </div>
</div>
```

### 파싱할 데이터 필드

| CSS Selector | 데이터 | 예시 |
|-------------|--------|------|
| `.itemtitle a` | 상품명 | `오비)한맥500ml` |
| `.price` | 판매가 (문자열) | `2,800 원` |
| `.priceOff` | 원가 (세일 상품만) | `13,000 원` |
| `.itemSpImg img[src]` | 상품 이미지 URL | `https://msave.emart24.co.kr/...` |
| `.itemTit span` (opacity!=0) | 행사 유형 뱃지 | `1 + 1`, `2 + 1`, `3 + 1`, `세일`, `골라담기` |
| `.itemTit span.floatL` (opacity!=0) | NEW 뱃지 | `NEW` |

### 행사 유형 뱃지 CSS 클래스

| 클래스 | 텍스트 | 설명 |
|--------|--------|------|
| (없음, 기본 span) | `1 + 1` | 1+1 행사 |
| (없음, 기본 span) | `2 + 1` | 2+1 행사 |
| (없음, 기본 span) | `3 + 1` | 3+1 행사 |
| `.sale` | `세일` | 할인 상품 |
| `.gola` | `골라담기` | 골라담기 행사 |

> **주의**: `NEW` 뱃지는 항상 존재하지만, `style="opacity: 0;"`이면 비활성 상태입니다.

---

## 4. 호출 흐름

```
┌─────────────────────┐
│  1. GET 요청          │
│  /goods/event        │
│  ?category_seq=1     │
│  &page=1             │
│  (인증 완전 불필요)    │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  2. HTML 파싱         │
│  BeautifulSoup 사용   │
│  .itemWrap 추출       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  3. 메타 정보 추출     │
│  totalCount, page    │
│  from <script> tag   │
└─────────────────────┘
```

---

## 5. 사용 예시 (Python)

```python
import re
import requests
from bs4 import BeautifulSoup

session = requests.Session()

# 1+1 행사 상품 조회
response = session.get(
    "https://emart24.co.kr/goods/event",
    params={
        "search": "",
        "category_seq": "1",       # 1+1
        "base_category_seq": "",
        "align": "",
        "page": "1"
    }
)

soup = BeautifulSoup(response.text, 'html.parser')

# 총 상품 수 추출
for script in soup.find_all('script'):
    text = script.string or ''
    m = re.search(r'const\s+totalCount\s*=\s*"(\d+)"', text)
    if m:
        total_count = int(m.group(1))
        break

# 상품 목록 파싱
for item in soup.select('.itemWrap'):
    name = item.select_one('.itemtitle a').text.strip()
    price = item.select_one('.price').text.strip()

    # 원가 (세일 상품)
    price_off_el = item.select_one('.priceOff')
    original_price = price_off_el.text.strip() if price_off_el else None

    # 이미지
    img = item.select_one('.itemSpImg img')['src']

    # 행사 유형 뱃지
    badges = []
    for span in item.select('.itemTit span'):
        style = span.get('style', '')
        if 'opacity: 0' not in style and span.text.strip():
            badges.append(span.text.strip())

    print(f"{name} - {price} - {badges}")
```

---

## 6. 상품 이미지 URL 패턴

```
https://msave.emart24.co.kr/cmsbo/upload/nHq/plu_image/500x500/{바코드번호}.JPG
```

- 이마트24 자체 CDN (`msave.emart24.co.kr`)
- 500x500 고정 크기
- 예: `https://msave.emart24.co.kr/cmsbo/upload/nHq/plu_image/500x500/8801021105833.JPG`

---

## 7. GS25, CU와의 비교

| 항목 | 이마트24 | GS25 | CU |
|------|---------|------|-----|
| 요청 방식 | **GET** | POST | POST |
| 인증 | **불필요** | CSRF 토큰 | 불필요 |
| 응답 형식 | HTML (전체 페이지) | JSON (이중 파싱) | HTML (조각) |
| 페이지당 상품 | 20개 | 8개 | 40개 |
| 총 상품 수 | script 변수로 제공 | pagination JSON | 미제공 |
| 검색 기능 | **지원** (search) | 지원 (searchWord) | 미지원 |
| 행사 유형 | 1+1, 2+1, **3+1, 세일, 골라담기** | 1+1, 2+1, 덤증정 | 1+1, 2+1, 기타 |
| 상품 카테고리 필터 | **지원** (base_category_seq) | 미지원 | 미지원 |
| 이미지 CDN | msave.emart24.co.kr | woodongs.com | naverncp.com |

---

## 8. 주의사항

1. **GET 방식**: POST가 아닌 GET 요청으로, URL 파라미터만 조작하면 됨
2. **전체 HTML 반환**: AJAX 조각이 아닌 전체 페이지 HTML을 반환하므로, 파싱 대상이 더 큼
3. **뱃지 판별**: NEW 뱃지는 항상 존재하나 `opacity: 0`으로 숨겨진 경우가 있으므로 style 확인 필요
4. **가격 포맷**: `"2,800 원"` 형태 → 콤마와 "원" 제거 후 숫자 변환 필요
5. **세일 상품**: 원가(`priceOff`)와 판매가(`price`) 두 가지 가격이 존재
6. **Rate Limit**: 명시적 제한 미확인, 과도한 요청 주의

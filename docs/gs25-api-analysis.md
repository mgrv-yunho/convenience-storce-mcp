# GS25 행사상품 API 분석 문서

> 분석일: 2026-03-16
> 대상 사이트: http://gs25.gsretail.com/gscvs/ko/products/event-goods

---

## 1. API 개요

GS25 행사상품 페이지는 **서버 사이드 렌더링(SSR) + AJAX** 방식으로 동작합니다.
초기 페이지 로드 시 HTML을 받고, 상품 목록은 별도의 POST API를 통해 JSON으로 가져옵니다.

> **핵심 발견**: Playwright(헤드리스 브라우저) 없이 `requests` 라이브러리만으로 API 호출이 가능합니다.
> CSRF 토큰만 페이지에서 추출하면 됩니다.

---

## 2. 핵심 엔드포인트

### 상품 목록 조회

```
POST http://gs25.gsretail.com/gscvs/ko/products/event-goods-search
```

#### Headers

| Header | Value |
|--------|-------|
| Content-Type | `application/x-www-form-urlencoded; charset=UTF-8` |
| X-Requested-With | `XMLHttpRequest` |
| Referer | `http://gs25.gsretail.com/gscvs/ko/products/event-goods` |

#### CSRF 토큰

- **필수**: 요청 시 CSRF 토큰이 필요합니다.
- **획득 방법**: 행사상품 페이지 HTML 내 `<script>` 태그에서 추출
  ```javascript
  // 페이지 소스에 아래와 같은 형태로 포함됨
  goodsPageController.setCSRFToken("f7a531bc-f7ee-4d6e-b2dd-fd94e13a57f7");
  ```
- **전달 방법**: URL 쿼리 파라미터로 전달
  ```
  POST /gscvs/ko/products/event-goods-search?CSRFToken={token}
  ```
- **주의**: 토큰은 세션마다 변경되므로, 매 세션 시작 시 페이지를 먼저 로드하여 토큰을 추출해야 합니다.

#### Request Body (Form Data)

| Parameter | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `pageNum` | int | Y | 페이지 번호 (1부터 시작) | `1` |
| `pageSize` | int | Y | 페이지당 항목 수 | `8` (기본값) |
| `searchType` | string | N | 검색 타입 (빈 문자열) | `""` |
| `searchWord` | string | N | 검색 키워드 | `"콜라"` |
| `parameterList` | string | Y | 행사 유형 필터 | `ONE_TO_ONE` |

#### parameterList 값

| 값 | 설명 | 현재 상품 수 |
|----|------|-------------|
| `ONE_TO_ONE` | 1+1 행사 | 약 850개 |
| `TWO_TO_ONE` | 2+1 행사 | 약 1,013개 |
| `GIFT` | 덤증정 행사 | 약 3개 |
| `""` (빈 문자열) | 전체 | 약 1,866개 |

> 상품 수는 시점에 따라 달라질 수 있습니다.

---

## 3. Response 구조

응답은 **이중 JSON 문자열**로 반환됩니다. (`JSON.parse`를 2번 해야 함)

```
Content-Type: application/json;charset=UTF-8
```

### 최상위 구조

```json
{
  "results": [...],
  "pagination": {...}
}
```

### pagination 객체

```json
{
  "totalNumberOfResults": 850,
  "numberOfPages": 107,
  "pageSize": 8,
  "currentPage": 0
}
```

| Field | Type | Description |
|-------|------|-------------|
| `totalNumberOfResults` | int | 전체 상품 수 |
| `numberOfPages` | int | 전체 페이지 수 |
| `pageSize` | int | 페이지당 항목 수 |
| `currentPage` | int | 현재 페이지 (0-based) |

> **주의**: `currentPage`는 0-based이지만, 요청 시 `pageNum`은 1-based입니다.

### results 배열 (상품 객체)

```json
{
  "attFileId": "MD0000000735197",
  "attFileNm": "https://image.woodongs.com/imgsvr/item/GD_8809186873710_001.jpg",
  "goodsNm": "녹차녹차돌자반55G",
  "abrGoodsNm": "녹차돌자반55G",
  "price": 3900.0,
  "priceOld": 3300.0,
  "eventTypeNm": "1+1",
  "eventTypeSp": {
    "code": "ONE_TO_ONE",
    "codeLowerCase": "one_to_one"
  },
  "goodsStat": {
    "code": "M",
    "codeLowerCase": "m"
  },
  "goodsStatNm": "정상",
  "goodsStatAppDt": "Dec 30, 2020 12:00:00 AM",
  "imageFileAppDt": "Dec 30, 2020 12:00:00 AM",
  "priceApplyDate": "May 1, 2024 12:00:00 AM",
  "prmtCd": "AD51",
  "prmtPriority": 2,
  "prmtBuyQty": 0,
  "prmtYear": "2026"
}
```

### 상품 필드 상세

| Field | Type | Description |
|-------|------|-------------|
| `attFileId` | string | 상품 이미지 파일 ID |
| `attFileNm` | string | 상품 이미지 URL |
| `attFileNmOld` | string | 이전 상품 이미지 URL |
| `goodsNm` | string | 상품명 (전체) |
| `abrGoodsNm` | string | 상품명 (축약) |
| `price` | float | 현재 가격 (원) |
| `priceOld` | float | 이전 가격 (원) |
| `eventTypeNm` | string | 행사 유형 표시명 (`"1+1"`, `"2+1"`, `"덤증정"`) |
| `eventTypeSp` | object | 행사 유형 코드 객체 |
| `eventTypeSp.code` | string | 행사 유형 코드 (`ONE_TO_ONE`, `TWO_TO_ONE`, `GIFT`) |
| `goodsStat` | object | 상품 상태 코드 객체 |
| `goodsStat.code` | string | 상품 상태 코드 (`M`: 정상) |
| `goodsStatNm` | string | 상품 상태명 (`"정상"`) |
| `goodsStatAppDt` | string | 상품 상태 적용일 (Java Date 포맷) |
| `imageFileAppDt` | string | 이미지 파일 적용일 |
| `priceApplyDate` | string | 가격 적용일 |
| `prmtCd` | string | 프로모션 코드 |
| `prmtPriority` | int | 프로모션 우선순위 |
| `prmtBuyQty` | int | 프로모션 구매 수량 |
| `prmtYear` | string | 프로모션 연도 |

### 덤증정(GIFT) 상품 추가 필드

덤증정 상품에는 아래 추가 필드가 포함될 수 있습니다:

| Field | Type | Description |
|-------|------|-------------|
| `giftAttFileNm` | string | 덤 상품 이미지 URL |
| `giftGoodsNm` | string | 덤 상품명 |

---

## 4. 호출 흐름

```
┌─────────────────────┐
│  1. 페이지 로드       │
│  GET /products/      │
│  event-goods         │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  2. CSRF 토큰 추출    │
│  정규식으로 추출:      │
│  setCSRFToken("...")  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  3. 상품 목록 조회    │
│  POST /products/     │
│  event-goods-search  │
│  ?CSRFToken={token}  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  4. JSON 파싱        │
│  (이중 파싱 필요)     │
│  JSON.parse x 2      │
└─────────────────────┘
```

---

## 5. 사용 예시 (Python)

```python
import re
import requests

# Step 1: 페이지 로드 & CSRF 토큰 추출
session = requests.Session()
page = session.get("http://gs25.gsretail.com/gscvs/ko/products/event-goods")
match = re.search(r'setCSRFToken\("([^"]+)"\)', page.text)
csrf_token = match.group(1)

# Step 2: 상품 목록 조회
response = session.post(
    f"http://gs25.gsretail.com/gscvs/ko/products/event-goods-search?CSRFToken={csrf_token}",
    data={
        "pageNum": 1,
        "pageSize": 8,
        "searchType": "",
        "searchWord": "",
        "parameterList": "ONE_TO_ONE"  # 1+1 행사
    },
    headers={
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Referer": "http://gs25.gsretail.com/gscvs/ko/products/event-goods"
    }
)

# Step 3: 이중 JSON 파싱
import json
data = json.loads(response.json())  # response.json()이 문자열을 반환하므로 한 번 더 파싱
products = data["results"]
pagination = data["pagination"]
```

---

## 6. 주의사항

1. **CSRF 토큰**: 세션마다 새로운 토큰이 발행되며, 동일 세션 내에서 재사용 가능
2. **이중 JSON**: 응답이 JSON 문자열을 한번 더 JSON으로 감싸고 있어 2번 파싱 필요
3. **날짜 포맷**: Java의 기본 Date.toString() 형식 (`"Dec 30, 2020 12:00:00 AM"`)
4. **이미지 URL**: `https://image.woodongs.com/imgsvr/item/` 도메인에서 제공
5. **Rate Limit**: 명시적인 제한은 확인되지 않았으나, 과도한 요청 시 차단 가능성 있음
6. **pageNum vs currentPage**: 요청은 1-based(`pageNum=1`), 응답은 0-based(`currentPage=0`)
7. **pageSize 최대값**: 기본값 8, 더 큰 값도 가능한지 추가 테스트 필요

---

## 7. 상품 이미지 URL 패턴

```
https://image.woodongs.com/imgsvr/item/GD_{바코드번호}_001.jpg
```

- `GD_` 접두사 + 13자리 바코드 + `_001.jpg` (또는 `_002.jpg`)
- 예: `GD_8809186873710_001.jpg`

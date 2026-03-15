from __future__ import annotations

import re
import json
import requests

from src.stores.base import StoreClient, Product, EventResult
from src.utils.http import HttpError, to_int
from src.utils.cache import cache

EVENT_TYPE_MAP = {
    "all": "",
    "1+1": "ONE_TO_ONE",
    "2+1": "TWO_TO_ONE",
    "gift": "GIFT",
}

HEADERS = {
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Referer": "http://gs25.gsretail.com/gscvs/ko/products/event-goods",
}

PAGE_URL = "http://gs25.gsretail.com/gscvs/ko/products/event-goods"
SEARCH_URL = "http://gs25.gsretail.com/gscvs/ko/products/event-goods-search"


class GS25Client(StoreClient):
    store_name = "gs25"
    supported_event_types = ["1+1", "2+1", "gift"]

    def __init__(self):
        self._session = requests.Session()
        self._csrf_token: str | None = None

    def _get_csrf_token(self) -> str:
        """페이지에서 CSRF 토큰 추출 (캐시 활용)"""
        cached = cache.get("gs25_csrf")
        if cached:
            return cached

        response = self._session.get(PAGE_URL, timeout=10)
        match = re.search(r'setCSRFToken\("([^"]+)"\)', response.text)
        if not match:
            raise HttpError(0, "CSRF 토큰을 찾을 수 없습니다")

        token = match.group(1)
        cache.set("gs25_csrf", token)
        return token

    def _fetch(self, event_type: str, page: int, keyword: str = "") -> dict:
        """GS25 API 호출 (CSRF 실패 시 1회 재시도)"""
        param = EVENT_TYPE_MAP.get(event_type, "")
        token = self._get_csrf_token()

        data = {
            "pageNum": page,
            "pageSize": 20,
            "searchType": "",
            "searchWord": keyword,
            "parameterList": param,
        }

        response = self._session.post(
            f"{SEARCH_URL}?CSRFToken={token}",
            data=data,
            headers=HEADERS,
            timeout=10,
        )

        # CSRF 만료 시 재시도
        if response.status_code == 403:
            cache.set("gs25_csrf", None)
            token = self._get_csrf_token()
            response = self._session.post(
                f"{SEARCH_URL}?CSRFToken={token}",
                data=data,
                headers=HEADERS,
                timeout=10,
            )

        if not response.ok:
            raise HttpError(response.status_code, response.text)

        # 이중 JSON 파싱
        return json.loads(response.json())

    def _parse_product(self, item: dict) -> Product:
        return Product(
            name=item.get("goodsNm", ""),
            price=to_int(item.get("price", 0)),
            event_type=item.get("eventTypeNm", ""),
            image_url=item.get("attFileNm", ""),
            store="gs25",
        )

    def get_products(self, event_type: str = "all", page: int = 1) -> EventResult:
        cache_key = f"gs25_products_{event_type}_{page}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        raw = self._fetch(event_type, page)
        products = [self._parse_product(item) for item in raw.get("results", [])]
        pagination = raw.get("pagination", {})

        result = EventResult(
            store="gs25",
            event_type=event_type,
            total_count=pagination.get("totalNumberOfResults"),
            page=page,
            products=products,
        )

        cache.set(cache_key, result)
        return result

    def search_products(self, keyword: str, event_type: str = "all") -> list[Product]:
        cache_key = f"gs25_search_{keyword}_{event_type}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        raw = self._fetch(event_type, page=1, keyword=keyword)
        products = [self._parse_product(item) for item in raw.get("results", [])]

        cache.set(cache_key, products)
        return products

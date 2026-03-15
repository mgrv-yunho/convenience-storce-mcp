from __future__ import annotations

import requests
from bs4 import BeautifulSoup

from src.stores.base import StoreClient, Product, EventResult
from src.utils.http import HttpError, to_int
from src.utils.cache import cache

EVENT_TYPE_MAP = {
    "all": "",
    "1+1": "23",
    "2+1": "24",
    "etc": "49",
}

AJAX_URL = "https://cu.bgfretail.com/event/plusAjax.do"

HEADERS = {
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Referer": "https://cu.bgfretail.com/event/plus.do?category=event&depth2=1&sf=N",
}

MAX_SEARCH_PAGES = 5  # 검색 시 최대 페이지 수 (40개 * 5 = 200개)


class CUClient(StoreClient):
    store_name = "cu"
    supported_event_types = ["1+1", "2+1"]

    def __init__(self):
        self._session = requests.Session()

    def _fetch_page(self, event_type: str, page: int) -> tuple[list[Product], bool]:
        """CU API 호출 → HTML 파싱 → (상품 목록, 다음 페이지 존재 여부)"""
        param = EVENT_TYPE_MAP.get(event_type, "")

        response = self._session.post(
            AJAX_URL,
            data={
                "pageIndex": page,
                "listType": 0,
                "searchCondition": param,
                "user_id": "",
            },
            headers=HEADERS,
            timeout=10,
        )

        if not response.ok:
            raise HttpError(response.status_code, response.text)

        soup = BeautifulSoup(response.text, "html.parser")
        items = soup.select("li.prod_list")

        products = []
        for item in items:
            name_el = item.select_one(".name p")
            price_el = item.select_one(".price strong")
            img_el = item.select_one(".prod_img img")
            badge_el = item.select_one(".badge span")

            if not name_el:
                continue

            img_src = img_el["src"] if img_el else ""
            if img_src.startswith("//"):
                img_src = "https:" + img_src

            products.append(Product(
                name=name_el.text.strip(),
                price=to_int(price_el.text if price_el else "0"),
                event_type=badge_el.text.strip() if badge_el else "",
                image_url=img_src,
                store="cu",
            ))

        has_more = soup.select_one(".prodListBtn") is not None
        return products, has_more

    def get_products(self, event_type: str = "all", page: int = 1) -> EventResult:
        cache_key = f"cu_products_{event_type}_{page}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        products, has_more = self._fetch_page(event_type, page)

        result = EventResult(
            store="cu",
            event_type=event_type,
            total_count=None,  # CU는 총 개수 미제공
            page=page,
            products=products,
        )

        cache.set(cache_key, result)
        return result

    def search_products(self, keyword: str, event_type: str = "all") -> list[Product]:
        """CU는 서버 검색 미지원 → 전체 목록에서 클라이언트 필터링"""
        cache_key = f"cu_search_{keyword}_{event_type}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        all_products: list[Product] = []
        for page in range(1, MAX_SEARCH_PAGES + 1):
            products, has_more = self._fetch_page(event_type, page)
            all_products.extend(products)
            if not has_more:
                break

        keyword_lower = keyword.lower()
        filtered = [p for p in all_products if keyword_lower in p.name.lower()]

        cache.set(cache_key, filtered)
        return filtered

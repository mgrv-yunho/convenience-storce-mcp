from __future__ import annotations

import re
import requests
from bs4 import BeautifulSoup

from src.stores.base import StoreClient, Product, EventResult
from src.utils.http import HttpError, to_int
from src.utils.cache import cache

EVENT_TYPE_MAP = {
    "all": "",
    "1+1": "1",
    "2+1": "2",
    "3+1": "3",
    "sale": "4",
    "pick": "12",
}

BASE_URL = "https://emart24.co.kr/goods/event"


class Emart24Client(StoreClient):
    store_name = "emart24"
    supported_event_types = ["1+1", "2+1", "3+1", "sale", "pick"]

    def __init__(self):
        self._session = requests.Session()

    def _fetch_page(self, event_type: str, page: int, keyword: str = "") -> tuple[list[Product], int | None]:
        """이마트24 API 호출 → HTML 파싱 → (상품 목록, 총 상품 수)"""
        param = EVENT_TYPE_MAP.get(event_type, "")

        response = self._session.get(
            BASE_URL,
            params={
                "search": keyword,
                "category_seq": param,
                "base_category_seq": "",
                "align": "",
                "page": page,
            },
            timeout=10,
        )

        if not response.ok:
            raise HttpError(response.status_code, response.text)

        soup = BeautifulSoup(response.text, "html.parser")

        # 총 상품 수 추출
        total_count = None
        for script in soup.find_all("script"):
            text = script.string or ""
            m = re.search(r'const\s+totalCount\s*=\s*"(\d+)"', text)
            if m:
                total_count = int(m.group(1))
                break

        # 상품 파싱
        items = soup.select(".itemWrap")
        products = []
        for item in items:
            name_el = item.select_one(".itemtitle a")
            price_el = item.select_one(".price")
            img_el = item.select_one(".itemSpImg img")

            if not name_el:
                continue

            # 행사 유형 뱃지
            badge_text = ""
            for span in item.select(".itemTit span"):
                style = span.get("style", "")
                text = span.text.strip()
                if text and "opacity: 0" not in style:
                    badge_text = text
                    break

            products.append(Product(
                name=name_el.text.strip(),
                price=to_int(price_el.text if price_el else "0"),
                event_type=badge_text,
                image_url=img_el["src"] if img_el else "",
                store="emart24",
            ))

        return products, total_count

    def get_products(self, event_type: str = "all", page: int = 1) -> EventResult:
        cache_key = f"emart24_products_{event_type}_{page}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        products, total_count = self._fetch_page(event_type, page)

        result = EventResult(
            store="emart24",
            event_type=event_type,
            total_count=total_count,
            page=page,
            products=products,
        )

        cache.set(cache_key, result)
        return result

    def search_products(self, keyword: str, event_type: str = "all") -> list[Product]:
        cache_key = f"emart24_search_{keyword}_{event_type}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        products, _ = self._fetch_page(event_type, page=1, keyword=keyword)

        cache.set(cache_key, products)
        return products

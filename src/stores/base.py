from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Product:
    """편의점 행사 상품"""
    name: str
    price: int
    event_type: str  # "1+1", "2+1", "3+1", "sale", "gift", "pick"
    image_url: str
    store: str  # "gs25", "cu", "emart24"


@dataclass
class EventResult:
    """행사 상품 조회 결과"""
    store: str
    event_type: str
    total_count: int | None  # CU는 총 개수 미제공
    page: int
    products: list[Product]


class StoreClient(ABC):
    """편의점 API 클라이언트 공통 인터페이스"""

    store_name: str

    # 편의점별 지원하는 행사 유형
    supported_event_types: list[str]

    @abstractmethod
    def get_products(self, event_type: str = "all", page: int = 1) -> EventResult:
        """행사 상품 목록 조회"""
        ...

    @abstractmethod
    def search_products(self, keyword: str, event_type: str = "all") -> list[Product]:
        """키워드로 행사 상품 검색"""
        ...

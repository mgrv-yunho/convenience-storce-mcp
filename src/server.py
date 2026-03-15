from __future__ import annotations

import json
from dataclasses import asdict

from mcp.server.fastmcp import FastMCP

from src.stores.base import StoreClient
from src.stores.gs25 import GS25Client
from src.stores.cu import CUClient
from src.stores.emart24 import Emart24Client

mcp = FastMCP(
    "편의점 행사상품 MCP",
    instructions="편의점(GS25, CU, 이마트24) 행사 상품을 조회하고 검색할 수 있습니다.",
    json_response=True,
    stateless_http=True,
)

# 편의점 클라이언트 등록
STORES: dict[str, StoreClient] = {
    "gs25": GS25Client(),
    "cu": CUClient(),
    "emart24": Emart24Client(),
}

STORE_ALIASES = {
    "gs": "gs25",
    "GS25": "gs25",
    "GS": "gs25",
    "씨유": "cu",
    "CU": "cu",
    "이마트": "emart24",
    "이마트24": "emart24",
    "emart": "emart24",
}


def resolve_store(name: str) -> str | None:
    """편의점 이름을 정규화"""
    lower = name.lower().strip()
    if lower in STORES:
        return lower
    return STORE_ALIASES.get(name)


@mcp.tool()
def get_event_products(store: str, event_type: str = "all", page: int = 1) -> str:
    """편의점 행사 상품 목록을 조회합니다.

    Args:
        store: 편의점 이름 (gs25, cu, emart24)
        event_type: 행사 유형 (1+1, 2+1, all). 이마트24는 3+1, sale, pick도 지원.
        page: 페이지 번호 (기본값 1)
    """
    store_key = resolve_store(store)
    if not store_key:
        return json.dumps({
            "error": f"지원하지 않는 편의점입니다: {store}",
            "supported": list(STORES.keys()),
        }, ensure_ascii=False)

    client = STORES[store_key]

    # 지원하지 않는 행사 유형 체크
    if event_type != "all" and event_type not in client.supported_event_types:
        return json.dumps({
            "error": f"{store_key}에서 '{event_type}' 행사는 지원하지 않습니다.",
            "supported_event_types": client.supported_event_types,
        }, ensure_ascii=False)

    try:
        result = client.get_products(event_type, page)
        return json.dumps({
            "store": result.store,
            "event_type": result.event_type,
            "total_count": result.total_count,
            "page": result.page,
            "count": len(result.products),
            "products": [asdict(p) for p in result.products],
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({
            "error": f"{store_key} API 호출 실패: {str(e)}",
        }, ensure_ascii=False)


@mcp.tool()
def search_event_products(keyword: str, store: str = "all", event_type: str = "all") -> str:
    """키워드로 편의점 행사 상품을 검색합니다. 여러 편의점을 한번에 검색할 수 있습니다.

    Args:
        keyword: 검색할 상품명 (예: 콜라, 라면, 과자)
        store: 편의점 이름 (gs25, cu, emart24, all). all이면 전체 검색.
        event_type: 행사 유형 (1+1, 2+1, all)
    """
    if not keyword or not keyword.strip():
        return json.dumps({
            "error": "검색어를 입력해주세요.",
        }, ensure_ascii=False)

    keyword = keyword.strip()

    # 검색 대상 편의점 결정
    if store == "all":
        target_stores = list(STORES.items())
    else:
        store_key = resolve_store(store)
        if not store_key:
            return json.dumps({
                "error": f"지원하지 않는 편의점입니다: {store}",
                "supported": list(STORES.keys()),
            }, ensure_ascii=False)
        target_stores = [(store_key, STORES[store_key])]

    results = {}
    for store_name, client in target_stores:
        try:
            products = client.search_products(keyword, event_type)
            results[store_name] = [asdict(p) for p in products]
        except Exception as e:
            results[store_name] = {"error": str(e)}

    total = sum(len(v) for v in results.values() if isinstance(v, list))

    return json.dumps({
        "keyword": keyword,
        "total_count": total,
        "results": results,
        "note": "검색 결과가 없습니다. 다른 키워드로 검색해보세요." if total == 0 else None,
    }, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")

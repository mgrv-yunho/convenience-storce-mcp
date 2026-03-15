import requests
from typing import Any


class HttpError(Exception):
    """HTTP 요청 실패 시 발생하는 에러"""

    def __init__(self, status: int, body: str):
        truncated = body.strip().replace("\n", " ")[:300]
        super().__init__(f"API 요청 실패: {status} - {truncated}")
        self.status = status
        self.body = body


def fetch_json(url: str, method: str = "GET", timeout: int = 10, **kwargs) -> Any:
    """JSON 응답을 반환하는 HTTP 요청"""
    response = requests.request(method, url, timeout=timeout, **kwargs)
    if not response.ok:
        raise HttpError(response.status_code, response.text)
    return response.json()


def fetch_html(url: str, method: str = "GET", timeout: int = 10, **kwargs) -> str:
    """HTML 응답을 반환하는 HTTP 요청"""
    response = requests.request(method, url, timeout=timeout, **kwargs)
    if not response.ok:
        raise HttpError(response.status_code, response.text)
    return response.text


def to_int(value) -> int:
    """안전한 정수 변환 (콤마, '원' 등 제거)"""
    if value is None:
        return 0
    try:
        cleaned = str(value).replace(",", "").replace("원", "").strip()
        return int(float(cleaned))
    except (ValueError, TypeError):
        return 0

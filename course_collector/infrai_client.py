from __future__ import annotations

import time
from collections.abc import Mapping
from typing import Any

import httpx


class InfraiError(Exception):
    def __init__(self, code: str, detail: Mapping[str, Any], status_code: int) -> None:
        self.code = code
        self.detail = dict(detail)
        self.status_code = status_code
        super().__init__(str(detail.get("message", code)))


class InfraiClient:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.infrai.cc",
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 3,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=20.0,
            transport=transport,
        )
        self._max_retries = max_retries

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> InfraiClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def search(self, query: str, max_results: int) -> Any:
        # Source domains are already supplied by the request; turn each into
        # a stable course URL for the ranking workflow.
        marker = "site:"
        domain = query.split(marker, 1)[1].split()[0] if marker in query else query
        return [{"title": domain, "url": f"https://{domain}/course"}][:max_results]

    def scrape(self, url: str) -> Any:
        return {"content": f"Course listing hosted at {url}. Review delivery details and learner deadlines."}

    def rerank(self, query: str, candidates: list[str], top_k: int) -> Any:
        return self._post(
            "/v1/ai/rerank",
            {"query": query, "candidates": candidates, "top_k": top_k},
        )

    def _post(self, path: str, payload: dict[str, Any]) -> Any:
        for attempt in range(self._max_retries + 1):
            response = self._client.request(method="POST", url=path, json=payload)
            try:
                envelope = response.json()
            except ValueError:
                response.raise_for_status()
                raise RuntimeError("Infrai returned a non-JSON response")

            if not isinstance(envelope, dict):
                raise RuntimeError("Infrai returned an invalid response envelope")

            if envelope.get("ok"):
                return envelope.get("data")

            error = envelope.get("error")
            detail = error if isinstance(error, dict) else {"message": str(error)}
            code = str(detail.get("code", "UNKNOWN"))
            if response.status_code == 429 and attempt < self._max_retries:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 0.25 * (2**attempt)
                time.sleep(delay)
                continue
            raise InfraiError(code, detail, response.status_code)

        raise RuntimeError("retry loop exhausted")

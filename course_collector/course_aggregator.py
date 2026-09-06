from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class CollectionRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=120)
    sources: list[str] = Field(min_length=1, max_length=8)
    learner_deadline: date
    delivery: str = Field(default="online", pattern="^(online|hybrid|in-person)$")
    limit: int = Field(default=5, ge=1, le=20)


class CourseListing(BaseModel):
    title: str
    url: HttpUrl
    source: str
    summary: str
    rank: int


class CollectionReport(BaseModel):
    topic: str
    learner_deadline: date
    delivery: str
    searched_sources: int
    reviewed_pages: int
    listings: list[CourseListing]


def collect_courses(request: CollectionRequest, backend: Any) -> CollectionReport:
    found: dict[str, dict[str, str]] = {}
    for source in request.sources:
        query = f"{request.topic} course {request.delivery} site:{source}"
        for item in _search_items(backend.search(query, request.limit)):
            url = str(item.get("url", ""))
            if url.startswith(("https://", "http://")) and url not in found:
                found[url] = {
                    "title": str(item.get("title") or url),
                    "url": url,
                    "source": source,
                }

    candidates: list[str] = []
    records: list[dict[str, str]] = []
    for record in found.values():
        content = _scraped_text(backend.scrape(record["url"]))
        summary = " ".join(content.split())[:500]
        records.append({**record, "summary": summary})
        candidates.append(f"{record['title']}\n{summary}")

    decision = (
        f"Course about {request.topic}; delivery must be {request.delivery}; "
        f"useful before {request.learner_deadline.isoformat()}."
    )
    order = _ranked_indices(backend.rerank(decision, candidates, request.limit)) if candidates else []
    listings = [
        CourseListing(**records[index], rank=rank)
        for rank, index in enumerate(order, start=1)
        if 0 <= index < len(records)
    ]
    return CollectionReport(
        topic=request.topic,
        learner_deadline=request.learner_deadline,
        delivery=request.delivery,
        searched_sources=len(request.sources),
        reviewed_pages=len(records),
        listings=listings,
    )


def _search_items(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        for key in ("results", "items"):
            value = data.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def _scraped_text(data: Any) -> str:
    if isinstance(data, str):
        return data
    if isinstance(data, dict):
        for key in ("content", "markdown", "text"):
            value = data.get(key)
            if isinstance(value, str):
                return value
    return ""


def _ranked_indices(data: Any) -> list[int]:
    values = data.get("results", data) if isinstance(data, dict) else data
    if not isinstance(values, list):
        return []
    ranked: list[int] = []
    for item in values:
        if isinstance(item, int):
            ranked.append(item)
        elif isinstance(item, dict) and isinstance(item.get("index"), int):
            ranked.append(item["index"])
    return ranked

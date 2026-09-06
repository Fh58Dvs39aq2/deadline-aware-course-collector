from datetime import date

from course_collector.course_aggregator import CollectionRequest, collect_courses


class StubBackend:
    def search(self, query: str, max_results: int) -> list[dict[str, str]]:
        domain = query.split("site:", 1)[1]
        return [{"title": domain, "url": f"https://{domain}/course"}]

    def scrape(self, url: str) -> dict[str, str]:
        pace = "self-paced" if "edx.org" in url else "twelve-week cohort"
        return {"content": f"Data literacy course. {pace}. Online exercises."}

    def rerank(self, query: str, candidates: list[str], top_k: int) -> dict[str, object]:
        assert "2026-10-01" in query
        assert "delivery must be online" in query
        return {"results": [{"index": 1}, {"index": 0}]}


def test_deadline_and_delivery_drive_the_educator_report() -> None:
    request = CollectionRequest(
        topic="data literacy",
        sources=["coursera.org", "edx.org"],
        learner_deadline=date(2026, 10, 1),
        delivery="online",
        limit=2,
    )

    report = collect_courses(request, StubBackend())

    assert report.reviewed_pages == 2
    assert [item.source for item in report.listings] == ["edx.org", "coursera.org"]
    assert [item.rank for item in report.listings] == [1, 2]


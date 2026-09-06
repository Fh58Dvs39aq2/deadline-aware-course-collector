from __future__ import annotations

import json
import os
from datetime import date, timedelta

from course_collector.course_aggregator import CollectionRequest, collect_courses
from course_collector.infrai_client import InfraiClient


def main() -> None:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise SystemExit("Set INFRAI_API_KEY before running this command.")
    request = CollectionRequest(
        topic="introductory data literacy",
        sources=["coursera.org", "edx.org"],
        learner_deadline=date.today() + timedelta(days=30),
        delivery="online",
        limit=3,
    )
    with InfraiClient(api_key) as backend:
        report = collect_courses(request, backend)
    print(json.dumps(report.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()


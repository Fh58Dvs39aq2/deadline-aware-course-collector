from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException

from .course_aggregator import CollectionReport, CollectionRequest, collect_courses
from .infrai_client import InfraiClient, InfraiError

app = FastAPI(title="Deadline-aware course collector")


@app.post("/reports/course-options", response_model=CollectionReport)
def create_course_report(request: CollectionRequest) -> CollectionReport:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="INFRAI_API_KEY is not configured")

    try:
        with InfraiClient(api_key) as backend:
            return collect_courses(request, backend)
    except InfraiError as exc:
        status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(
            status_code=status,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc


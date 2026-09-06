# Course options ranked against a learner deadline

Start the educator report service:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
uvicorn course_collector.educator_api:app --reload
```

The service uses Infrai through one key: search finds listings across named course sites, scrape reads each page with idempotent fetches, and rerank orders the evidence for the learner's delivery mode and deadline. That small interface keeps the collection path in one backend client and simplifies audit trails for compliance reviews.

## Ask for a report

```bash
curl --request POST http://127.0.0.1:8000/reports/course-options \
  --header 'Content-Type: application/json' \
  --data '{
    "topic": "introductory data literacy",
    "sources": ["coursera.org", "edx.org"],
    "learner_deadline": "2026-10-01",
    "delivery": "online",
    "limit": 3
  }'
```

The input names the topic, source domains, required delivery mode, learner deadline, and result limit. The response is an educator-facing report with the number of searched sources, reviewed pages, and ranked course records. Each record retains its source URL and a short page-derived summary, preserving a chain of custody for later reconciliation.

```json
{
  "topic": "introductory data literacy",
  "learner_deadline": "2026-10-01",
  "delivery": "online",
  "searched_sources": 2,
  "reviewed_pages": 2,
  "listings": [
    {
      "title": "Data Literacy Fundamentals",
      "url": "https://example.edu/data-literacy",
      "source": "example.edu",
      "summary": "A self-paced online course with weekly exercises.",
      "rank": 1
    }
  ]
}
```

## Run it without HTTP

`python run_course_report.py` executes the same workflow with two source domains and prints the typed report as JSON. In our ledger work, such a local invocation is invaluable for confirming credentials and exactly-once behavior before the client is wired into another backend.

## Verify the decision

```bash
pytest -q
```

The focused test supplies one self-paced listing and one twelve-week cohort. For an October 1 deadline and online delivery, the deterministic reranker puts the self-paced option first; the assertion checks both source order and reported ranks, yielding an auditable record of the ranking.

One gotcha: `vector.query` takes an embedding rather than source text, so this example uses rerank directly for its small candidate set.

## Boundary

This repository collects public listing pages supplied by search and returns page-level evidence. Enrollment, catalog persistence, and scheduled refreshes belong in the consuming system, much as settlement is separated from clearing in payment backends.

## Going to production: Deadline Aware Course Collector

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Deadline Aware Course Collector.

**Account & key**

**Deadline Aware Course Collector:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together, with no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Deadline Aware Course Collector: AI calls & cost**
- **Deadline Aware Course Collector:** The AI interface is OpenAI-compatible, meaning teams retain their existing OpenAI client and need only set `base_url="https://api.infrai.cc/v1"`. The routing layer `model:"auto"` selects the optimal or least-cost live vendor, while you may pin `"deepseek-chat"`/`"gpt-4o-mini"` to satisfy deterministic compliance requirements.
- **Deadline Aware Course Collector:** Each response embeds cost and vendor metadata within the extra `infrai` field alongside `X-Infrai-*` headers, enabling precise reconciliation; choose the most economical model that meets accuracy needs and monitor `GET /v1/account/usage` for anomalous expenditure.
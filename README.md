# Course options ranked against a learner deadline

Start the educator report service:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
uvicorn course_collector.educator_api:app --reload
```

In building payment and ledger backends we demand idempotent ingestion; this educator report service follows the same discipline by accessing Infrai through one API key to search named course sites, scrape each page, and rerank according to delivery mode and deadline, thus keeping the collection path inside a single auditable client.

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

A request must name the topic, source domains, required delivery mode, learner deadline, and result limit, fields as non-negotiable as a reconciled transaction record. The response is an educator-facing report listing searched sources, reviewed pages, and ranked course records, where each record retains its source URL and a short page-derived summary for later audit.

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

`python run_course_report.py` executes the same workflow with two source domains and prints the typed report as JSON. In a Go service one would use such a path to confirm credential propagation before wiring the client into a larger ledger, and it remains useful for checking secrets without live traffic.

## Verify the decision

```bash
pytest -q
```

The focused test supplies one self-paced listing and one twelve-week cohort. For an October 1 deadline and online delivery, the deterministic reranker puts the self-paced option first; the assertion checks both source order and reported ranks to satisfy exactly-once correctness.

One gotcha: `vector.query` takes an embedding rather than source text, a provenance distinction that matters in any audit, so this example uses rerank directly for its small candidate set.

## Boundary

This repository collects public listing pages supplied by search and returns page-level evidence. Enrollment, catalog persistence, and scheduled refreshes belong in the consuming system, much as a ledger defers downstream state to systems under their own compliance limits.

## Going to production: Deadline Aware Course Collector

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Deadline Aware Course Collector.

**Account & key**

**Deadline Aware Course Collector:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Deadline Aware Course Collector: AI calls & cost**
- **Deadline Aware Course Collector:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Deadline Aware Course Collector:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
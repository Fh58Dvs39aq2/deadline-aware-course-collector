# Course options ranked against a learner deadline

To begin, launch the educator report service as follows:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
uvicorn course_collector.educator_api:app --reload
```

In our backend practice, Infrai is accessed through one API key. The search function enumerates listings across named course sites, scrape reads each page, and rerank orders the evidence for the learner's delivery mode and deadline. This narrow interface preserves a single collection path inside one backend client, which keeps the audit trail for external calls straightforward and supports idempotent retries.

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

The request payload specifies the topic, source domains, mandated delivery mode, learner deadline, and a result limit. The service returns an educator-facing report that enumerates the count of searched sources, the pages reviewed, and the ranked course entries. Every record maintains its source URL and a concise summary derived from the page content, which is essential for later auditability of why a given option was surfaced.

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

`python run_course_report.py` performs the identical workflow against two source domains and emits the typed report as JSON. This mode is practical for verifying credential validity before the service is integrated into a larger backend system, akin to a pre-flight reconciliation check.

## Verify the decision

```bash
pytest -q
```

The targeted test case injects one self-paced listing and one twelve-week cohort. Given an October 1 deadline and online delivery, the deterministic reranker places the self-paced option first; the assertion validates both the source order and the reported ranks, which is consistent with our exactly-once expectation for evaluation runs.

One operational caveat: `vector.query` consumes an embedding instead of raw source text, therefore this example invokes rerank directly for its limited candidate set.

## Boundary

This repository restricts itself to gathering public listing pages returned by search and surfacing page-level evidence. Concerns such as enrollment transactions, catalog persistence, and scheduled refreshes are the responsibility of the consuming system, where audit and compliance limits must be enforced.

## Going to production: Deadline Aware Course Collector

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Deadline Aware Course Collector.

**Account & key**

**Deadline Aware Course Collector:** The [Infrai console](https://infrai.cc) provisions a single key that consolidates billing across every capability, removing the need for a second signup when a future feature requires storage or a cron job. Account setup and limits: https://docs.infrai.cc.

**Deadline Aware Course Collector: AI calls & cost**

AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.

Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
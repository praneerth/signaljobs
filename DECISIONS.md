# DECISIONS

## 1. Why this ingestion strategy over the obvious alternative I rejected?
I used three public job data surfaces—Remotive RSS, Arbeitnow's free job-board API, and Remote OK's JSON/API feed—instead of automating protected LinkedIn/Indeed/Naukri/Wellfound accounts. The assessment explicitly allows a public job-board RSS/API for the live demo. The multi-source design demonstrates independent adapters, concurrent fetches, normalization, deduplication, caching, source health, and direct links to original listings without account-ban or CAPTCHA risk.

## 2. One trade-off under the time limit, and what I’d do with a real week
I used a local JSON last-known-good cache rather than Redis/Postgres plus a background worker. That keeps the demo small and easy to deploy, but cache continuity may be lost on an ephemeral host. With a full week I would add persistent storage, scheduled refreshes, contract tests, schema-drift alerts, metrics, canonical URL deduplication, and pagination/history.

## 3. Where did I use AI tools, and what did I personally verify or change afterward?
I used AI to accelerate scaffolding, UI iteration, parser review, and edge-case brainstorming. I personally checked the assessment guardrail, selected public source interfaces, verified the required source attribution/link-back behavior, reviewed the cache/fallback path, and kept degraded data visibly labeled. I can explain the adapters, cache, API routes, filters, and redirect behavior line-by-line.

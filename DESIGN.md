# DESIGN — Multi-source Job Ingestion

## Architecture

Remotive RSS + Arbeitnow API + Remote OK API -> independent adapters -> normalized Job model -> dedupe -> last-known-good cache -> Flask API -> responsive UI.

## Detection surface
Protected job sites can detect automation through browser fingerprints, timing patterns, session inconsistencies, request volume, CAPTCHA, and 403/429 responses.

This demo avoids the adversarial path and uses public feeds/APIs, finite timeouts, bounded retries, an honest User-Agent, and caching.

## Ingestion strategy
Each source has its own adapter and all adapters output the same Job model. Adapters run concurrently. No CAPTCHA solving, stealth fingerprinting, proxy rotation, or authenticated-account scraping is used.

## Resilience
- source-level isolation
- bounded retries
- normalization
- deduplication
- last-known-good cache
- visible live/cached/unavailable state
- health endpoint
- clearly labeled fallback data

## Where I stop
I stop before bypassing CAPTCHAs, rotating identities to defeat rate limits, scraping private/authenticated content without permission, or continuing after a platform clearly prohibits the access pattern.

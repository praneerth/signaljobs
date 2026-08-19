# SignalJobs — Clean Multi-source Part 1 Demo

Clean job aggregation website for the Acdyon Technologies Part 1 challenge.

## Sources
- Remotive public RSS
- Arbeitnow free job-board API
- Remote OK JSON/API

Each card opens the original listing in a new tab.

## Windows
Extract the ZIP and run:

    START_SITE.cmd

Then open:

    http://127.0.0.1:5000

The starter works with your installed Python 3.10+ and creates `.venv` automatically.

## Deployment
Push this folder to GitHub and deploy it to Render. `render.yaml` is already included.

## Resilience
Sources are fetched independently. A failing source uses its last-known-good cache when available. Other live sources continue to render. `/api/health` exposes source-level status.

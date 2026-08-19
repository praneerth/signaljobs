from __future__ import annotations
import json, os, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, jsonify, render_template, request
from sources import Job, SOURCE_FETCHERS, job_to_dict

BASE_DIR = Path(__file__).resolve().parent
CACHE_FILE = BASE_DIR / "data" / "jobs_cache.json"
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "600"))

app = Flask(__name__)
_lock = threading.Lock()
_memory = {"jobs": [], "fetched_at": None, "sources": {}, "mode": "starting"}

def _load_cache():
    if not CACHE_FILE.exists():
        return {"jobs": [], "fetched_at": None, "sources": {}}
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"jobs": [], "fetched_at": None, "sources": {}}

def _save_cache(payload):
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(CACHE_FILE)

def _fresh(value):
    if not value:
        return False
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(value)).total_seconds() < CACHE_TTL_SECONDS
    except Exception:
        return False

def _fallback():
    return json.loads((BASE_DIR / "data" / "sample_jobs.json").read_text(encoding="utf-8"))

def _dedupe(jobs):
    seen, result = set(), []
    for j in jobs:
        key = (j.get("url") or "").strip().lower() or (
            (j.get("title") or "").lower(),
            (j.get("company") or "").lower(),
        )
        if key not in seen:
            seen.add(key)
            result.append(j)
    return result

def refresh(force=False):
    with _lock:
        if not force and _memory["jobs"] and _fresh(_memory["fetched_at"]):
            return dict(_memory)

        previous = _load_cache()
        previous_by_source = {}
        for job in previous.get("jobs", []):
            previous_by_source.setdefault(job.get("source", "Unknown"), []).append(job)

        all_jobs, source_status = [], {}

        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {pool.submit(fetcher): source for source, fetcher in SOURCE_FETCHERS.items()}
            for future in as_completed(futures):
                source = futures[future]
                try:
                    fresh = future.result()
                    if not fresh:
                        raise RuntimeError("source returned zero jobs")
                    data = [job_to_dict(j) for j in fresh]
                    all_jobs.extend(data)
                    source_status[source] = {"mode": "live", "count": len(data), "error": None}
                except Exception as exc:
                    cached = previous_by_source.get(source, [])
                    if cached:
                        all_jobs.extend(cached)
                        source_status[source] = {"mode": "cached", "count": len(cached), "error": str(exc)}
                    else:
                        source_status[source] = {"mode": "unavailable", "count": 0, "error": str(exc)}

        all_jobs = _dedupe(all_jobs)
        if not all_jobs:
            all_jobs, mode = _fallback(), "sample"
        elif all(x["mode"] == "live" for x in source_status.values()):
            mode = "live"
        else:
            mode = "mixed"

        all_jobs.sort(key=lambda j: j.get("published") or "", reverse=True)
        state = {
            "jobs": all_jobs,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "sources": source_status,
            "mode": mode,
        }
        if mode != "sample":
            _save_cache(state)
        _memory.update(state)
        return dict(_memory)

@app.get("/")
def index():
    return render_template("index.html", initial_state=refresh(False))

@app.get("/api/jobs")
def api_jobs():
    state = refresh(request.args.get("refresh") == "1")
    return jsonify({**state, "count": len(state["jobs"])})

@app.get("/api/health")
def health():
    state = refresh(False)
    return jsonify({
        "ok": bool(state["jobs"]),
        "mode": state["mode"],
        "sources": state["sources"],
        "job_count": len(state["jobs"]),
        "fetched_at": state["fetched_at"],
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)

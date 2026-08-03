# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A standalone Python CLI (not a Claude Code skill, does not depend on Claude
Code to run) that manages Facebook content scheduling for one or more pages.
For a chosen page it: reads past-post metrics, builds a posting pattern
(best hours/days, avg posts/day, top-performing content types), sends each
pending image through a configurable AI provider (OpenAI / Gemini /
Anthropic — user's choice, swappable) which decides if the image is usable
and writes the post copy, builds a day-by-day schedule from that pattern,
shows the full plan for human confirmation, then creates scheduled
(unpublished) posts via the Meta Graph API and moves used images to that
page's `basurero/` (trash) folder.

User-facing usage docs already exist and should stay in sync with behavior
changes: `GUIA_USO.md` (full guide), `AGREGAR_PAGINA.md` (onboarding a new
page), `EJECUTAR.md` (run walkthrough + troubleshooting table).

## Commands

```
# create/recreate the venv and install deps
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt

# run the agent
.venv\Scripts\python.exe main.py

# syntax-check everything (no test suite exists yet)
.venv\Scripts\python.exe -m py_compile main.py config.py core/*.py ai_providers/*.py facebook/*.py
```

There is no automated test suite. Verification so far has been manual
smoke tests: unit-level checks per module (`config`, `core.metrics`,
`core.scheduler`, `core.images`, `ai_providers.base._parse_response`) plus
one full dry run of `main.main()` with `config.get_ai_config`,
`config.get_page_credentials`, `main.get_provider`, and `main.graph_api`
monkeypatched to fakes (fed via `sys.stdin = io.StringIO(...)`) so no real
network/API calls happen. When changing `main.py`'s control flow, prefer
re-running that kind of harness over trusting a read-through.

## Architecture

**Per-page data lives on disk, not in a database.** Each Facebook page is a
folder under `paginas/<Page Name>/` with a fixed shape:
- `lineamientos.md` — freeform content guidelines for that page, injected
  verbatim into the AI prompt (see `ai_providers/base.py::_build_prompt`)
- `imagenes/` — pending images (queue, consumed in filesystem sort order)
- `metricas/` — user-dropped CSV/XLSX exports (Meta Business Suite format,
  columns not guaranteed) read by `core/metrics.py`
- `basurero/` — where images land after a *successful* schedule call;
  images the AI rejects, or whose FB call fails, are left in `imagenes/`

**Credentials are derived from the folder name, not hardcoded.**
`config.sanitize_prefix(page_name)` uppercases the folder name and
collapses any non-alphanumeric run to `_`, giving the expected `.env`
variable prefix (e.g. `Mundo Enigma` → `MUNDO_ENIGMA_FB_PAGE_ID` /
`MUNDO_ENIGMA_FB_ACCESS_TOKEN`). `config.get_page_credentials()` /
`config.get_ai_config()` read these from `.env` and, if missing, prompt via
`input()` and persist with `dotenv.set_key` — this interactive
fill-in-and-save behavior is the mechanism by which onboarding a new page
needs no code changes, only a new folder.

**AI providers are a template-method adapter, not independent
implementations.** `ai_providers/base.py::AIProvider` owns prompt
construction (`_build_prompt`) and response parsing (`_parse_response`);
each concrete provider (`openai_provider.py`, `gemini_provider.py`,
`anthropic_provider.py`) only implements `_call_model(image_path, prompt)`
— one HTTP call via `requests`, no SDKs. The model is required to reply in
a fixed `USABLE: SI/NO` / `COPY: ...` / `RAZON: ...` text block; `_parse_response`
extracts it with regex. Because `COPY` can be multi-line, the regex uses
`[ \t]*` (not `\s*`) right after `COPY:` — using `\s*` there previously ate
the newline before `RAZON:` and caused empty-copy responses to swallow the
`RAZON:` line into `copy`. Keep that distinction if touching this regex.
New providers register in `ai_providers/__init__.py::get_provider` and only
need `_call_model`.

**Scheduling is pattern-weighted randomness, not a fixed cadence.**
`core/metrics.py::build_pattern` turns whatever columns it can recognize
(bilingual header matching in `COLUMN_CANDIDATES`, normalized via
`unicodedata`) into `{best_hours, best_weekdays, avg_posts_per_day,
top_types}`, defaulting to a hardcoded pattern when there's no usable
history. `core/scheduler.py::generate_schedule` walks forward day by day
from the user-given start date, picking a post count per day (skewed up on
`best_weekdays`, always ≥1) and per-post times (skewed toward
`best_hours`), stopping when it runs out of accepted images or hits
`max_days` — whichever first. `max_days` comes from `.env`'s
`MAX_SCHEDULE_DAYS`, clamped in `config.get_max_schedule_days()` to Meta's
real 75-day scheduling ceiling (`facebook/graph_api.py::MAX_DAYS_AHEAD`);
the API layer independently re-validates the 10-minute-to-75-day window in
`_validate_schedule_time` before every call, so both layers must be kept
consistent if that limit ever changes.

**`main.py` is a linear orchestration script with one deliberate safety
gate:** after building the full plan it prints every (image, datetime,
copy) and requires an explicit "si" before any Graph API call is made or
any image is moved — do not collapse this into an unconfirmed auto-run.
Note the import styles matter for testing/monkeypatching: `config` and
`graph_api` (via `from facebook import graph_api`) are used as module
references so patching their attributes works, whereas `get_provider` is
imported by name (`from ai_providers import get_provider`) so tests must
patch `main.get_provider`, not `ai_providers.get_provider`.

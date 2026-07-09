# Candidate Intelligence Engine

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-88%20passing-brightgreen.svg)](#tests)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/UI-Next.js%2016-black.svg)](https://nextjs.org/)
[![Pydantic](https://img.shields.io/badge/models-Pydantic%20v2-e92063.svg)](https://docs.pydantic.dev/)

> **Author:** [vijayshree](https://github.com/vijayshreepathak)  
> **Email:** [vijayshree9646@gmail.com](mailto:vijayshree9646@gmail.com)  
> **LinkedIn:** [linkedin.com/in/vijayshreevaibhav](https://www.linkedin.com/in/vijayshreevaibhav)  
> **Repository:** [github.com/vijayshreepathak/candidate-intelligence-engine](https://github.com/vijayshreepathak/candidate-intelligence-engine)

A production-oriented **multi-source candidate data transformation engine** that ingests heterogeneous recruiting inputs, resolves identity across sources, merges conflicting values with explainable policies, and exports a canonical candidate profile with full provenance and confidence scoring.

---

## Table of Contents

- [Quick Start](#quick-start)
- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Pipeline Flow](#pipeline-flow)
- [Merge Strategies](#merge-strategies)
- [Confidence Scoring](#confidence-scoring)
- [Provenance Tracking](#provenance-tracking)
- [Normalization](#normalization)
- [Validation](#validation)
- [Export](#export)
- [Project Structure](#project-structure)
- [Running Locally](#running-locally)
- [Screenshots](#screenshots)
- [Design Decisions](#design-decisions)
- [Deterministic Outputs](#deterministic-outputs)
- [Extending to Real ATS APIs](#extending-to-real-ats-apis)
- [Future Improvements](#future-improvements)
- [Tests](#tests)
- [License](#license)

---

## Quick Start

**Two ways to run:** command line (CLI) or browser (Web UI). First-time setup takes about 2 minutes.

### 1. One-time setup

Open a terminal in the project folder (`candidate-transformer`):

**Windows (PowerShell)**

```powershell
cd candidate-transformer
python -m venv .venv
.\.venv\Scripts\pip install -e ".[dev]"
python scripts/generate_sample_pdf.py
cd web; npm install; cd ..
```

**macOS / Linux**

```bash
cd candidate-transformer
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python scripts/generate_sample_pdf.py
cd web && npm install && cd ..
```

### 2. Run with the Web UI (recommended)

You need **two terminals**, both in the `candidate-transformer` folder.

| Terminal | Command | What it does |
|----------|---------|--------------|
| **1** | `.\scripts\run.ps1 -Command api` | Starts the API on port **8000** |
| **2** | `.\scripts\run.ps1 -Command web` | Starts the UI on port **3000** |

On macOS/Linux, use:

```bash
# Terminal 1
.venv/bin/python -m uvicorn candidate_transformer.api.server:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2
cd web && npm run dev
```

Then open **http://localhost:3000** in your browser.

**In the UI:**

1. **Sources** — leave `default.json` selected, check all 5 sample inputs, click **Run Pipeline**
2. **Extraction** — pick a file and click **Inspect** to see raw extracted fields
3. **Merge** — view the pipeline DAG and merge decisions
4. **Explain** — choose a field (e.g. `primary_email`) and click **Explain**
5. **Validate** — click **Validate** (should show 8/8 checks passed)
6. **Export** — preview and download the JSON output

Wait until Terminal 1 shows `Uvicorn running` and Terminal 2 shows `Ready` before opening the browser.

### 3. Run from the command line (no UI)

Single command — processes all sample inputs and writes JSON:

**Windows**

```powershell
.\scripts\run.ps1 -Command run
```

**macOS / Linux**

```bash
transform run --inputs examples/sample_inputs --config examples/configs/default.json --output examples/sample_outputs/default_output.json
```

Output file: `examples/sample_outputs/default_output.json`

### 4. Verify everything works

```powershell
.\scripts\run.ps1 -Command test
```

You should see **88 tests passed**.

### Troubleshooting

| Problem | Fix |
|---------|-----|
| `API Offline` in the UI | Start Terminal 1 (`api`) first; confirm http://localhost:8000/api/health returns `{"status":"ok"}` |
| Port 8000 or 3000 already in use | Stop the other process or change the port in `scripts/run.ps1` / `web/package.json` |
| `resume_sarah_chen.pdf` missing | Run `python scripts/generate_sample_pdf.py` |
| PowerShell `\` line continuation errors | Use one line per command, or use `.\scripts\run.ps1` shortcuts |
| `transform` not found | Activate venv or use `.\.venv\Scripts\transform.exe` on Windows |

---

## Project Overview

Recruiting teams collect candidate data from many systems — ATS exports, spreadsheets, GitHub profiles, resumes, and free-text notes. Each source uses different schemas, naming conventions, and levels of trust.

**Candidate Intelligence Engine** solves this by:

1. **Extracting** structured fields from each source via pluggable connectors
2. **Normalizing** values to canonical formats (E.164 phones, ISO country codes, skill synonyms)
3. **Resolving identity** to group records belonging to the same person
4. **Merging** conflicting values using configurable, explainable strategies
5. **Projecting** output shape at runtime via JSON configuration
6. **Tracking provenance** so every exported field is auditable
7. **Scoring confidence** with transparent, formula-based metrics

The same inputs always produce the same output. No randomness, no black-box ML.

---

## Problem Statement

| Challenge | How This Project Addresses It |
|-----------|-------------------------------|
| Heterogeneous source formats | Connector layer isolates format parsing from downstream logic |
| Duplicate/conflicting records | Identity resolution groups records; merge engine resolves conflicts |
| Inconsistent field values (`JS` vs `JavaScript`, `USA` vs `US`) | Normalizer registry with synonym maps and fuzzy matching |
| Lack of auditability | Provenance records with source, method, chain, and confidence |
| Different consumers need different output shapes | Projection engine driven by JSON config — no code changes |
| Untrusted or partial sources | Graceful degradation; strict validation drops malformed data |

---

## Features

### Data Sources (Implemented)

| Source | Connector | Sample Input |
|--------|-----------|--------------|
| ATS JSON | `ats_json` | `examples/sample_inputs/ats_candidate.json` |
| Recruiter CSV | `recruiter_csv` | `examples/sample_inputs/recruiter.csv` |
| GitHub API (cached fixture) | `github_api` | `examples/sample_inputs/github_schen-dev.json` |
| Resume PDF | `resume_pdf` | `examples/sample_inputs/resume_sarah_chen.pdf` |
| Recruiter notes | `recruiter_notes` | `examples/sample_inputs/recruiter_notes.txt` |

### Core Capabilities

- **Parallel source extraction** with auto-detected connectors
- **Rule-based identity resolution** (email, phone, name matching via union-find)
- **Policy-driven merge engine** with per-field strategies
- **Runtime projection** — `default.json`, `minimal.json`, `recruiter.json`, `github_only.json`
- **Explainability** — CLI and API expose winning source, merge strategy, and reason per field
- **Skills union merge visualization** — per-skill provenance, agreement counts, category grouping
- **Config validation checklist** — 8 automated checks before export
- **Output validation** — E.164 phones, ISO-3166 Alpha-2 country codes, `YYYY-MM` dates
- **CLI** — 8 commands for run, validate, explain, inspect, visualize, diff, benchmark
- **Web UI** — workflow: Sources → Extraction → Merge → Explain → Validate → Export
- **REST API** — FastAPI backend powering the UI and programmatic access

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.11+ (tested on 3.13) |
| Models / validation | Pydantic v2, jsonschema |
| CLI | Typer + Rich |
| API | FastAPI + Uvicorn |
| Web UI | Next.js 16, React, Tailwind CSS, Framer Motion, Recharts |
| Normalization | phonenumbers, pycountry, RapidFuzz, PyMuPDF |
| Testing | pytest (88 tests: unit, integration, golden) |

---

## Architecture

### System Diagram

```mermaid
flowchart LR
    subgraph sources [Candidate Sources]
        ATS[ATS JSON]
        CSV[Recruiter CSV]
        GH[GitHub Fixture]
        PDF[Resume PDF]
        NOTES[Recruiter Notes]
    end

    subgraph adapters [Source Adapters]
        CONN[Connector Registry]
    end

    subgraph pipeline [Processing Pipeline]
        EXT[Extraction]
        NORM[Normalization]
        CANON[Canonical Candidate]
        MERGE[Merge Engine]
        CONF[Confidence Engine]
        PROV[Provenance]
        VAL[Validation]
    end

    EXP[Export]

    ATS --> CONN
    CSV --> CONN
    GH --> CONN
    PDF --> CONN
    NOTES --> CONN

    CONN --> EXT
    EXT --> NORM
    NORM --> CANON
    CANON --> MERGE
    MERGE --> CONF
    CONF --> PROV
    PROV --> VAL
    VAL --> EXP
```

> **Note:** Identity resolution and runtime projection sit between normalization/merge and export in the full implementation. Connectors produce `ExtractedCandidate`; the merge engine produces `CanonicalCandidate`; the projection engine shapes final JSON output.

### Detailed Pipeline (Implementation)

```mermaid
flowchart TB
    S[Sources] --> C[Connectors]
    C --> E[Extraction]
    E --> N[Normalization]
    N --> I[Identity Resolution]
    I --> M[Merge Engine]
    M --> CO[Confidence Engine]
    CO --> P[Provenance Engine]
    P --> PR[Projection Engine]
    PR --> V[Validation]
    V --> O[Output JSON]
```

### User Workflow (Web UI)

```mermaid
sequenceDiagram
    actor User
    participant Pipeline
    participant Extraction
    participant Merge
    participant Explain
    participant Validate
    participant Export

    User->>Pipeline: Select config and inputs
    User->>Pipeline: Run Pipeline
    Pipeline->>Extraction: Inspect per-source fields
    Extraction-->>User: Extraction confidence per field
    Pipeline->>Merge: Visualize merge decisions
    Merge-->>User: DAG, union skills, merge summary
    User->>Explain: Explain field value
    Explain-->>User: Winning source, strategy, provenance
    User->>Validate: Run config checklist
    Validate-->>User: 8/8 checks passed
    User->>Export: Download projected JSON
    Export-->>User: Canonical output with provenance
```

---

## Pipeline Flow

| Stage | Responsibility |
|-------|----------------|
| **Connectors** | Detect file type, parse raw input, emit `ExtractedCandidate` |
| **Extraction** | Pull named fields with per-field extraction confidence |
| **Normalization** | Transform raw values via pluggable normalizers (email, phone, skill, date, country) |
| **Identity Resolution** | Group extractions belonging to the same person (email/phone/name rules) |
| **Merge Engine** | Apply per-field merge strategy; record `MergeDecision` audit trail |
| **Confidence Engine** | Compute field-level and overall confidence scores |
| **Provenance Engine** | Record source, method, transformation chain for every field |
| **Projection Engine** | Map canonical model to output JSON per runtime config |
| **Validation** | Validate config schema and output compliance |
| **Output** | Write JSON file or return via API |

---

## Merge Strategies

Each canonical field uses a configured strategy. Defaults are defined in `mergers/engine.py`.

### Highest Source Priority

Selects the value from the source with the highest configured weight.

- **Used for:** `full_name`, `headline`, `current_company`, `title`
- **Example:** ATS JSON (weight 0.95) wins over recruiter notes (weight 0.55)
- **Semantics:** One winner; losers are recorded in `candidates_considered`

### Highest Confidence

Selects the value with the highest computed confidence (extraction confidence × source weight).

- **Used for:** `phones`, `location`, `years_experience`
- **Example:** E.164-normalized phone from ATS beats unnormalized CSV entry
- **Semantics:** One winner based on score, not just source type

### Union

Retains all valid unique values after normalization and deduplication.

- **Used for:** `emails`, `skills`, `links`
- **Example:** Skills from ATS, GitHub, and resume are canonicalized (`AWS` → `Amazon Web Services`) and merged into one deduplicated list
- **Semantics:** No winner/loser — values are **Included**, **Duplicate**, or **Filtered**
- **Skills UI:** Per-skill provenance, cross-source agreement bars, category grouping

### Timeline Merge

Merges work experience entries by company/title key, preserving chronological order.

- **Used for:** `experience`
- **Example:** Duplicate job entries from ATS and resume are deduplicated; dates normalized to `YYYY-MM`
- **Current jobs:** `end_date = null`, `is_current = true` (not `"present"`)

### Merge Institutions (Education)

Deduplicates education entries by institution name with strict validation.

- **Used for:** `education`
- **Malformed entries** (e.g. `"Unknown"`, tech keywords in institution names) are dropped

---

## Confidence Scoring

Three confidence labels appear in the UI and explain output:

| Label | Where | Meaning |
|-------|-------|---------|
| **Extraction Confidence** | Extraction step | Score assigned by the connector at parse time |
| **Field Confidence** | Merge, Explain, Export | Post-merge confidence for a specific field |
| **Overall Confidence** | Pipeline summary | Mean of critical field confidences |

### Field Confidence Formula

```
score = max_source_weight × 0.40
      + cross_source_agreement × 0.25
      + validation_score × 0.20
      + completeness × 0.15
```

If normalization fails, the score is multiplied by `0.8`.

### Overall Confidence

Average of field confidence scores for populated critical fields (`full_name`, `emails`, `phones`, `skills`).

### Source Weights (Default)

| Source | Weight |
|--------|--------|
| ATS JSON | 0.95 |
| Recruiter CSV | 0.90 |
| GitHub API | 0.82 |
| Resume PDF | 0.78 |
| Recruiter Notes | 0.55 |

Weights are configurable in projection JSON config.

---

## Provenance Tracking

Every exported field can include a provenance record:

```json
{
  "field": "skills",
  "value": "Python",
  "source": "ats_json",
  "sources": ["ats_json", "github_api", "recruiter_csv"],
  "agreement_count": 3,
  "method": "merge_union",
  "confidence": 0.9025,
  "pipeline_chain": ["extraction", "normalize:skill", "merge_union"],
  "normalization_steps": ["normalize:skill"]
}
```

### What Is Recorded

| Attribute | Description |
|-----------|-------------|
| `field` | Canonical field name |
| `value` | Final merged/normalized value |
| `source` | Primary contributing source |
| `sources` | All contributing sources (compressed for skills) |
| `method` | Merge or normalization method |
| `confidence` | Field confidence at time of record |
| `pipeline_chain` | Ordered transformation steps |

Provenance covers: `full_name`, `emails`, `phones`, `headline`, `skills`, `experience`, `education`, `location`, `links`, `years_experience`.

Toggle via `"include_provenance": true` in projection config.

---

## Normalization

Normalization runs through a **registry of pluggable normalizers** with LRU caching.

| Normalizer | Input Examples | Output |
|------------|----------------|--------|
| **Email** | `Sarah.Chen@TechCorp.com` | `sarah.chen@techcorp.com` |
| **Phone** | `415-555-0142` | `+14155550142` (E.164) |
| **Skill** | `AWS`, `api`, `JS` | `Amazon Web Services`, `REST API`, `JavaScript` |
| **Country** | `United States`, `USA` | `US` (ISO-3166 Alpha-2) |
| **Date** | `present`, `2020/03` | `null` + `is_current: true`, `2020-03` |
| **URL / GitHub** | `schen-dev` | `https://github.com/schen-dev` |
| **Location** | `San Francisco, CA, USA` | `{ city, region, country_code, raw }` |

### Skill Canonicalization

- Static synonym dictionary (`SKILL_SYNONYMS`)
- RapidFuzz fuzzy matching (threshold 85) for near-matches
- Noise filter removes section headers (`Dashboard`, `Experience`, etc.)
- Case-insensitive deduplication with preserved canonical casing

### Education Validation

Strict rules reject malformed institutions before merge — wrong data is worse than null.

---

## Validation

### Config Validation (8-Check Checklist)

| Check | Validates |
|-------|-----------|
| Config Schema | Version and fields present |
| Required Fields | `on_missing=error` fields have source paths |
| Projection Mapping | Every field has a `from` path |
| Output Types | All fields declare types |
| Missing Field Policy | Default `on_missing` is valid |
| Canonical Paths | Paths reference canonical model |
| Normalization Rules | Recognized normalizer names |
| Final JSON Schema | Full config passes validation engine |

### Output Validation

- Phones in E.164 format
- `country_code` as ISO-3166 Alpha-2
- Dates as `YYYY-MM`
- No duplicate skills or emails
- No `"Unknown"` education institutions in output
- Canonical skill names only

---

## Export

### CLI Export

```bash
transform run \
  --inputs examples/sample_inputs \
  --config examples/configs/default.json \
  --output examples/sample_outputs/default_output.json
```

### Projection Configs

| Config | Purpose |
|--------|---------|
| `default.json` | Full profile with provenance and confidence |
| `minimal.json` | ID, name, email only (renamed fields) |
| `recruiter.json` | Recruiter-friendly field selection |
| `github_only.json` | GitHub-sourced fields only |

### Sample Output (Default Config)

```json
{
  "candidate_id": "01b704c0fb80108b",
  "full_name": "Sarah Chen",
  "primary_email": "sarah.chen@techcorp.com",
  "primary_phone": "+14155550142",
  "location": {
    "city": "San Francisco",
    "region": "CA",
    "country_code": "US",
    "raw": "San Francisco, California, United States"
  },
  "skills": ["Python", "JavaScript", "React", "Amazon Web Services", "Kubernetes"],
  "overall_confidence": 0.780,
  "provenance": [ "..."]
}
```

Full sample: [`examples/sample_outputs/default_output.json`](examples/sample_outputs/default_output.json)

### Web Export

The **Export** step in the UI provides JSON preview (table/tree views), copy-to-clipboard, and download.

---

## Project Structure

```
candidate-intelligence-engine/
├── examples/
│   ├── configs/              # Runtime projection configs
│   ├── sample_inputs/        # Demo input files (5 sources)
│   └── sample_outputs/       # Generated JSON outputs
├── src/candidate_transformer/
│   ├── api/                  # FastAPI REST server
│   ├── cli/                  # Typer CLI (8 commands)
│   ├── confidence/           # Confidence scoring engine
│   ├── connectors/           # Source adapters
│   │   ├── ats/              # ATS JSON connector
│   │   ├── csv/              # Recruiter CSV connector
│   │   ├── github/           # GitHub API connector
│   │   ├── resume/           # PDF resume connector
│   │   └── notes/            # Recruiter notes connector
│   ├── core/                 # Pipeline orchestrator
│   ├── explain/              # Explainability field mapper
│   ├── identity/             # Identity resolution engine
│   ├── mergers/              # Merge engine + skill categories
│   ├── models/               # Pydantic domain models
│   ├── normalizers/          # Email, phone, skill, date, country, URL
│   ├── projection/           # Config-driven output shaping
│   ├── provenance/           # Provenance tracking engine
│   ├── validators/           # Config and output validation
│   └── utils/                # Shared utilities
├── tests/
│   ├── unit/                 # Normalizers, merge, projection, connectors
│   ├── integration/          # Full pipeline tests
│   └── golden/               # Deterministic regression tests
├── web/                      # Next.js workflow UI
├── docs/                     # Architecture and design decisions
└── scripts/                  # run.ps1 helper, sample PDF generator
```

---

## Running Locally

Full setup and troubleshooting are in [Quick Start](#quick-start). This section lists all CLI commands.

### Prerequisites

- **Python 3.11+** (required)
- **Node.js 18+** (only for the web UI)

### Install

Same as [Quick Start — one-time setup](#1-one-time-setup).

### Web UI

| Step | Action |
|------|--------|
| 1 | Terminal 1: `.\scripts\run.ps1 -Command api` |
| 2 | Terminal 2: `.\scripts\run.ps1 -Command web` |
| 3 | Browser: **http://localhost:3000** |
| 4 | Click **Run Pipeline** on the Sources step |

Workflow: **Sources → Extraction → Merge → Explain → Validate → Export**

### CLI commands

**Windows** — use `.\scripts\run.ps1 -Command <name>` or `.\.venv\Scripts\transform.exe`:

```powershell
.\scripts\run.ps1 -Command run
.\scripts\run.ps1 -Command validate
.\scripts\run.ps1 -Command explain -Field primary_email
.\scripts\run.ps1 -Command inspect -InputFile ats_candidate.json
.\scripts\run.ps1 -Command visualize
.\scripts\run.ps1 -Command diff
.\scripts\run.ps1 -Command benchmark
.\scripts\run.ps1 -Command test
```

**macOS / Linux** — activate venv, then use `transform`:

```bash
transform run --inputs examples/sample_inputs --config examples/configs/default.json --output examples/sample_outputs/default_output.json
transform validate -c examples/configs/default.json
transform explain -i examples/sample_inputs -c examples/configs/default.json -f primary_email
transform inspect --input examples/sample_inputs/ats_candidate.json
transform visualize -i examples/sample_inputs -c examples/configs/default.json
transform diff -i examples/sample_inputs -c examples/configs/default.json
transform benchmark -i examples/sample_inputs -c examples/configs/default.json
pytest
```

### Projection configs

| Config | Use case |
|--------|----------|
| `examples/configs/default.json` | Full profile + provenance |
| `examples/configs/minimal.json` | ID, name, email only |
| `examples/configs/recruiter.json` | Recruiter-friendly fields |
| `examples/configs/github_only.json` | GitHub-sourced fields only |

Pass a different config: `.\scripts\run.ps1 -Command run -Config examples\configs\minimal.json -Output examples\sample_outputs\minimal_output.json`

---

## Screenshots

Walkthrough of the web UI at **http://localhost:3000** — six workflow steps from source selection to JSON export.

### 1 · Sources — Configure & Run

Select `default.json`, enable all five sample inputs (ATS, CSV, GitHub, PDF, notes), and start the pipeline.

| | |
|---|---|
| ![Configure sources and select inputs](docs/screenshots/01-sources-config.jpeg) | ![Pipeline results with confidence metrics](docs/screenshots/02-sources-results.jpeg) |
| **Configure** — projection config + 5/5 inputs checked | **Results** — 1 processed, 78% overall confidence, 26ms |

---

### 2 · Extraction — Inspect Raw Fields

Pick any source file to see per-field values and **Extraction Confidence** before merge.

![Extraction inspector for ATS JSON](docs/screenshots/04-extraction-inspector.jpeg)

*13 fields from `ats_candidate.json` — name, emails, phones, company, title at 95% extraction confidence.*

---

### 3 · Merge — DAG & Skills Union

Interactive pipeline DAG plus per-skill union merge with agreement bars and low-confidence warnings.

| | |
|---|---|
| ![Pipeline DAG with extraction layer detail](docs/screenshots/05-merge-dag.jpeg) | ![Skills union merge summary and per-skill cards](docs/screenshots/03-merge-skills-panel.jpeg) |
| **DAG** — 11 pipeline layers, hover for stage details | **Skills panel** — 49 extracted → 26 canonical, per-skill sources |

![Per-skill cross-source agreement for Python and JavaScript](docs/screenshots/06-merge-skills-agreement.jpeg)

*Union merge — no winner/loser; Python & JavaScript confirmed by 4/5 sources at 90% confidence.*

---

### 4 · Explain — Field Provenance

Choose any field to see winning source, merge strategy, normalization steps, and alternatives.

| | |
|---|---|
| ![Explain primary_email with winning source](docs/screenshots/07-explain-field.jpeg) | ![Provenance chain and field confidence](docs/screenshots/08-explain-provenance.jpeg) |
| **Field summary** — `ats_json` wins (weight 0.95 > 0.90) | **Audit trail** — `extraction → normalize:email → merge_union` |

---

### 5 · Validate — Config Checklist

One-click validation runs 8 checks on projection config and schema compliance.

![Validate config 8/8 checks passed](docs/screenshots/09-validate-checklist.jpeg)

*Config schema, mapping, types, missing-field policy, normalizers — all green.*

---

### 6 · Export — Download Canonical JSON

Preview merged output as JSON, table, or tree; copy or download the final profile.

| | |
|---|---|
| ![Export JSON view with full candidate profile](docs/screenshots/10-export-json.jpeg) | ![Export tree view with nested location](docs/screenshots/11-export-tree.jpeg) |
| **JSON** — skills, location (`country_code: US`), provenance | **Tree** — nested fields, searchable, E.164 phone |

---

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Layered architecture** | Each pipeline stage has one responsibility; connectors swap without touching merge logic |
| **Pydantic v2 models** | Type safety between layers; no raw dicts in the hot path |
| **Policy-driven merge** | Per-field strategies match real MDM authority rules |
| **Deterministic skill matching** | Synonym map + RapidFuzz instead of ML — explainable and reproducible |
| **Runtime projection** | Output shape is a deployment concern, not a code change |
| **Provenance as first-class data** | Audit trails required for production candidate systems |
| **Parallel extraction** | Independent sources parsed concurrently via thread pool |
| **Strict education validation** | Drop malformed entries rather than emit `"Unknown"` |
| **Fixture-based GitHub** | Cached JSON keeps demos offline and deterministic |

See [`docs/decisions.md`](docs/decisions.md) and [`docs/architecture.md`](docs/architecture.md) for full detail.

---

## Deterministic Outputs

| Guarantee | Implementation |
|-----------|----------------|
| Same inputs → same output | Golden tests verify identical `candidate_id`, emails, skills across re-runs |
| Every field traceable | Provenance records with source, method, and transformation chain |
| No randomness | Fixed confidence formula; deterministic fuzzy matching thresholds |
| Reproducible demos | GitHub data uses cached fixture, not live API calls |

---

## Extending to Real ATS APIs

The connector layer is the **only** place that knows about source format. Downstream pipeline logic operates on `ExtractedCandidate` — a normalized internal model.

To swap fixture files for live APIs:

```
Greenhouse API  ──►  GreenhouseConnector.extract()  ──►  ExtractedCandidate
Lever API       ──►  LeverConnector.extract()       ──►  ExtractedCandidate
Workday API     ──►  WorkdayConnector.extract()     ──►  ExtractedCandidate
GitHub REST API ──►  GitHubConnector.extract()      ──►  ExtractedCandidate
```

**No changes required** to normalization, identity resolution, merge, confidence, provenance, projection, or validation.

Implementation pattern:

1. Subclass `BaseConnector` in `connectors/base.py`
2. Implement `extract()` returning `ExtractionResult`
3. Register in `ConnectorRegistry`
4. Map API response fields to standard `ExtractedField` names

Existing connectors (`ats/json_connector.py`, `github/api_connector.py`) demonstrate this pattern using local fixtures today.

---

## Future Improvements

| Area | Enhancement |
|------|-------------|
| **Connectors** | Live Greenhouse, Lever, Workday API integrations |
| **Resume parsing** | NLP-based extraction beyond regex (spaCy / layout-aware PDF) |
| **Identity resolution** | Probabilistic record linkage with explainable match scores |
| **Merge policies** | Per-tenant policy configs loaded from database |
| **Streaming** | Kafka/Pub-Sub ingestion for high-volume pipelines |
| **Observability** | OpenTelemetry traces across pipeline stages |
| **LinkedIn** | Requires licensed API or approved data provider |
| **ML skills taxonomy** | ESCO / O*NET mapping on top of canonical skills |

---

## Tests

```bash
pytest                    # 88 tests
.\scripts\run.ps1 -Command test   # Windows
```

| Suite | Covers |
|-------|--------|
| **Unit** | Normalizers, merge engine, projection, identity, connectors, skills union viz, validate API |
| **Integration** | Full pipeline, provenance, confidence, malformed inputs |
| **Golden** | Deterministic output regression, E.164 phones, config variants |

Edge cases tested: malformed inputs, missing files, cross-source conflicts, config validation errors, education junk filtering, ISO country codes, skill deduplication.

---

## License

MIT © [vijayshree](https://github.com/vijayshreepathak)

**Contact:** [vijayshree9646@gmail.com](mailto:vijayshree9646@gmail.com) · [LinkedIn](https://www.linkedin.com/in/vijayshreevaibhav)

---

<p align="center">
  Built with Python, FastAPI, and Next.js ·
  <a href="https://github.com/vijayshreepathak/candidate-intelligence-engine">View on GitHub</a>
</p>

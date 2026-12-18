# Covenant Conflict Resolver

Resolves conflicting covenant terms across credit documents and returns cited values, rejected candidates, and measured abstention.

Status: Working prototype. Stack: Python, SQLite, FastAPI optional.

## System Architecture

```text
Synthetic Source Pack
  |
  v
Ingest With Source Spans
  |
  +------------------------------+
  |                              |
  v                              v
Structured Extraction      Hybrid Retrieval
  |                              |
  v                              v
Covenant Records           Candidate Evidence
  |                              |
  +--------------+---------------+
                 |
                 v
        Conflict Resolver
                 |
                 v
     Accepted Value Plus Rejected Values
                 |
                 v
        Headroom Calculator
                 |
                 v
         Claim Verifier
                 |
                 v
   Answer With Citations or Abstention
```

Retrieval finds candidate evidence. Deterministic rules decide trust. A calculator computes headroom. A verifier checks each numeric claim against an exact source span before an answer ships.

## Core Capabilities

* **Field aware authority**: The credit agreement and amendments govern the covenant limit, while the compliance certificate governs the reported actual value.
* **Hard filters before scoring**: Wrong borrower, wrong period, wrong definition, and future effective amendments get removed before any score is computed.
* **Point in time answers**: Query date controls which amendment governs, so a limit question for 2024 returns the original agreement value.
* **Rejected candidate audit**: Every response lists rejected values with reasons covering supersession, period mismatch, definition mismatch, and lower authority.
* **Abstention on ties**: Equal authority sources with different values return an abstention for human review instead of a guessed number.
* **Hybrid retrieval**: BM25 and TF IDF cosine rankings fuse through reciprocal rank fusion, with borrower filtering applied in baseline comparisons.
* **Offline benchmark**: The full suite runs with the Python standard library, a fixed seed, and no API key.

## Tech Stack

| Layer | Choice | Reason |
|---|---|---|
| Language | Python 3.11 plus | Standard library core keeps runs reproducible |
| Retrieval | BM25 plus TF IDF | Exact terms and paraphrased wording both rank |
| Storage | SQLite | Records and citations persist with zero setup |
| API | FastAPI optional extra | Typed request models for service use |
| Tests | unittest | Sixteen tests run with no downloads |
| Data | Synthetic fixtures | Planted conflicts carry known ground truth |

## Quickstart

### Prerequisites

Python 3.11 or later. No API key and no network access are required for the core system, tests, or benchmark.

### Local Setup

```bash
git clone https://github.com/stack-overflow-survivor/credit-covenant-resolver.git
cd credit-covenant-resolver
python3 data/generate_fixtures.py
PYTHONPATH=src python3 -m unittest discover -s tests
python3 evals/run_benchmark.py
PYTHONPATH=src python3 -m covenant_resolver.cli "What is covenant headroom for Northwind Software for period ending 2026-03-31?"
```

### API Server

```bash
pip install -e ".[api]"
PYTHONPATH=src uvicorn covenant_resolver.api:app --reload
```

## Benchmarks and Evaluation

The synthetic credit file holds 24 borrowers, 156 documents, 192 extracted records, 984 chunks, and 96 questions. Answered questions total 72. Abstention questions total 24 and cover unsupported covenants plus tied compliance certificates.

Each borrower file plants the same conflict pattern with different values. An amendment tightens the limit, a future amendment is not yet effective, a borrower deck repeats the stale limit, an email floats an unapproved waiver, an internal memo uses an alternate EBITDA definition, and a prior quarter certificate offers a wrong period actual value.

| Variant | Conflict Accuracy | Citation Precision | Abstention Recall | False Answer Rate | p95 Latency |
|---|---|---|---|---|---|
| Vector only | 25.0 percent | 12.5 percent | 79.2 percent | 20.8 percent | 9.8 ms |
| BM25 only | 25.0 percent | 0.0 percent | 95.8 percent | 4.2 percent | 9.1 ms |
| Hybrid with no resolver | 25.0 percent | 12.5 percent | 95.8 percent | 4.2 percent | 10.1 ms |
| Full system | 100.0 percent | 100.0 percent | 100.0 percent | 0.0 percent | 6.0 ms |

Retrieval only variants answer from the top ranked chunk, so short stale decks and waiver emails beat governing documents. The full system wins on this fixture because authority rules, hard filters, and abstention match the planted conflict structure.

* **Honest limit**: Synthetic documents use regular phrasing, so pattern extraction and hand set authority weights face an easier test than real credit files.
* **Honest limit**: Perfect scores prove the resolver logic on known conflicts, not accuracy on scanned agreements, tables, or negotiated definitions.
* **Next test**: Real document parsing with layout aware extraction, entity linking across subsidiaries, and authority rules learned from analyst corrections.

Full machine readable results live in `evals/report.json`. Sample input and output live in `examples/sample_query.json` and `examples/sample_response.json`.

## Project Structure

```text
credit_covenant_resolver/
  README.md
  pyproject.toml
  src/
    covenant_resolver/
      agent.py
      api.py
      calculate.py
      cli.py
      dataset.py
      extract.py
      ingest.py
      resolve.py
      retrieve.py
      schemas.py
      store.py
      verify.py
  data/
    generate_fixtures.py
    fixtures/
  evals/
    baselines.py
    report.json
    run_benchmark.py
  examples/
    sample_query.json
    sample_response.json
  tests/
```

# Agent Test UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local browser UI for testing the existing Islamic History Discovery Engine agent.

**Architecture:** Add `islamic_history_engine/web.py` as a dependency-free HTTP adapter around the current corpus repository, agent, and renderer. Keep the browser page self-contained and expose JSON endpoints for testability.

**Tech Stack:** Python standard library, `unittest`, existing `islamic_history_engine` modules, embedded HTML/CSS/JavaScript.

---

### Task 1: Web API Helpers and Routes

**Files:**
- Create: `islamic_history_engine/web.py`
- Create: `tests/test_ihde_web.py`

- [x] **Step 1: Write failing tests**

```python
import json
import unittest

from islamic_history_engine.repository import load_corpus
from islamic_history_engine.web import build_ask_payload, build_summary_payload


class WebPayloadTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus("data/badr")

    def test_summary_payload_reports_corpus_counts(self):
        payload = build_summary_payload(self.corpus, "data/badr")

        self.assertEqual(payload["corpus"], "data/badr")
        self.assertGreater(payload["counts"]["passages"], 0)
        self.assertGreater(payload["counts"]["claims"], 0)
        self.assertGreater(payload["counts"]["assertions"], 0)

    def test_ask_payload_returns_markdown_and_evidence_records(self):
        payload = build_ask_payload(
            self.corpus,
            "What do sources say about the Muslim force count at Badr?",
        )

        self.assertIn("markdown", payload)
        self.assertIn("response", payload)
        self.assertIn("## Evidence", payload["markdown"])
        self.assertTrue(payload["response"]["evidence_records"])
```

- [x] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_ihde_web -v`

Expected: import failure because `islamic_history_engine.web` does not exist.

- [x] **Step 3: Implement minimal web helpers and HTTP handler**

Create `islamic_history_engine/web.py` with:

- `build_summary_payload(corpus, corpus_path)`
- `build_ask_payload(corpus, question)`
- `create_handler(default_corpus_path)`
- `run_server(corpus_path, host, port)`
- CLI entry point via `main()`

- [x] **Step 4: Run test to verify it passes**

Run: `python -m unittest tests.test_ihde_web -v`

Expected: all tests pass.

### Task 2: Browser UI Behavior

**Files:**
- Modify: `islamic_history_engine/web.py`
- Modify: `tests/test_ihde_web.py`

- [x] **Step 1: Write failing route tests**

Add tests that start the local HTTP server in-process and verify:

- `GET /` returns HTML containing the question form.
- `GET /api/summary?corpus=data/badr` returns JSON counts.
- `POST /api/ask` returns JSON with rendered Markdown.
- Empty question returns HTTP 400 with an error JSON body.

- [x] **Step 2: Run route tests to verify they fail**

Run: `python -m unittest tests.test_ihde_web -v`

Expected: route tests fail until handler behavior is implemented.

- [x] **Step 3: Complete the self-contained UI and routes**

Add a compact operational HTML page with corpus input, examples, question input, output pane, evidence table, and raw JSON details. Implement route dispatch and JSON error handling in the HTTP handler.

- [x] **Step 4: Run web tests and full suite**

Run:

```powershell
python -m unittest tests.test_ihde_web -v
python -m unittest discover -s tests -p "test_*.py"
```

Expected: all tests pass.

### Task 3: Local Launch Verification

**Files:**
- Modify only if tests reveal an issue: `islamic_history_engine/web.py`

- [x] **Step 1: Start the server**

Run: `python -m islamic_history_engine.web --corpus data/badr --port 8765`

Expected: the server listens at `http://127.0.0.1:8765/`.

- [x] **Step 2: Verify endpoint manually**

Run: `Invoke-WebRequest http://127.0.0.1:8765/api/summary?corpus=data/badr`

Expected: HTTP 200 and JSON counts.

- [x] **Step 3: Report URL and commands**

Tell the user the local URL and the verification commands that passed.

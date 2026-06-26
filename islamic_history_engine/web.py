from __future__ import annotations

import argparse
import html
import json
from dataclasses import asdict, is_dataclass
from enum import Enum
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .agent import ResearchAgent
from .llm import (
    LLMConfigurationError,
    LLMGroundingValidationError,
    LLMRuntimeError,
    LLMTruncationError,
    configured_llm_client,
    draft_grounded_answer,
    render_llm_draft,
)
from .models import SourceScope
from .render import render_response
from .repository import Corpus, load_corpus


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_JSON_BODY_BYTES = 16 * 1024

INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>IHDE Agent Test UI</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f7f8f5;
      --panel: #ffffff;
      --ink: #17201b;
      --muted: #64706a;
      --line: #d7ddd7;
      --accent: #1f6f5b;
      --accent-strong: #174c41;
      --warn: #9b5b19;
      --error-bg: #fff1ee;
      --error-ink: #8a2417;
      --code: #111816;
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Arial, Helvetica, sans-serif;
      font-size: 15px;
      line-height: 1.45;
    }

    header {
      border-bottom: 1px solid var(--line);
      background: #eef2ed;
    }

    .topbar {
      max-width: 1180px;
      margin: 0 auto;
      padding: 14px 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }

    h1 {
      margin: 0;
      font-size: 20px;
      font-weight: 700;
      letter-spacing: 0;
    }

    .status {
      color: var(--muted);
      font-size: 13px;
      text-align: right;
    }

    main {
      max-width: 1180px;
      margin: 0 auto;
      padding: 18px 20px 24px;
      display: grid;
      grid-template-columns: minmax(280px, 380px) minmax(0, 1fr);
      gap: 18px;
    }

    section {
      min-width: 0;
    }

    .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
    }

    .stack {
      display: grid;
      gap: 12px;
    }

    label {
      display: block;
      margin-bottom: 6px;
      color: var(--muted);
      font-size: 13px;
      font-weight: 700;
    }

    input,
    textarea {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 10px;
      color: var(--ink);
      background: #fff;
      font: inherit;
    }

    input[type="checkbox"] {
      width: auto;
    }

    textarea {
      min-height: 142px;
      resize: vertical;
    }

    button {
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 9px 11px;
      background: #fff;
      color: var(--ink);
      font: inherit;
      cursor: pointer;
    }

    button:hover {
      border-color: var(--accent);
    }

    button.primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      font-weight: 700;
    }

    button.primary:hover {
      background: var(--accent-strong);
      border-color: var(--accent-strong);
    }

    .examples {
      display: grid;
      grid-template-columns: 1fr;
      gap: 8px;
    }

    .examples button {
      text-align: left;
    }

    .actions {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }

    .mode-option {
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--muted);
      font-size: 13px;
      font-weight: 700;
      margin: 0;
    }

    .message {
      color: var(--muted);
      font-size: 13px;
    }

    .message.error {
      color: var(--error-ink);
    }

    .answer {
      white-space: pre-wrap;
      overflow-wrap: anywhere;
      margin: 0;
      max-height: 56vh;
      overflow: auto;
      color: var(--code);
      font: 13px/1.5 Consolas, "Courier New", monospace;
    }

    .output-grid {
      display: grid;
      gap: 14px;
    }

    h2 {
      margin: 0 0 10px;
      font-size: 16px;
      letter-spacing: 0;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }

    th,
    td {
      padding: 8px 7px;
      border-bottom: 1px solid var(--line);
      text-align: left;
      vertical-align: top;
      overflow-wrap: anywhere;
    }

    th {
      color: var(--muted);
      font-weight: 700;
      background: #f4f6f3;
    }

    details {
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }

    summary {
      cursor: pointer;
      color: var(--muted);
      font-weight: 700;
    }

    .raw {
      white-space: pre-wrap;
      overflow: auto;
      max-height: 320px;
      margin: 10px 0 0;
      color: var(--code);
      font: 12px/1.45 Consolas, "Courier New", monospace;
    }

    @media (max-width: 820px) {
      .topbar {
        align-items: flex-start;
        flex-direction: column;
      }

      .status {
        text-align: left;
      }

      main {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <header>
    <div class="topbar">
      <h1>IHDE Agent Test UI</h1>
      <div id="summary" class="status">Loading corpus status...</div>
    </div>
  </header>
  <main>
    <section class="panel stack">
      <div>
        <label for="corpus">Corpus path</label>
        <input id="corpus" value="data/badr" spellcheck="false">
      </div>
      <div>
        <label for="question">Question</label>
        <textarea id="question">What do sources say about the Muslim force count at Badr?</textarea>
      </div>
      <div class="examples" aria-label="Example questions">
        <button type="button" data-question="What do sources say about the Muslim force count at Badr?">Answer: Muslim force count</button>
        <button type="button" data-question="Compare the participant count reports for Badr">Compare: count variants</button>
        <button type="button" data-question="Discover relationships around angelic support at Badr">Discovery: angelic support</button>
        <button type="button" data-question="What does this corpus say about the conquest of Andalusia?">Refusal: out of corpus</button>
      </div>
      <label class="mode-option" for="use-llm">
        <input id="use-llm" type="checkbox">
        LLM-drafted answer
      </label>
      <div class="actions">
        <button id="ask" class="primary" type="button">Ask the agent</button>
        <span id="message" class="message">Ready</span>
      </div>
      <div id="scope-actions" class="actions" hidden>
        <button type="button" data-source-scope="reports">Transmitted reports</button>
        <button type="button" data-source-scope="analysis">Modern analysis</button>
        <button type="button" data-source-scope="both">Both layers</button>
      </div>
    </section>
    <section class="output-grid">
      <div class="panel">
        <h2>Rendered Answer</h2>
        <pre id="answer" class="answer">Ask a question to see the grounded response.</pre>
      </div>
      <div class="panel">
        <h2>Evidence Records</h2>
        <table>
          <thead>
            <tr>
              <th>Assertion</th>
              <th>Claim</th>
              <th>Passage</th>
              <th>Type</th>
              <th>Confidence</th>
              <th>Review</th>
            </tr>
          </thead>
          <tbody id="evidence">
            <tr><td colspan="6">No evidence records returned.</td></tr>
          </tbody>
        </table>
      </div>
      <div class="panel">
        <details>
          <summary>Raw JSON</summary>
          <pre id="raw" class="raw">{}</pre>
        </details>
      </div>
    </section>
  </main>
  <script>
    const corpusInput = document.getElementById("corpus");
    const questionInput = document.getElementById("question");
    const useLlmInput = document.getElementById("use-llm");
    const askButton = document.getElementById("ask");
    const scopeActions = document.getElementById("scope-actions");
    const message = document.getElementById("message");
    const summary = document.getElementById("summary");
    const answer = document.getElementById("answer");
    const evidence = document.getElementById("evidence");
    const raw = document.getElementById("raw");

    function setMessage(text, isError = false) {
      message.textContent = text;
      message.classList.toggle("error", isError);
    }

    function renderEvidence(records) {
      evidence.innerHTML = "";
      if (!records || records.length === 0) {
        evidence.innerHTML = '<tr><td colspan="6">No evidence records returned.</td></tr>';
        return;
      }
      for (const record of records) {
        const row = document.createElement("tr");
        for (const value of [
          record.assertion_id,
          record.claim_id,
          record.passage_id,
          record.assertion_type,
          Number(record.confidence).toFixed(2),
          record.review_status,
        ]) {
          const cell = document.createElement("td");
          cell.textContent = value;
          row.appendChild(cell);
        }
        evidence.appendChild(row);
      }
    }

    async function loadSummary() {
      const path = encodeURIComponent(corpusInput.value.trim() || "data/badr");
      try {
        const response = await fetch(`/api/summary?corpus=${path}`);
        const data = await response.json();
        if (!response.ok) {
          summary.textContent = data.error || "Corpus status unavailable";
          return;
        }
        const counts = data.counts;
        summary.textContent = `${data.corpus}: ${counts.source_works} works, ${counts.entities} entities, ${counts.passages} passages, ${counts.assertions} assertions`;
      } catch (error) {
        summary.textContent = "Corpus status unavailable";
      }
    }

    async function askAgent(selectedScope = null) {
      const question = questionInput.value;
      setMessage("Running...");
      askButton.disabled = true;
      try {
        const response = await fetch("/api/ask", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            corpus: corpusInput.value.trim() || "data/badr",
            question,
            use_llm: useLlmInput.checked,
            source_scope: selectedScope,
          }),
        });
        const data = await response.json();
        raw.textContent = JSON.stringify(data, null, 2);
        if (!response.ok) {
          answer.textContent = data.error || "Request failed.";
          renderEvidence([]);
          setMessage("Request failed", true);
          return;
        }
        answer.textContent = data.markdown;
        renderEvidence(data.response.evidence_records);
        scopeActions.hidden = data.response.output_type !== "clarification_required";
        if (data.llm && data.llm.requested && !data.llm.used && data.llm.reason && data.llm.reason !== "insufficient_evidence") {
          setMessage(`LLM unavailable: ${data.llm.reason}`, true);
        } else {
          setMessage("Ready");
        }
        await loadSummary();
      } catch (error) {
        answer.textContent = String(error);
        renderEvidence([]);
        setMessage("Request failed", true);
      } finally {
        askButton.disabled = false;
      }
    }

    for (const button of document.querySelectorAll("[data-question]")) {
      button.addEventListener("click", () => {
        questionInput.value = button.dataset.question;
        questionInput.focus();
      });
    }

    for (const button of document.querySelectorAll("[data-source-scope]")) {
      button.addEventListener("click", () => askAgent(button.dataset.sourceScope));
    }

    askButton.addEventListener("click", askAgent);
    corpusInput.addEventListener("change", loadSummary);
    loadSummary();
  </script>
</body>
</html>
"""


def build_summary_payload(corpus: Corpus, corpus_path: str) -> dict[str, Any]:
    return {
        "corpus": corpus_path,
        "counts": {
            "source_works": len(corpus.source_works),
            "entities": len(corpus.entities),
            "witnesses": len(corpus.witnesses),
            "passages": len(corpus.passages),
            "claims": len(corpus.claims),
            "assertions": len(corpus.assertions),
        },
    }


def build_ask_payload(
    corpus: Corpus,
    question: str,
    use_llm: bool = False,
    source_scope: str | SourceScope | None = None,
) -> dict[str, Any]:
    if not question.strip():
        raise ValueError("question is required")
    agent = ResearchAgent.from_corpus(corpus)
    resolved_scope = _source_scope_value(source_scope)
    response = agent.answer(question, source_scope=resolved_scope)
    payload = {
        "markdown": render_response(response, corpus),
        "response": _json_ready(response),
        "llm": {"requested": use_llm, "used": False},
    }
    if not use_llm:
        return payload

    if response.output_type == "clarification_required":
        payload["llm"] = {"requested": True, "used": False, "reason": "clarification_required"}
        return payload

    if response.output_type == "insufficient_evidence" or not response.evidence_records:
        payload["llm"] = {"requested": True, "used": False, "reason": "insufficient_evidence"}
        return payload

    try:
        client = configured_llm_client()
    except LLMConfigurationError as exc:
        payload["llm"] = {
            "requested": True,
            "used": False,
            "reason": "configuration_error",
            "error": str(exc),
        }
        return payload
    if client is None:
        payload["llm"] = {"requested": True, "used": False, "reason": "not_configured"}
        return payload

    try:
        draft = draft_grounded_answer(question, response, corpus, client)
    except LLMTruncationError:
        payload["llm"] = {"requested": True, "used": False, "reason": "truncated"}
        return payload
    except LLMGroundingValidationError:
        payload["llm"] = {"requested": True, "used": False, "reason": "invalid_grounding"}
        return payload
    except LLMRuntimeError as exc:
        payload["llm"] = {
            "requested": True,
            "used": False,
            "reason": "runtime_error",
            "error": str(exc),
        }
        return payload
    return {
        "markdown": render_llm_draft(draft),
        "response": _json_ready(response),
        "llm": {"requested": True, "used": True},
    }


def _json_ready(value: Any) -> Any:
    if is_dataclass(value):
        return _json_ready(asdict(value))
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {key: _json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_ready(item) for item in value]
    return value


def _source_scope_value(value: str | SourceScope | None) -> SourceScope | None:
    if value is None or value == "":
        return None
    if isinstance(value, SourceScope):
        return value
    try:
        return SourceScope(value)
    except ValueError as exc:
        raise ValueError("source_scope must be one of: reports, analysis, both") from exc


class _RequestBodyTooLarge(ValueError):
    pass


def _optional_string_field(data: dict[str, Any], field_name: str, default: str) -> str:
    value = data.get(field_name, default)
    if value is None:
        return default
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    if value == "":
        return default
    return value


def _required_string_field(data: dict[str, Any], field_name: str) -> str:
    if field_name not in data or data[field_name] is None:
        raise ValueError(f"{field_name} is required")
    value = data[field_name]
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    if not value.strip():
        raise ValueError(f"{field_name} is required")
    return value


def _optional_boolean_field(data: dict[str, Any], field_name: str, default: bool) -> bool:
    value = data.get(field_name, default)
    if not isinstance(value, bool):
        raise ValueError(f"{field_name} must be a boolean")
    return value


def create_handler(default_corpus_path: str = "data/badr") -> type[BaseHTTPRequestHandler]:
    default_corpus_value = html.escape(default_corpus_path, quote=True)

    class AgentTestHandler(BaseHTTPRequestHandler):
        server_version = "IHDEAgentTestUI/0.1"

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path in {"/", "/index.html"}:
                self._send_html(INDEX_HTML.replace('value="data/badr"', f'value="{default_corpus_value}"', 1))
                return
            if parsed.path == "/api/summary":
                query = parse_qs(parsed.query)
                corpus_path = query.get("corpus", [default_corpus_path])[0] or default_corpus_path
                self._handle_summary(corpus_path)
                return
            self._send_error(HTTPStatus.NOT_FOUND, "route not found")

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path != "/api/ask":
                self._send_error(HTTPStatus.NOT_FOUND, "route not found")
                return
            try:
                request = self._read_json_body()
            except _RequestBodyTooLarge as exc:
                self.close_connection = True
                self._send_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, str(exc))
                return
            except ValueError as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            try:
                corpus_path = _optional_string_field(request, "corpus", default_corpus_path)
                question = _required_string_field(request, "question")
                use_llm = _optional_boolean_field(request, "use_llm", False)
                source_scope = _optional_string_field(request, "source_scope", "") or None
            except ValueError as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._handle_ask(corpus_path, question, use_llm, source_scope)

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _handle_summary(self, corpus_path: str) -> None:
            try:
                corpus = load_corpus(Path(corpus_path))
                self._send_json(HTTPStatus.OK, build_summary_payload(corpus, corpus_path))
            except (OSError, ValueError) as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, str(exc))

        def _handle_ask(
            self,
            corpus_path: str,
            question: str,
            use_llm: bool,
            source_scope: str | None,
        ) -> None:
            try:
                corpus = load_corpus(Path(corpus_path))
            except (OSError, ValueError) as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            try:
                payload = build_ask_payload(
                    corpus,
                    question,
                    use_llm=use_llm,
                    source_scope=source_scope,
                )
            except ValueError as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            except Exception as exc:
                self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, f"agent response failed: {exc}")
                return
            self._send_json(HTTPStatus.OK, payload)

        def _read_json_body(self) -> dict[str, Any]:
            try:
                content_length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError as exc:
                raise ValueError("invalid Content-Length") from exc
            if content_length < 0:
                raise ValueError("invalid Content-Length")
            if content_length > MAX_JSON_BODY_BYTES:
                raise _RequestBodyTooLarge("request body too large")
            raw_body = self.rfile.read(content_length)
            try:
                data = json.loads(raw_body.decode("utf-8") or "{}")
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON body: {exc.msg}") from exc
            if not isinstance(data, dict):
                raise ValueError("JSON body must be an object")
            return data

        def _send_html(self, html: str) -> None:
            encoded = html.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            encoded = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def _send_error(self, status: HTTPStatus, message: str) -> None:
            self._send_json(status, {"error": message})

    return AgentTestHandler


def run_server(
    corpus_path: str = "data/badr",
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
) -> None:
    handler_class = create_handler(corpus_path)
    server = ThreadingHTTPServer((host, port), handler_class)
    print(f"IHDE Agent Test UI listening at http://{host}:{server.server_address[1]}/")
    print(f"Default corpus: {corpus_path}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping IHDE Agent Test UI")
    finally:
        server.server_close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the IHDE local agent test UI")
    parser.add_argument("--corpus", default="data/badr")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    run_server(corpus_path=args.corpus, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

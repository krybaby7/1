# Agent Test UI Design

## Goal

Create a small local browser UI for testing the Islamic History Discovery Engine agent against the existing Badr corpus.

## Scope

The UI is a developer/research testing cockpit, not a production app. It should let a user pick a corpus path, ask a question, run a few curated example questions, read the rendered answer, inspect evidence records, and optionally view the raw response JSON.

## Architecture

Add a thin standard-library web adapter in `islamic_history_engine/web.py`. It will reuse `load_corpus`, `ResearchAgent`, and `render_response`; it will not duplicate agent logic or introduce new dependencies.

The server exposes:

- `GET /` for a self-contained HTML/CSS/JavaScript page.
- `GET /api/summary?corpus=data/badr` for corpus counts and status.
- `POST /api/ask` with JSON containing `corpus` and `question`, returning rendered Markdown plus the structured agent response.

## User Experience

The first screen should be the usable test interface. It has a compact header, corpus path field, question text area, example buttons, submit button, answer pane, evidence table, and raw JSON details block. The visual style should be quiet and operational: dense enough for repeated testing, readable, and not a landing page.

## Error Handling

Invalid corpus paths, malformed request JSON, empty questions, and agent/rendering errors should return JSON error responses with clear status codes. The browser UI should show these errors in the output panel without crashing.

## Testing

Use `unittest` and standard-library HTTP helpers. Cover the pure request helpers first, then the route behavior that serves the page, summary JSON, valid ask responses, and validation errors.

# Islamic History Discovery Engine MVP

This MVP proves a local Badr vertical slice for the Islamic History Discovery Engine design.

## What It Demonstrates

- Source works, witnesses, passages, claims, and assertions are loaded from local fixtures.
- Every assertion links a normalized claim to an exact passage.
- Search retrieves passages before the agent answers.
- Broad comparison questions clarify the intended source scope before candidate retrieval.
- Scoped comparison mode separates transmitted reports, modern analysis, and both-layer answers.
- Discovery mode emits candidate hypotheses, not conclusions.
- Out-of-corpus questions return insufficient evidence.
- Optional LLM drafting uses bounded prompt packages; truncated or invalidly cited drafts fall back to deterministic output.

## Run Tests

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

## Run The CLI

```powershell
python -m islamic_history_engine.cli summary --corpus data/badr
python -m islamic_history_engine.cli ask --corpus data/badr "Where do sources disagree or vary about Badr?"
python -m islamic_history_engine.cli ask --corpus data/badr --source-scope reports "Where do sources disagree or vary about Badr?"
python -m islamic_history_engine.cli ask --corpus data/badr --source-scope analysis "Where do sources disagree or vary about Badr?"
python -m islamic_history_engine.cli ask --corpus data/badr --source-scope both "Where do sources disagree or vary about Badr?"
python -m islamic_history_engine.cli ask --corpus data/badr "Compare the participant count reports for Badr"
python -m islamic_history_engine.cli ask --corpus data/badr "Discover relationships around angelic support at Badr"
```

Unscoped broad comparison requests return a clarification response with
`reports`, `analysis`, and `both` options. `reports` returns factual report
variant clusters, `analysis` returns selected analytical perspectives, and
`both` keeps those layers separate. LLM citations must use
`[assertion:<id>; claim:<id>; passage:<id>]`; drafts that are truncated or fail
grounding validation are not rendered.

## Design Boundary

The included Badr corpus is a synthetic fixture for testing the architecture. It is not a scholarly source collection. The next implementation phase should replace or supplement the fixture with audited source passages from OpenITI, KITAB-derived data, SemanticHadith or SemanticTafsir references, and selected academic works.

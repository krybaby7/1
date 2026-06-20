# Islamic History Discovery Engine MVP

This MVP proves a local Badr vertical slice for the Islamic History Discovery Engine design.

## What It Demonstrates

- Source works, witnesses, passages, claims, and assertions are loaded from local fixtures.
- Every assertion links a normalized claim to an exact passage.
- Search retrieves passages before the agent answers.
- Compare mode maps disagreement before ranking.
- Discovery mode emits candidate hypotheses, not conclusions.
- Out-of-corpus questions return insufficient evidence.

## Run Tests

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

## Run The CLI

```powershell
python -m islamic_history_engine.cli summary --corpus data/badr
python -m islamic_history_engine.cli ask --corpus data/badr "Compare the participant count reports for Badr"
python -m islamic_history_engine.cli ask --corpus data/badr "Discover relationships around angelic support at Badr"
```

## Design Boundary

The included Badr corpus is a synthetic fixture for testing the architecture. It is not a scholarly source collection. The next implementation phase should replace or supplement the fixture with audited source passages from OpenITI, KITAB-derived data, SemanticHadith or SemanticTafsir references, and selected academic works.

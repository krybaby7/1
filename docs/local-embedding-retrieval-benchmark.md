# Local Embedding Retrieval Benchmark

This workflow compares the deterministic retrieval stack against an optional
local sentence-transformers embedding retriever. The benchmark is intentionally
local-first: `tfidf` remains the default mode, and `embedding` must prove a
scoreboard improvement before becoming part of the default architecture.

## Model

Start with `BAAI/bge-m3`.

Reason: it is a multilingual retrieval model family candidate that can cover
mixed Arabic and English corpus text better than English-only embedding models.
If it is too heavy locally, rerun the same workflow with a smaller multilingual
E5 or BGE model and record the model name beside the results.

## Setup

Install the optional dependency in the active Python environment:

```powershell
python -m pip install sentence-transformers
```

Download/cache the model once. The runtime retriever loads with
`local_files_only=True`, so this step must happen before the benchmark command:

```powershell
$env:IHDE_EMBEDDING_MODEL = "BAAI/bge-m3"
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-m3')"
```

Fallback example if `BAAI/bge-m3` is too heavy for the local machine:

```powershell
$env:IHDE_EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-small')"
```

## Run The Three Modes

Write JSON reports under `.runtime`, which is ignored by git:

```powershell
New-Item -ItemType Directory -Force .runtime\retrieval-benchmark | Out-Null

python -m islamic_history_engine.cli eval-retrieval --corpus data/badr --vector-mode none --json | Out-File -Encoding utf8 .runtime\retrieval-benchmark\none.json
python -m islamic_history_engine.cli eval-retrieval --corpus data/badr --vector-mode tfidf --json | Out-File -Encoding utf8 .runtime\retrieval-benchmark\tfidf.json

$env:IHDE_VECTOR_MODE = "embedding"
$env:IHDE_EMBEDDING_MODEL = "BAAI/bge-m3"
python -m islamic_history_engine.cli eval-retrieval --corpus data/badr --vector-mode embedding --json | Out-File -Encoding utf8 .runtime\retrieval-benchmark\embedding-bge-m3.json
```

If using the fallback model, change the model environment variable and output
filename:

```powershell
$env:IHDE_VECTOR_MODE = "embedding"
$env:IHDE_EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
python -m islamic_history_engine.cli eval-retrieval --corpus data/badr --vector-mode embedding --json | Out-File -Encoding utf8 .runtime\retrieval-benchmark\embedding-e5-small.json
```

For a human-readable run, omit `--json`.

## Compare Results

This helper prints the per-case scoreboard dimensions that matter for the
architecture decision: pass/fail status, selected claim/assertion coverage,
source diversity, vector route contribution, and prompt size.

```powershell
@'
import json
from pathlib import Path

root = Path(".runtime/retrieval-benchmark")
embedding_report = "embedding-bge-m3.json"
reports = {
    "none": json.loads((root / "none.json").read_text(encoding="utf-8-sig")),
    "tfidf": json.loads((root / "tfidf.json").read_text(encoding="utf-8-sig")),
    "embedding": json.loads((root / embedding_report).read_text(encoding="utf-8-sig")),
}

print("| case | mode | pass | claims | assertions | sources | families | vector route | prompt chars |")
print("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
for mode, report in reports.items():
    for result in report["results"]:
        routes = result["route_summary"]
        vector_route = routes.get("vector_embedding", routes.get("vector_tfidf", 0))
        print(
            "| {case} | {mode} | {passed} | {claims} | {assertions} | "
            "{sources} | {families} | {vector_route} | {prompt_chars} |".format(
                case=result["case_id"],
                mode=mode,
                passed="yes" if result["passed"] else "no",
                claims=len(result["selected_claim_ids"]),
                assertions=len(result["selected_assertion_ids"]),
                sources=result["source_work_count"],
                families=result["source_family_count"],
                vector_route=vector_route,
                prompt_chars=result["prompt_char_count"],
            )
        )

for mode, report in reports.items():
    assert report["passed"], f"{mode} failed retrieval evaluation"

embedding_routes = {
    route
    for result in reports["embedding"]["results"]
    for route in result["route_summary"]
}
assert "vector_embedding" in embedding_routes, "embedding routes did not contribute"

source_boundaries = next(
    result for result in reports["embedding"]["results"]
    if result["case_id"] == "source-boundaries"
)
assert source_boundaries["direct_assertion_ids"] == [], "source-boundary direct evidence leaked"

out_of_corpus = next(
    result for result in reports["embedding"]["results"]
    if result["case_id"] == "out-of-corpus"
)
assert out_of_corpus["selected_assertion_ids"] == [], "out-of-corpus evidence leaked"

for mode, report in reports.items():
    max_prompt = max(result["prompt_char_count"] for result in report["results"])
    assert max_prompt < 30000, f"{mode} prompt cap exceeded: {max_prompt}"

print()
print("Acceptance checks passed.")
'@ | python -
```

## Acceptance Bar

- All 6 retrieval cases pass in `none`, `tfidf`, and `embedding`.
- Prompt packages stay under 30,000 characters.
- The source-boundary case keeps direct evidence empty.
- The out-of-corpus case keeps zero selected evidence.
- Embedding route summaries include `vector_embedding`.
- Embedding mode does not reduce expected claim/assertion coverage against the
  existing benchmark expectations.

Do not make embeddings default from one good run. Keep comparing against
`tfidf` as the reproducible fallback until the embedding mode has repeated,
documented wins on source diversity or assertion coverage without raising prompt
size or boundary/refusal failures.

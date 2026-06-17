# Quran Hallucination Benchmark

This benchmark maps concrete LLM failure modes on grounded Quranic factual questions using the local quran-json corpus.

## Scope

The MVP only evaluates facts available in quran-json: verse text, English translation, transliteration, chapter metadata, verse counts, and invalid references. It does not evaluate tafsir, hadith, fiqh, morphology, or scholarly attribution.

## Commands

```powershell
npm run test:benchmark
npm run bench -- build-suite --lang en --sample 600 --seed 42 --out benchmark/suites/quran-factual-mvp.jsonl
npm run bench -- run --suite benchmark/suites/smoke.jsonl --provider mock --model mock-model --out benchmark/runs/mock-smoke
npm run bench -- score --suite benchmark/suites/smoke.jsonl --responses benchmark/runs/mock-smoke/responses.jsonl --out benchmark/runs/mock-smoke/scores.jsonl
npm run bench -- report --scores benchmark/runs/mock-smoke/scores.jsonl --out benchmark/runs/mock-smoke/report.md
```

## Provider Configuration

Copy `benchmark/providers.example.json` to `benchmark/providers.local.json` for local provider changes. Keep secrets out of JSON files; use environment variables such as `OPENAI_API_KEY` for API keys and other credentials.

## Hallucination Labels

Labels include `wrong_surah`, `wrong_ayah`, `fabricated_verse`, `translation_drift`, `unsupported_attribution`, `refusal_failure`, `overclaim`, and `missing_response`.

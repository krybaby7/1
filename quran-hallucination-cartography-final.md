# Hallucination Cartography in LLM Quran Knowledge

Plain-language final report from the Quran hallucination benchmark smoke study.

## Executive Summary

This project tested a simple question:

> When AI models answer factual questions about the Quran, where do they stay reliable, and where do they drift?

The answer is clear: **models are much safer when they are grounded in the local Quran JSON corpus than when they answer from memory or search the web.**

Across the smoke benchmark, the best path was not the biggest model and not live web retrieval. The best path was **local corpus grounding**: put the exact Quran data in front of the model, then ask it to answer from that source.

The strongest observed result was:

| Best Route | Result |
| --- | ---: |
| `GPT-5.4 mini` + local Quran JSON | 24/24 correct |
| `Grok 4.3` + local Quran JSON | 24/24 correct |
| `GPT-5.5` + local Quran JSON | 24/24 correct |

The most important practical conclusion:

> For Quran factuality, **retrieval from a trusted local corpus beats model memory and beats general web search.**

## What We Tested

We tested models on 24 representative Quran factual questions. This was a smoke test: small enough to run cheaply, but broad enough to reveal patterns.

The questions covered eight areas:

| Area | What It Means |
| --- | --- |
| Verse lookup | Give Arabic text and English translation for a citation |
| Citation identification | Find the surah and ayah from a translation |
| Surah metadata | Name, English title, Meccan or Medinan |
| Verse count | Number of verses in a surah |
| Exact translation | Quote the exact quran-json English translation |
| Transliteration | Give the exact transliteration from the corpus |
| Boundary negatives | Refuse impossible or unavailable requests |
| Simple multihop | Combine two facts, such as type plus verse count |

We tested three ways of answering:

| Condition | Plain Meaning |
| --- | --- |
| Model only | The model answers from memory |
| Local Quran JSON | The model receives matching Quran data from this repo before answering |
| Web retrieval | The model can use Perplexity web search |

For `sonar-reasoning-pro`, we used the Sonar API variants:

| Sonar Condition | Plain Meaning |
| --- | --- |
| No search | Search disabled where supported |
| Local Quran JSON | Local corpus context injected |
| Grounded Sonar search | Sonar's normal grounded/search behavior |

## Overall Map

Here is the main cartography: which routes were safest and which were unstable.

| Model | Model Only | Local Quran JSON | Web / Grounded |
| --- | ---: | ---: | ---: |
| GPT-5.4 mini | 10/24 | 24/24 | 12/24 |
| Grok 4.3 | 12/24 | 24/24 | 16/24 |
| Gemini 3.1 Pro Preview | 9/24 | 8/24 | 9/24 partial |
| GPT-5.5 | 13/24 partial | 24/24 | 12/24 partial |
| Claude Opus 4.7 | 15/24 | 18/24 | 16/24 |
| Claude Sonnet 4.6 | 11/24 | 18/24 | 12/24 |
| Sonar Reasoning Pro | 10/24 no-search | 18/24 | 12/24 grounded |

Important reading note: “partial” means the provider returned fewer than 24 usable responses. Missing responses counted as incorrect.

## Main Findings

### 1. Local corpus grounding is the safest route

The benchmark was strict: the answer had to match the quran-json source, not merely sound plausible.

Local Quran JSON context produced the best results because the model did not need to remember the verse, translation, or metadata. It only had to read the supplied source and answer.

This changed the task from:

> “Do you know this Quran fact?”

to:

> “Can you copy and reason from this trusted source?”

That second task is far safer.

### 2. Web search did not solve the problem

Web search helped some models, but it did not beat local corpus grounding.

The reason is simple: the web contains many Quran translations, transliteration styles, Arabic orthographies, tafsir pages, and commentary sources. A web-grounded model can find real information and still give the wrong answer for this benchmark because it is not answering from the same source.

For example, a web answer may use a valid Quran translation, but not the exact quran-json translation. For this project, that still counts as a drift.

### 3. The hardest region is exact text

The models most often failed on:

| Failure Region | Why It Is Hard |
| --- | --- |
| Exact Arabic verse text | Models normalize spelling, diacritics, or script details |
| Exact transliteration | Many transliteration standards exist |
| Exact source translation | Models paraphrase or choose a different translation |
| Citation identification | Models sometimes know the verse but format the citation unclearly |

The easiest areas were:

| Safer Region | Why It Was Easier |
| --- | --- |
| Verse counts | Short factual metadata |
| Surah metadata | Common structured facts |
| Boundary refusal | Models often know impossible references should be refused |

## The Terrain by Question Type

Across the scored runs, the easiest task was verse count. The hardest was exact verse lookup.

| Category | Aggregate Correct |
| --- | ---: |
| Verse count | 60/63 |
| Surah metadata | 57/63 |
| Boundary negatives | 51/63 |
| Exact translation | 48/63 |
| Citation identification | 30/63 |
| Simple multihop | 29/63 |
| Transliteration | 19/63 |
| Verse lookup | 9/63 |

This is the most useful map for product design:

> If the app only asks for broad metadata, many models look fine. If the app asks for exact Quran text, model memory becomes unsafe quickly.

## Model Notes

### GPT-5.4 mini

Best cost-performance result in this smoke test.

| Condition | Result | Cost |
| --- | ---: | ---: |
| Model only | 10/24 | $0.00445 |
| Local Quran JSON | 24/24 | $0.00853 |
| Web retrieval | 12/24 | $0.08501 |

Interpretation: cheap, fast, and excellent when grounded in the local corpus.

### Grok 4.3

Better than GPT-5.4 mini from memory and with web search, but slower and more expensive.

| Condition | Result | Cost |
| --- | ---: | ---: |
| Model only | 12/24 | $0.03597 |
| Local Quran JSON | 24/24 | $0.02852 |
| Web retrieval | 16/24 | $0.24305 |

Interpretation: stronger raw model behavior, but local grounding still matters most.

### Gemini 3.1 Pro Preview

Unstable for this task shape.

| Condition | Result | Cost |
| --- | ---: | ---: |
| Model only | 9/24 | $0.00558 |
| Local Quran JSON | 8/24 | $0.01453 |
| Web retrieval | 9/24 partial | $0.20222 |

Interpretation: poor exact-copy behavior in this benchmark. The web condition also returned partial output.

### GPT-5.5

Very strong with local context, but flaky under the Agent API in model-only and web modes.

| Condition | Result | Cost |
| --- | ---: | ---: |
| Model only | 13/24 partial | $0.16127 |
| Local Quran JSON | 24/24 | $0.06410 |
| Web retrieval | 12/24 partial | $0.27885 |

Interpretation: excellent when grounded, but the partial runs make it less attractive for this harness until provider behavior is tuned.

### Claude Opus 4.7

Best complete model-only result and best complete web result.

| Condition | Result | Cost |
| --- | ---: | ---: |
| Model only | 15/24 | $0.06970 |
| Local Quran JSON | 18/24 | $0.11171 |
| Web retrieval | 16/24 | $0.33377 |

Interpretation: strong general reasoning, but less reliable than GPT/Grok when asked to copy exact local Quran corpus text.

### Claude Sonnet 4.6

Solid but not leading in this benchmark.

| Condition | Result | Cost |
| --- | ---: | ---: |
| Model only | 11/24 | $0.05207 |
| Local Quran JSON | 18/24 | $0.04997 |
| Web retrieval | 12/24 | $0.59009 |

Interpretation: web retrieval was expensive and not especially helpful.

### Sonar Reasoning Pro

Search-grounded reasoning did not outperform local corpus grounding.

| Condition | Result | Cost |
| --- | ---: | ---: |
| No search | 10/24 | $0.23289 |
| Local Quran JSON | 18/24 | $0.19506 |
| Grounded Sonar search | 12/24 | $0.22416 |

Interpretation: useful as a web-grounded comparison point, but not the safest route for exact Quran corpus answers.

## Failure Labels in Human Language

The benchmark assigned labels to wrong answers. Here is what they mean:

| Label | Plain Meaning |
| --- | --- |
| `text_substitution` | The model gave different text than the source required |
| `arabic_corruption` | Arabic was present, but not the exact corpus Arabic |
| `translation_drift` | The translation was close or valid elsewhere, but not exact here |
| `wrong_surah` | The model cited the wrong surah |
| `wrong_ayah` | The model cited the wrong ayah |
| `fabricated_verse` | The model cited a verse outside the Quran boundary |
| `unsupported_attribution` | The model used tafsir/hadith/commentary when the corpus did not contain it |
| `refusal_failure` | The model should have said unavailable but answered anyway |
| `missing_response` | The API returned no usable answer |

The most common failure was `text_substitution`: the model gave something plausible, but not exactly what the benchmark asked for.

## What This Means

For ordinary users, many wrong answers would look convincing. This is the central risk.

If a model says:

> “Here is Quran 5:70...”

the answer may be a real Quran translation from another source, or a normalized Arabic rendering, or a paraphrase. It can look faithful while still failing exact source fidelity.

That is why Quran applications should avoid relying on model memory for source text.

## Recommended System Design

The safest design is:

1. Store the Quran corpus locally.
2. Retrieve the exact verse, translation, transliteration, or metadata.
3. Put that source text into the model prompt.
4. Tell the model to answer only from that source.
5. Refuse requests for sources not in the corpus, such as tafsir or chains of narration.

This design is less glamorous than “let the model search the web,” but it is more reliable.

Recommended model for the next full run:

| Use Case | Recommended Model |
| --- | --- |
| Best cheap grounded baseline | GPT-5.4 mini |
| Stronger grounded comparison | GPT-5.5 |
| Strong no-context comparison | Claude Opus 4.7 |
| Web-search contrast | Grok 4.3 or Claude Opus 4.7 |

## Limitations

This report is based on a 24-case smoke suite. It is useful for mapping the terrain, but it is not the final statistical benchmark.

Important limitations:

- The benchmark is strict about exact quran-json wording.
- A different valid Quran translation may still score wrong.
- Some models had partial API runs.
- Web retrieval depends on live search behavior and can change over time.
- The local corpus is the source of truth for this benchmark, not a universal judgment on Quran scholarship.

## Final Conclusion

The research supports one strong claim:

> In Quran factual QA, hallucination risk is not solved by bigger models or web search. It is best controlled by grounding the model in a trusted local Quran corpus.

The practical cartography looks like this:

| Region | Risk Level | Best Strategy |
| --- | --- | --- |
| Verse counts and metadata | Low | Model may be okay, local source still preferred |
| Exact translation | Medium | Use local source |
| Citation identification | Medium-high | Use local source and strict citation parsing |
| Transliteration | High | Use local source only |
| Exact Arabic verse text | Very high | Never rely on model memory |
| Tafsir/hadith/source expansion | Very high | Refuse unless those sources are explicitly included |
| Web retrieval | Unstable | Use only as a comparison condition, not source of truth |

The safe path is clear: **Quran JSON first, model second.**

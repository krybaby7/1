# Sad/Nun Recursive Branching Validation Report

## Pre-Registered Predictions

Sad/Nun predictions are provisional: they use standard Arabic letter-name spellings with terminal hamza omitted, not a source-specific Sabri branching table.

### Sad

- Major: 1-26, 27-48, 49-74, 75-88
- Subsections: 1-9, 10-17, 18-26, 27-34, 35-43, 44-48, 49-57, 58-65, 66-74, 75-82, 83-88

### Nun

- Major: 1-27, 28-52
- Subsections: 1-9, 10-18, 19-27, 28-36, 37-44, 45-52

## Blind Annotation Results

### Sad

- Major: 1-16, 17-48, 49-64, 65-88
- Subsections: 1-3, 4-8, 9-11, 12-16, 17-20, 21-26, 27-29, 30-40, 41-44, 45-48, 49-54, 55-58, 59-64, 65-70, 71-78, 79-85, 86-88
- Contamination check: clean; annotator confirmed no project files or predictions.

### Nun

- Major: 1-16, 17-33, 34-47, 48-52
- Subsections: 1-4, 5-7, 8-16, 17-20, 21-25, 26-32, 33-33, 34-41, 42-43, 44-45, 46-47, 48-50, 51-52
- Contamination check: clean; annotator confirmed no project files or predictions.

## Source-Backed Structures

- Sad source: Maulana Muhammad Ali: 1-14, 15-26, 27-40, 41-64, 65-88 ([source](https://alahmadiyya.org/holy-quran/english-translation-commentary-holy-quran-2010-maulana-muhammad-ali/chapter-38-sad/))
- Sad source: IslamReligion: 1-17, 18-29, 30-48, 49-64, 65-88 ([source](https://www.islamreligion.com/articles/11227/chapter-38-sad-sad))
- Sad source: Quran.com info: 1-8, 9-16, 17-48, 49-54, 55-64, 65-85, 86-88 ([source](https://quran.com/en/surah/shad/info))
- Nun source: Maulana/Al-Islam: 1-33, 34-52 ([source](https://alahmadiyya.org/holy-quran/english-translation-commentary-holy-quran-2010-maulana-muhammad-ali/chapter-68-al-qalam-pen/))
- Nun source: Maududi inferred: 1-16, 17-33, 34-47, 48-52 ([source](https://www.alim.org/quran/tafsir/maududi/surah/68/0/))

## Scoring Results

| Stream | Boundary | Overlap | Crossing | Equal overlap | Random overlap | Discourse overlap | Rating |
|---|---:|---:|---:|---:|---:|---:|---|
| Sad blind major | 0.33 | 0.63 | 0.50 | 0.76 | 0.62 | 0.67 | failed |
| Sad blind subsection | 0.28 | 0.57 | 0.82 | 0.61 | 0.51 | 0.61 | failed |
| Nun blind major | 0.00 | 0.58 | 0.50 | 0.58 | 0.55 | 0.68 | failed |
| Nun blind subsection | 0.04 | 0.49 | 0.67 | 0.54 | 0.36 | 0.65 | failed |
| Sad source: Maulana Muhammad Ali | 0.25 | 0.56 | 0.75 | 0.74 | 0.53 | 0.59 | failed |
| Sad source: IslamReligion | 0.25 | 0.68 | 0.50 | 0.75 | 0.64 | 0.58 | failed |
| Sad source: Quran.com info | 0.17 | 0.46 | 0.50 | 0.57 | 0.60 | 0.51 | failed |
| Nun source: Maulana/Al-Islam | 0.00 | 0.79 | 0.00 | 0.76 | 0.40 | 0.48 | failed |
| Nun source: Maududi inferred | 0.00 | 0.58 | 0.50 | 0.58 | 0.55 | 0.68 | failed |

- Macro boundary score: 0.15
- Macro segment overlap: 0.59
- Macro theme-crossing rate: 0.53

## Quality Review

- Blindness: Sad and Nun annotators both stated they used only the provided surah text.
- Source stream: external researcher stated no project files or predicted boundaries were used.
- Scoring: rubric was defined before blind annotations were integrated; exact/near/miss and control baselines are deterministic.
- Limitation: Sad/Nun branching rules remain provisional until the source-specific Sabri table is supplied.

## Verdict

Overall rating: **failed**.

This sprint weakens the provisional Sad/Nun hypothesis: blind and source-backed structures consistently prefer major breaks near 16/17, 33/34 or 48/49, and 64/65, while the predicted Sad breaks at 26/27 and 74/75 and the Nun break at 27/28 are not independently recovered.

## Next Required Data

1. Confirm whether Sabri's actual Sad/Nun branching table matches the standard spelling model used here.
2. Resolve the Qaf group-level mismatch before extending claims to compound muqattaat.
3. If revised rules are supplied, rerun this same blind/source/control pipeline without changing the scoring rubric.

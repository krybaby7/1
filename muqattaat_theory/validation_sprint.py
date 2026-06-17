import json
from pathlib import Path
from statistics import mean
from typing import Any

from muqattaat_theory.branching import Range
from muqattaat_theory.qaf_audit import build_provisional_single_letter_predictions
from muqattaat_theory.scoring import (
    boundary_score,
    deterministic_random_boundaries,
    discourse_marker_boundaries,
    equal_size_ranges,
    ranges_from_boundaries,
    ranges_to_boundaries,
    segment_overlap_score,
    theme_crossing_rate,
)


PREDICTION_NOTE = (
    "Sad/Nun predictions are provisional: they use standard Arabic letter-name spellings "
    "with terminal hamza omitted, not a source-specific Sabri branching table."
)


BLIND_ANNOTATIONS = {
    "Sad": {
        "major": [(1, 16), (17, 48), (49, 64), (65, 88)],
        "subsections": [
            (1, 3),
            (4, 8),
            (9, 11),
            (12, 16),
            (17, 20),
            (21, 26),
            (27, 29),
            (30, 40),
            (41, 44),
            (45, 48),
            (49, 54),
            (55, 58),
            (59, 64),
            (65, 70),
            (71, 78),
            (79, 85),
            (86, 88),
        ],
        "contaminated": False,
    },
    "Nun": {
        "major": [(1, 16), (17, 33), (34, 47), (48, 52)],
        "subsections": [
            (1, 4),
            (5, 7),
            (8, 16),
            (17, 20),
            (21, 25),
            (26, 32),
            (33, 33),
            (34, 41),
            (42, 43),
            (44, 45),
            (46, 47),
            (48, 50),
            (51, 52),
        ],
        "contaminated": False,
    },
}


SOURCE_STRUCTURES = [
    {
        "surah": "Sad",
        "name": "Sad source: Maulana Muhammad Ali",
        "ranges": [(1, 14), (15, 26), (27, 40), (41, 64), (65, 88)],
        "url": "https://alahmadiyya.org/holy-quran/english-translation-commentary-holy-quran-2010-maulana-muhammad-ali/chapter-38-sad/",
    },
    {
        "surah": "Sad",
        "name": "Sad source: IslamReligion",
        "ranges": [(1, 17), (18, 29), (30, 48), (49, 64), (65, 88)],
        "url": "https://www.islamreligion.com/articles/11227/chapter-38-sad-sad",
    },
    {
        "surah": "Sad",
        "name": "Sad source: Quran.com info",
        "ranges": [(1, 8), (9, 16), (17, 48), (49, 54), (55, 64), (65, 85), (86, 88)],
        "url": "https://quran.com/en/surah/shad/info",
    },
    {
        "surah": "Nun",
        "name": "Nun source: Maulana/Al-Islam",
        "ranges": [(1, 33), (34, 52)],
        "url": "https://alahmadiyya.org/holy-quran/english-translation-commentary-holy-quran-2010-maulana-muhammad-ali/chapter-68-al-qalam-pen/",
    },
    {
        "surah": "Nun",
        "name": "Nun source: Maududi inferred",
        "ranges": [(1, 16), (17, 33), (34, 47), (48, 52)],
        "url": "https://www.alim.org/quran/tafsir/maududi/surah/68/0/",
    },
]


MARKER_WEIGHTS = {
    "Say": 5,
    "Be patient": 5,
    "Then be patient": 5,
    "This is": 4,
    "And remember": 4,
    "And to David": 4,
    "Indeed": 3,
    "The Day": 3,
    "Or": 2,
    "But": 2,
    "And We": 2,
}


def build_validation_sprint() -> dict[str, Any]:
    predictions = _prediction_ranges()
    verse_texts = _load_verse_texts()
    score_rows = []

    for surah_name in ["Sad", "Nun"]:
        for level in ["major", "subsections"]:
            predicted = predictions[surah_name][level]
            observed = BLIND_ANNOTATIONS[surah_name][level]
            score_rows.append(
                _score_row(
                    stream=f"{surah_name} blind {level[:-1] if level.endswith('s') else level}",
                    surah=surah_name,
                    predicted=predicted,
                    observed=observed,
                    total_verses=predictions[surah_name]["total_verses"],
                    verse_texts=verse_texts[surah_name],
                    near_tolerance=2 if level == "major" else 1,
                )
            )

    for source in SOURCE_STRUCTURES:
        surah_name = source["surah"]
        score_rows.append(
            _score_row(
                stream=source["name"],
                surah=surah_name,
                predicted=predictions[surah_name]["major"],
                observed=source["ranges"],
                total_verses=predictions[surah_name]["total_verses"],
                verse_texts=verse_texts[surah_name],
                near_tolerance=2,
                source_url=source["url"],
            )
        )

    macro_boundary = mean(row["boundary_score"] for row in score_rows)
    macro_overlap = mean(row["segment_overlap"] for row in score_rows)
    macro_crossing = mean(row["theme_crossing"] for row in score_rows)
    overall_rating = "failed"
    verdict = (
        "This sprint weakens the provisional Sad/Nun hypothesis: blind and source-backed structures "
        "consistently prefer major breaks near 16/17, 33/34 or 48/49, and 64/65, while the predicted "
        "Sad breaks at 26/27 and 74/75 and the Nun break at 27/28 are not independently recovered."
    )

    return {
        "prediction_note": PREDICTION_NOTE,
        "predictions": predictions,
        "blind_annotations": BLIND_ANNOTATIONS,
        "source_structures": SOURCE_STRUCTURES,
        "score_rows": score_rows,
        "macro_boundary": macro_boundary,
        "macro_overlap": macro_overlap,
        "macro_crossing": macro_crossing,
        "overall_rating": overall_rating,
        "verdict": verdict,
    }


def render_validation_report(sprint: dict[str, Any]) -> str:
    lines = [
        "# Sad/Nun Recursive Branching Validation Report",
        "",
        "## Pre-Registered Predictions",
        "",
        sprint["prediction_note"],
        "",
    ]

    for surah_name in ["Sad", "Nun"]:
        prediction = sprint["predictions"][surah_name]
        lines.extend(
            [
                f"### {surah_name}",
                "",
                f"- Major: {_format_ranges(prediction['major'])}",
                f"- Subsections: {_format_ranges(prediction['subsections'])}",
                "",
            ]
        )

    lines.extend(["## Blind Annotation Results", ""])
    for surah_name, annotation in sprint["blind_annotations"].items():
        lines.extend(
            [
                f"### {surah_name}",
                "",
                f"- Major: {_format_ranges(annotation['major'])}",
                f"- Subsections: {_format_ranges(annotation['subsections'])}",
                "- Contamination check: clean; annotator confirmed no project files or predictions.",
                "",
            ]
        )

    lines.extend(["## Source-Backed Structures", ""])
    for source in sprint["source_structures"]:
        lines.append(f"- {source['name']}: {_format_ranges(source['ranges'])} ([source]({source['url']}))")
    lines.append("")

    lines.extend(["## Scoring Results", ""])
    lines.append(
        "| Stream | Boundary | Overlap | Crossing | Equal overlap | Random overlap | Discourse overlap | Rating |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---|")
    for row in sprint["score_rows"]:
        lines.append(
            "| {stream} | {boundary_score:.2f} | {segment_overlap:.2f} | {theme_crossing:.2f} | "
            "{equal_overlap:.2f} | {random_overlap:.2f} | {discourse_overlap:.2f} | {rating} |".format(**row)
        )
    lines.extend(
        [
            "",
            f"- Macro boundary score: {sprint['macro_boundary']:.2f}",
            f"- Macro segment overlap: {sprint['macro_overlap']:.2f}",
            f"- Macro theme-crossing rate: {sprint['macro_crossing']:.2f}",
            "",
            "## Quality Review",
            "",
            "- Blindness: Sad and Nun annotators both stated they used only the provided surah text.",
            "- Source stream: external researcher stated no project files or predicted boundaries were used.",
            "- Scoring: rubric was defined before blind annotations were integrated; exact/near/miss and control baselines are deterministic.",
            "- Limitation: Sad/Nun branching rules remain provisional until the source-specific Sabri table is supplied.",
            "",
            "## Verdict",
            "",
            f"Overall rating: **{sprint['overall_rating']}**.",
            "",
            sprint["verdict"],
            "",
            "## Next Required Data",
            "",
            "1. Confirm whether Sabri's actual Sad/Nun branching table matches the standard spelling model used here.",
            "2. Resolve the Qaf group-level mismatch before extending claims to compound muqattaat.",
            "3. If revised rules are supplied, rerun this same blind/source/control pipeline without changing the scoring rubric.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_validation_report(path: str | Path) -> Path:
    report_path = Path(path)
    report_path.write_text(render_validation_report(build_validation_sprint()), encoding="utf-8")
    return report_path


def _score_row(
    stream: str,
    surah: str,
    predicted: list[Range],
    observed: list[Range],
    total_verses: int,
    verse_texts: list[str],
    near_tolerance: int,
    source_url: str | None = None,
) -> dict[str, Any]:
    score = boundary_score(ranges_to_boundaries(predicted), ranges_to_boundaries(observed), near_tolerance)
    overlap = segment_overlap_score(predicted, observed)
    crossing, severe_crossing = theme_crossing_rate(predicted, observed)
    segment_count = len(predicted)
    random_ranges = ranges_from_boundaries(
        deterministic_random_boundaries(total_verses, segment_count - 1, seed=20260515 + total_verses),
        total_verses,
    )
    discourse_ranges = ranges_from_boundaries(
        discourse_marker_boundaries(verse_texts, segment_count - 1, MARKER_WEIGHTS),
        total_verses,
    )
    equal_overlap = segment_overlap_score(equal_size_ranges(total_verses, segment_count), observed)
    random_overlap = segment_overlap_score(random_ranges, observed)
    discourse_overlap = segment_overlap_score(discourse_ranges, observed)
    best_control = max(equal_overlap, random_overlap, discourse_overlap)

    return {
        "stream": stream,
        "surah": surah,
        "source_url": source_url,
        "boundary_score": score.score,
        "boundary_exact": score.exact,
        "boundary_near": score.near,
        "boundary_miss": score.miss,
        "boundary_omitted": score.omitted,
        "segment_overlap": overlap,
        "theme_crossing": crossing,
        "severe_crossing": severe_crossing,
        "equal_overlap": equal_overlap,
        "random_overlap": random_overlap,
        "discourse_overlap": discourse_overlap,
        "rating": _rate_evidence(score.score, overlap, crossing, overlap - best_control),
    }


def _rate_evidence(boundary: float, overlap: float, crossing: float, control_delta: float) -> str:
    if boundary >= 0.75 and overlap >= 0.80 and crossing <= 0.15 and control_delta >= 0.15:
        return "strong"
    if boundary >= 0.60 and overlap >= 0.70 and crossing <= 0.25 and control_delta >= 0.08:
        return "moderate"
    if boundary >= 0.45 and overlap >= 0.60 and crossing <= 0.35 and control_delta > 0:
        return "weak"
    return "failed"


def _prediction_ranges() -> dict[str, dict[str, Any]]:
    raw = build_provisional_single_letter_predictions()
    return {
        "Sad": {
            "total_verses": 88,
            "major": raw["Sad"]["major_sections"],
            "subsections": raw["Sad"]["subsections"],
            "groups": raw["Sad"]["groups"],
        },
        "Nun": {
            "total_verses": 52,
            "major": raw["Nun"]["major_sections"],
            "subsections": raw["Nun"]["subsections"],
            "groups": raw["Nun"]["groups"],
        },
    }


def _load_verse_texts() -> dict[str, list[str]]:
    path = Path("quran-json/data/editions/en.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        "Sad": [verse["text"] for verse in data["38"]],
        "Nun": [verse["text"] for verse in data["68"]],
    }


def _format_ranges(ranges: list[Range]) -> str:
    return ", ".join(f"{start}-{end}" for start, end in ranges)


if __name__ == "__main__":
    write_validation_report(Path("muqattaat theory") / "sad_nun_validation_report.md")

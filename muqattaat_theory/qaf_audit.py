from collections import Counter
from pathlib import Path
from typing import Any

from muqattaat_theory.branching import compare_ranges, qaf_branching_model, standard_single_letter_model


SUPPLIED_QAF_MAJOR = [(1, 21), (22, 43), (44, 45)]
SUPPLIED_QAF_SUBSECTIONS = [(1, 8), (9, 16), (17, 21), (22, 29), (30, 38), (39, 43), (44, 45)]
SUPPLIED_QAF_GROUPS = [
    (1, 3),
    (4, 6),
    (7, 8),
    (9, 11),
    (12, 14),
    (15, 16),
    (17, 18),
    (19, 21),
    (22, 23),
    (24, 27),
    (28, 29),
    (30, 32),
    (33, 35),
    (36, 38),
    (39, 40),
    (41, 43),
    (44, 45),
]


TEXTUAL_AUDIT = [
    {
        "range": "1-3",
        "assessment": "strong",
        "note": "Opening oath and the disbelievers' objection to warning/resurrection form a compact unit.",
    },
    {
        "range": "4-6",
        "assessment": "mixed",
        "note": "Verse 4 answers resurrection doubt; verse 5 returns to denial; verse 6 starts sky-sign language.",
    },
    {
        "range": "7-8",
        "assessment": "mixed",
        "note": "Earth signs continue naturally from verse 6, so the 6/7 boundary is not a clean thematic break.",
    },
    {
        "range": "9-11",
        "assessment": "strong",
        "note": "Rain, vegetation, provision, and revivification make a coherent causal chain.",
    },
    {
        "range": "12-14",
        "assessment": "strong",
        "note": "The destroyed-nations list is cleanly bounded and ends with the fulfilled threat.",
    },
    {
        "range": "15-16",
        "assessment": "moderate",
        "note": "Both verses return to creation and divine knowledge, but verse 15 also closes the first-creation argument.",
    },
    {
        "range": "17-18",
        "assessment": "strong",
        "note": "The recording angels are a tight two-verse unit.",
    },
    {
        "range": "19-21",
        "assessment": "strong",
        "note": "Death, horn, and arrival of each soul form the threshold into judgment.",
    },
    {
        "range": "22-29",
        "assessment": "strong at subsection level, weak at supplied group level",
        "note": "The judgment dialogue holds together, but mechanical groups are 22-24 / 25-27 / 28-29, not supplied 22-23 / 24-27 / 28-29.",
    },
    {
        "range": "30-38",
        "assessment": "moderate",
        "note": "Hell, Paradise, righteous traits, destroyed generations, and creation without weariness are judgment-themed but internally varied.",
    },
    {
        "range": "39-43",
        "assessment": "strong",
        "note": "Direct prophetic instruction at 39-40, then resurrection/caller material at 41-43.",
    },
    {
        "range": "44-45",
        "assessment": "moderate",
        "note": "Final gathering and concluding instruction fit a closing unit, though verse 44 continues the resurrection scene from 41-43.",
    },
]


def build_qaf_audit() -> dict[str, Any]:
    expanded = qaf_branching_model().expand(["Qaf"], levels=5)
    computed_major = expanded.runs(parent_level=2, limit=45)
    computed_subsections = expanded.runs(parent_level=3, limit=45)
    computed_groups = expanded.runs(parent_level=4, limit=45)
    group_mismatches = compare_ranges(computed_groups, SUPPLIED_QAF_GROUPS)

    verdict = (
        "The Qaf recursion and high-level boundaries reproduce mechanically, "
        "but there is an algorithmic mismatch in supplied groups 9 and 10."
    )

    return {
        "level_5_length": len(expanded.sequence),
        "level_5_counts": dict(Counter(expanded.sequence)),
        "computed_major": computed_major,
        "computed_subsections": computed_subsections,
        "computed_groups": computed_groups,
        "major_mismatches": compare_ranges(computed_major, SUPPLIED_QAF_MAJOR),
        "subsection_mismatches": compare_ranges(computed_subsections, SUPPLIED_QAF_SUBSECTIONS),
        "group_mismatches": group_mismatches,
        "textual_audit": TEXTUAL_AUDIT,
        "verdict": verdict,
    }


def build_provisional_single_letter_predictions() -> dict[str, dict[str, Any]]:
    model = standard_single_letter_model()
    surahs = {
        "Sad": {"seed": ["Sad"], "verses": 88},
        "Nun": {"seed": ["Nun"], "verses": 52},
    }
    predictions: dict[str, dict[str, Any]] = {}

    for name, config in surahs.items():
        expanded = model.expand(config["seed"], levels=5)
        verse_count = config["verses"]
        predictions[name] = {
            "note": "Provisional: generated from standard Arabic letter-name spellings, not a source-specific Sabri branching table.",
            "level_5_length": len(expanded.sequence),
            "level_5_counts": dict(Counter(expanded.sequence)),
            "major_sections": expanded.runs(parent_level=2, limit=verse_count),
            "subsections": expanded.runs(parent_level=3, limit=verse_count),
            "groups": expanded.runs(parent_level=4, limit=verse_count),
        }

    return predictions


def render_markdown(audit: dict[str, Any]) -> str:
    lines = [
        "# Surah Qaf Recursive Branching Audit",
        "",
        "## Mechanical Results",
        "",
        f"- Level 5 length: {audit['level_5_length']}",
        f"- Level 5 counts: {audit['level_5_counts']}",
        f"- Computed major sections: {audit['computed_major']}",
        f"- Computed subsections: {audit['computed_subsections']}",
        f"- Computed Level-4 groups: {audit['computed_groups']}",
        "",
        "## Boundary Comparison",
        "",
        f"- Major-section mismatches: {audit['major_mismatches'] or 'none'}",
        f"- Subsection mismatches: {audit['subsection_mismatches'] or 'none'}",
        f"- Group mismatches: {audit['group_mismatches'] or 'none'}",
        "",
        "## Textual Audit",
        "",
    ]

    for item in audit["textual_audit"]:
        lines.append(f"- Verses {item['range']} ({item['assessment']}): {item['note']}")

    lines.extend(
        [
            "",
            "## Provisional Single-Letter Predictions",
            "",
            "These predictions use standard Arabic letter-name spellings with terminal hamza omitted. They are useful targets for future blind testing, but they are not yet confirmed source-specific rules.",
            "",
            "Spelling sources used for these provisional rules: [OpenLearn Arabic alphabet table](https://www.open.edu/openlearn/mod/oucontent/view.php?id=144236&section=3) and [Kalimah Center Arabic alphabet guide](https://kalimah-center.com/arabic-alphabet/).",
            "",
        ]
    )

    for name, prediction in build_provisional_single_letter_predictions().items():
        lines.extend(
            [
                f"### {name}",
                "",
                f"- Level 5 length: {prediction['level_5_length']}",
                f"- Level 5 counts: {prediction['level_5_counts']}",
                f"- Major sections: {prediction['major_sections']}",
                f"- Subsections: {prediction['subsections']}",
                f"- Groups: {prediction['groups']}",
                "",
            ]
        )

    lines.extend(
        [
            "## Verdict",
            "",
            audit["verdict"],
            "",
            "## Next Proof Steps",
            "",
            "1. Resolve whether groups 9 and 10 are allowed to depart from strict Level-4 parent runs.",
            "2. Freeze a full branching table before testing any new surah.",
            "3. Generate Sad and Nun predictions without reading their themes first.",
            "4. Compare predictions against independent human or published structural annotations.",
            "5. Run statistical controls against random and equal-sized boundary sets.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_report(path: str | Path) -> Path:
    report_path = Path(path)
    report_path.write_text(render_markdown(build_qaf_audit()), encoding="utf-8")
    return report_path


if __name__ == "__main__":
    write_report(Path("muqattaat theory") / "qaf_recursive_branching_audit.md")

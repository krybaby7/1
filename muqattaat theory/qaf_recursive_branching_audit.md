# Surah Qaf Recursive Branching Audit

## Mechanical Results

- Level 5 length: 151
- Level 5 counts: {'Qaf': 1, 'Alif': 50, 'Fa': 37, 'Lam': 32, 'Mim': 24, 'Ya': 7}
- Computed major sections: [(1, 21), (22, 43), (44, 45)]
- Computed subsections: [(1, 8), (9, 16), (17, 21), (22, 29), (30, 38), (39, 43), (44, 45)]
- Computed Level-4 groups: [(1, 3), (4, 6), (7, 8), (9, 11), (12, 14), (15, 16), (17, 18), (19, 21), (22, 24), (25, 27), (28, 29), (30, 32), (33, 35), (36, 38), (39, 40), (41, 43), (44, 45)]

## Boundary Comparison

- Major-section mismatches: none
- Subsection mismatches: none
- Group mismatches: [(9, (22, 24), (22, 23)), (10, (25, 27), (24, 27))]

## Textual Audit

- Verses 1-3 (strong): Opening oath and the disbelievers' objection to warning/resurrection form a compact unit.
- Verses 4-6 (mixed): Verse 4 answers resurrection doubt; verse 5 returns to denial; verse 6 starts sky-sign language.
- Verses 7-8 (mixed): Earth signs continue naturally from verse 6, so the 6/7 boundary is not a clean thematic break.
- Verses 9-11 (strong): Rain, vegetation, provision, and revivification make a coherent causal chain.
- Verses 12-14 (strong): The destroyed-nations list is cleanly bounded and ends with the fulfilled threat.
- Verses 15-16 (moderate): Both verses return to creation and divine knowledge, but verse 15 also closes the first-creation argument.
- Verses 17-18 (strong): The recording angels are a tight two-verse unit.
- Verses 19-21 (strong): Death, horn, and arrival of each soul form the threshold into judgment.
- Verses 22-29 (strong at subsection level, weak at supplied group level): The judgment dialogue holds together, but mechanical groups are 22-24 / 25-27 / 28-29, not supplied 22-23 / 24-27 / 28-29.
- Verses 30-38 (moderate): Hell, Paradise, righteous traits, destroyed generations, and creation without weariness are judgment-themed but internally varied.
- Verses 39-43 (strong): Direct prophetic instruction at 39-40, then resurrection/caller material at 41-43.
- Verses 44-45 (moderate): Final gathering and concluding instruction fit a closing unit, though verse 44 continues the resurrection scene from 41-43.

## Provisional Single-Letter Predictions

These predictions use standard Arabic letter-name spellings with terminal hamza omitted. They are useful targets for future blind testing, but they are not yet confirmed source-specific rules.

Spelling sources used for these provisional rules: [OpenLearn Arabic alphabet table](https://www.open.edu/openlearn/mod/oucontent/view.php?id=144236&section=3) and [Kalimah Center Arabic alphabet guide](https://kalimah-center.com/arabic-alphabet/).

### Sad

- Level 5 length: 207
- Level 5 counts: {'Sad': 1, 'Alif': 63, 'Dal': 5, 'Lam': 47, 'Fa': 37, 'Mim': 41, 'Ya': 13}
- Major sections: [(1, 26), (27, 48), (49, 74), (75, 88)]
- Subsections: [(1, 9), (10, 17), (18, 26), (27, 34), (35, 43), (44, 48), (49, 57), (58, 65), (66, 74), (75, 82), (83, 88)]
- Groups: [(1, 3), (4, 6), (7, 9), (10, 12), (13, 15), (16, 17), (18, 20), (21, 23), (24, 26), (27, 29), (30, 32), (33, 34), (35, 37), (38, 40), (41, 43), (44, 45), (46, 48), (49, 51), (52, 54), (55, 57), (58, 60), (61, 63), (64, 65), (66, 68), (69, 71), (72, 74), (75, 77), (78, 80), (81, 82), (83, 85), (86, 88)]

### Nun

- Level 5 length: 234
- Level 5 counts: {'Nun': 32, 'Waw': 80, 'Alif': 63, 'Lam': 25, 'Fa': 25, 'Mim': 8, 'Ya': 1}
- Major sections: [(1, 27), (28, 52)]
- Subsections: [(1, 9), (10, 18), (19, 27), (28, 36), (37, 44), (45, 52)]
- Groups: [(1, 3), (4, 6), (7, 9), (10, 12), (13, 15), (16, 18), (19, 21), (22, 24), (25, 27), (28, 30), (31, 33), (34, 36), (37, 39), (40, 42), (43, 44), (45, 47), (48, 50), (51, 52)]

## Verdict

The Qaf recursion and high-level boundaries reproduce mechanically, but there is an algorithmic mismatch in supplied groups 9 and 10.

## Next Proof Steps

1. Resolve whether groups 9 and 10 are allowed to depart from strict Level-4 parent runs.
2. Freeze a full branching table before testing any new surah.
3. Generate Sad and Nun predictions without reading their themes first.
4. Compare predictions against independent human or published structural annotations.
5. Run statistical controls against random and equal-sized boundary sets.

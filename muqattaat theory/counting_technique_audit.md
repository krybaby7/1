# Counting Technique Audit

## Question

Did the validation harness use the correct recursive counting technique, or did it depend on a vague reconstruction?

## What We Implemented

The current harness uses this convention:

- The seed letter is level 0.
- Level 1 is the first phonetic expansion.
- Level 5 is the fifth expansion from the seed.
- Terminal hamza is omitted from letter names such as Fa and Ya.
- For Surah Qaf, the first 45 letters of the level-5 string are mapped to the 45 verses.
- Parent letters from earlier levels are used to derive hierarchical verse groups.

For Qaf:

```text
Qaf -> Qaf Alif Fa
Alif -> Alif Lam Fa
Fa -> Fa Alif
Lam -> Lam Alif Mim
Mim -> Mim Ya Mim
Ya -> Ya Alif
```

This gives:

```text
Level 0: 1
Level 1: 3
Level 2: 8
Level 3: 21
Level 4: 56
Level 5: 151
Level 6: 409
```

## External Trace Found

A public Blogging Theology video, "Did the Qur'an Hide a Secret Algorithm for 1400 Years?", is the strongest source trace found so far:

https://www.youtube.com/watch?v=-8P-D_agsdc

Search-accessible transcript snippets for that video describe:

- level zero as the initial seed letter
- level one as the first branching
- hierarchical grouping by parent letters
- Surah Qaf reaching 151 letters at the fifth hierarchical iteration
- using 45 letters from the 151 for the 45 verses

This substantially supports the counting convention used for Qaf. However, it is still not the same as having a formal written specification from Sabri Ben Rommane/Ben Raman.

## Variant Checks

Alternative conventions do not reproduce the Qaf claim:

| Convention | Level-5 Qaf length | Result |
|---|---:|---|
| Terminal hamza omitted | 151 | Matches the Qaf claim |
| Terminal hamza counted as a non-branching leaf | 179 | Does not match |
| Terminal hamza counted and expanded | 254 | Does not match |
| Treating Qaf-Alif-Fa as level 0 and expanding five times | 409 | Does not match |
| Calling the sixth expansion "level 5" | 409 | Does not match |

## Conclusion

The current counting technique is likely correct for reproducing the Qaf demonstration because it is the only tested convention that gives the claimed 151-letter level-5 result and it matches the public video trace.

But the Sad/Nun validation remains provisional because we still do not have a source-specific branching table for Sad and Nun. Their negative validation result should be read as:

> The standard-spelling reconstruction for Sad and Nun failed this test, not necessarily the fully specified original theory.

## Next Required Data

To make the counting technique fully secure, we still need one of these:

1. Sabri's exact written branching table for all letters used in the single-letter cases.
2. A transcript excerpt or slide that explicitly lists the Sad and Nun expansions.
3. A rule for whether every terminal hamza is always omitted, and whether this also applies outside Qaf.
4. A rule for compound muqattaat before testing compound-letter surahs.

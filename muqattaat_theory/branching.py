from dataclasses import dataclass


Range = tuple[int, int]


@dataclass(frozen=True)
class ExpansionResult:
    """A completed expansion plus parent links for tracing hierarchy."""

    levels: list[list[str]]
    parents: list[list[int]]

    @property
    def sequence(self) -> list[str]:
        return self.levels[-1]

    def ancestor_index(self, level: int, index: int, target_level: int) -> int:
        if target_level < 0 or target_level > level:
            raise ValueError("target_level must be between 0 and level")

        current_level = level
        current_index = index
        while current_level > target_level:
            current_index = self.parents[current_level - 1][current_index]
            current_level -= 1
        return current_index

    def runs(self, parent_level: int, limit: int | None = None) -> list[Range]:
        if parent_level < 0 or parent_level >= len(self.levels):
            raise ValueError("parent_level must reference an existing ancestor level")

        sequence_length = len(self.sequence)
        if limit is None:
            limit = sequence_length
        if limit < 1 or limit > sequence_length:
            raise ValueError("limit must be between 1 and the expanded sequence length")

        final_level = len(self.levels) - 1
        ranges: list[Range] = []
        start = 1
        current_parent = self.ancestor_index(final_level, 0, parent_level)

        for verse_number in range(2, limit + 1):
            parent = self.ancestor_index(final_level, verse_number - 1, parent_level)
            if parent != current_parent:
                ranges.append((start, verse_number - 1))
                start = verse_number
                current_parent = parent

        ranges.append((start, limit))
        return ranges


@dataclass(frozen=True)
class BranchingModel:
    rules: dict[str, tuple[str, ...]]

    def expand(self, seed: list[str], levels: int) -> ExpansionResult:
        if levels < 0:
            raise ValueError("levels must be non-negative")

        expanded_levels = [list(seed)]
        parents: list[list[int]] = []

        for _ in range(levels):
            next_level: list[str] = []
            next_parents: list[int] = []
            for parent_index, letter in enumerate(expanded_levels[-1]):
                try:
                    children = self.rules[letter]
                except KeyError as exc:
                    raise KeyError(f"Missing branching rule for {letter}") from exc
                next_level.extend(children)
                next_parents.extend([parent_index] * len(children))
            expanded_levels.append(next_level)
            parents.append(next_parents)

        return ExpansionResult(expanded_levels, parents)


def compare_ranges(computed: list[Range], supplied: list[Range]) -> list[tuple[int, Range | None, Range | None]]:
    longest = max(len(computed), len(supplied))
    mismatches: list[tuple[int, Range | None, Range | None]] = []
    for index in range(longest):
        computed_range = computed[index] if index < len(computed) else None
        supplied_range = supplied[index] if index < len(supplied) else None
        if computed_range != supplied_range:
            mismatches.append((index + 1, computed_range, supplied_range))
    return mismatches


def qaf_branching_model() -> BranchingModel:
    return BranchingModel(
        {
            "Qaf": ("Qaf", "Alif", "Fa"),
            "Alif": ("Alif", "Lam", "Fa"),
            "Fa": ("Fa", "Alif"),
            "Lam": ("Lam", "Alif", "Mim"),
            "Mim": ("Mim", "Ya", "Mim"),
            "Ya": ("Ya", "Alif"),
        }
    )


def standard_single_letter_model() -> BranchingModel:
    """Provisional model using standard letter-name spellings with terminal hamza omitted."""

    rules = dict(qaf_branching_model().rules)
    rules.update(
        {
            "Sad": ("Sad", "Alif", "Dal"),
            "Dal": ("Dal", "Alif", "Lam"),
            "Nun": ("Nun", "Waw", "Nun"),
            "Waw": ("Waw", "Alif", "Waw"),
        }
    )
    return BranchingModel(rules)

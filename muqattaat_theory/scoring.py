from dataclasses import dataclass
from random import Random

from muqattaat_theory.branching import Range


@dataclass(frozen=True)
class BoundaryScore:
    exact: int
    near: int
    miss: int
    omitted: int
    score: float
    precision: float
    recall: float


def ranges_to_boundaries(ranges: list[Range]) -> list[int]:
    return [end for _, end in ranges[:-1]]


def boundary_score(predicted: list[int], observed: list[int], near_tolerance: int = 1) -> BoundaryScore:
    predicted = sorted(predicted)
    observed = sorted(observed)
    exact = 0
    near = 0
    miss = 0
    used_observed: set[int] = set()
    used_predicted: set[int] = set()

    for predicted_index, boundary in enumerate(predicted):
        for observed_index, observed_boundary in enumerate(observed):
            if observed_index in used_observed:
                continue
            if boundary != observed_boundary:
                continue
            exact += 1
            used_observed.add(observed_index)
            used_predicted.add(predicted_index)
            break

    for predicted_index, boundary in enumerate(predicted):
        if predicted_index in used_predicted:
            continue
        candidates = [
            (abs(boundary - observed_boundary), observed_index)
            for observed_index, observed_boundary in enumerate(observed)
            if observed_index not in used_observed and abs(boundary - observed_boundary) <= near_tolerance
        ]
        if candidates:
            near += 1
            _, observed_index = min(candidates)
            used_observed.add(observed_index)
            used_predicted.add(predicted_index)
        else:
            miss += 1

    omitted = len(observed) - len(used_observed)
    denominator = len(observed) or 1
    score = (exact + (near * 0.5)) / denominator
    matched = exact + near
    precision = matched / len(predicted) if predicted else 0.0
    recall = matched / len(observed) if observed else 0.0
    return BoundaryScore(exact=exact, near=near, miss=miss, omitted=omitted, score=score, precision=precision, recall=recall)


def segment_overlap_score(predicted: list[Range], observed: list[Range]) -> float:
    predicted_sets = [_range_to_set(item) for item in predicted]
    observed_sets = [_range_to_set(item) for item in observed]
    if not predicted_sets:
        return 0.0

    scores = []
    for predicted_set in predicted_sets:
        best = 0.0
        for observed_set in observed_sets:
            union = predicted_set | observed_set
            if union:
                best = max(best, len(predicted_set & observed_set) / len(union))
        scores.append(best)

    return sum(scores) / len(scores)


def equal_size_boundaries(total_verses: int, segment_count: int) -> list[int]:
    if total_verses < 2:
        raise ValueError("total_verses must be at least 2")
    if segment_count < 2:
        raise ValueError("segment_count must be at least 2")
    if segment_count > total_verses:
        raise ValueError("segment_count cannot exceed total_verses")

    return [round(total_verses * index / segment_count) for index in range(1, segment_count)]


def equal_size_ranges(total_verses: int, segment_count: int) -> list[Range]:
    return ranges_from_boundaries(equal_size_boundaries(total_verses, segment_count), total_verses)


def ranges_from_boundaries(boundaries: list[int], total_verses: int) -> list[Range]:
    ranges: list[Range] = []
    start = 1
    for boundary in sorted(boundaries):
        if boundary < start or boundary >= total_verses:
            raise ValueError("boundaries must be sorted cutpoints inside the verse range")
        ranges.append((start, boundary))
        start = boundary + 1
    ranges.append((start, total_verses))
    return ranges


def deterministic_random_boundaries(total_verses: int, boundary_count: int, seed: int) -> list[int]:
    if total_verses < 2:
        raise ValueError("total_verses must be at least 2")
    if boundary_count < 0:
        raise ValueError("boundary_count must be non-negative")
    if boundary_count >= total_verses:
        raise ValueError("boundary_count must be less than total_verses")

    rng = Random(seed)
    return sorted(rng.sample(range(1, total_verses), boundary_count))


def discourse_marker_boundaries(
    verse_texts: list[str],
    boundary_count: int,
    marker_weights: dict[str, int],
) -> list[int]:
    scored_boundaries: list[tuple[int, int]] = []

    for verse_index, text in enumerate(verse_texts[1:], start=2):
        stripped = text.strip()
        score = 0
        for marker, weight in marker_weights.items():
            if stripped.startswith(marker):
                score = max(score, weight)
        if score > 0:
            scored_boundaries.append((score, verse_index - 1))

    scored_boundaries.sort(key=lambda item: (-item[0], item[1]))
    selected = [boundary for _, boundary in scored_boundaries[:boundary_count]]

    if len(selected) < boundary_count:
        for boundary in equal_size_boundaries(len(verse_texts), boundary_count + 1):
            if boundary not in selected:
                selected.append(boundary)
            if len(selected) == boundary_count:
                break

    return sorted(selected)


def theme_crossing_rate(predicted: list[Range], observed: list[Range]) -> tuple[float, float]:
    if not predicted:
        return (0.0, 0.0)

    violations = 0
    severe = 0
    for predicted_range in predicted:
        predicted_set = _range_to_set(predicted_range)
        coverages = sorted(
            [len(predicted_set & _range_to_set(observed_range)) / len(predicted_set) for observed_range in observed],
            reverse=True,
        )
        if len(coverages) >= 2 and coverages[1] >= 0.25:
            violations += 1
        if len(coverages) >= 2 and coverages[1] >= 0.40:
            severe += 1

    return (violations / len(predicted), severe / len(predicted))


def ensure_annotation_usable(annotation: dict) -> None:
    if annotation.get("contaminated"):
        raise ValueError("annotation packet is contaminated")
    if "major_ranges" not in annotation:
        raise ValueError("annotation packet is missing major_ranges")
    if not annotation["major_ranges"]:
        raise ValueError("annotation packet has empty major_ranges")


def _range_to_set(item: Range) -> set[int]:
    start, end = item
    if start > end:
        raise ValueError("range start cannot exceed range end")
    return set(range(start, end + 1))

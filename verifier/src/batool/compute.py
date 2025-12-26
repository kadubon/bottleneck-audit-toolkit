from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass
class TimeComponentResult:
    label: str | None
    evidence_strength: str | None
    allreduce_fraction: float
    checkpoint_fraction: float
    known_total_ms: int
    reason: str | None


def _evidence_strength(paired_count: int) -> str:
    if paired_count >= 10:
        return "high"
    if paired_count >= 3:
        return "medium"
    return "low"


def compute_time_component(
    step_total_ms: int,
    allreduce_total_ms: int,
    checkpoint_total_ms: int,
    allreduce_pairs: int,
    checkpoint_pairs: int,
) -> TimeComponentResult:
    known_total_ms = step_total_ms + allreduce_total_ms + checkpoint_total_ms
    paired_total = allreduce_pairs + checkpoint_pairs
    if known_total_ms == 0 or paired_total == 0:
        return TimeComponentResult(
            label=None,
            evidence_strength=None,
            allreduce_fraction=0.0,
            checkpoint_fraction=0.0,
            known_total_ms=known_total_ms,
            reason="insufficient paired durations",
        )

    allreduce_fraction = allreduce_total_ms / known_total_ms
    checkpoint_fraction = checkpoint_total_ms / known_total_ms

    label = None
    if allreduce_fraction >= 0.5:
        label = "ALLREDUCE_DOMINANT"
    elif checkpoint_fraction >= 0.5:
        label = "CHECKPOINT_DOMINANT"

    if label is None:
        return TimeComponentResult(
            label=None,
            evidence_strength=None,
            allreduce_fraction=allreduce_fraction,
            checkpoint_fraction=checkpoint_fraction,
            known_total_ms=known_total_ms,
            reason="no dominant fraction",
        )

    return TimeComponentResult(
        label=label,
        evidence_strength=_evidence_strength(paired_total),
        allreduce_fraction=allreduce_fraction,
        checkpoint_fraction=checkpoint_fraction,
        known_total_ms=known_total_ms,
        reason=None,
    )


def compute_step_end_missing_rate(step_start: int, step_end: int) -> float:
    if step_start <= 0:
        return 0.0
    denom = max(step_start, step_end)
    return round(1.0 - (step_end / denom), 6)


def summarize_counts(counts: Dict[str, int]) -> Dict[str, int]:
    summary = dict(counts)
    if "events_total" not in summary:
        summary["events_total"] = sum(v for k, v in counts.items() if k != "events_total")
    return summary

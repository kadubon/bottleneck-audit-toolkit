from __future__ import annotations

import json
from pathlib import Path
from typing import Tuple

from . import __version__
from .compute import compute_time_component, compute_step_end_missing_rate, summarize_counts
from .digest import compute_input_digest
from .load import load_events
from .validate import ValidationResult, validate_events


def _claim_useful_compute_floor(step_end_count: int) -> dict:
    return {
        "type": "useful_compute_floor",
        "value": step_end_count,
        "unit": "steps",
        "evidence": {
            "observed_step_end_count": step_end_count,
            "note": "Lower bound from observed STEP_END events; not a correctness proof.",
        },
    }


def _claim_dominant_time_component(result, allreduce_pairs, checkpoint_pairs) -> dict:
    return {
        "type": "dominant_time_component",
        "label": result.label,
        "evidence_strength": result.evidence_strength,
        "basis": {
            "allreduce_fraction": round(result.allreduce_fraction, 6),
            "checkpoint_fraction": round(result.checkpoint_fraction, 6),
            "known_total_ms": result.known_total_ms,
            "paired_counts": {
                "allreduce": allreduce_pairs,
                "checkpoint": checkpoint_pairs,
            },
            "note": "Evidence strength is derived from paired event counts.",
        },
    }


def _claim_integrity(status: str, contract_ok: bool) -> dict:
    return {
        "type": "integrity",
        "status": status,
        "contract_ok": contract_ok,
    }


def _add_missing_pair_non_claims(missing_pairs: dict, non_claims: list) -> None:
    if missing_pairs.get("STEP", 0) > 0:
        non_claims.append(
            {
                "topic": "step_pairing",
                "reason": f"missing STEP_END for {missing_pairs['STEP']} step(s)",
            }
        )
    if missing_pairs.get("CHECKPOINT", 0) > 0:
        non_claims.append(
            {
                "topic": "checkpoint_pairing",
                "reason": f"missing CHECKPOINT_END for {missing_pairs['CHECKPOINT']} checkpoint(s)",
            }
        )
    if missing_pairs.get("ALLREDUCE", 0) > 0:
        non_claims.append(
            {
                "topic": "allreduce_pairing",
                "reason": f"missing ALLREDUCE_END for {missing_pairs['ALLREDUCE']} op(s)",
            }
        )


def build_certificate(events: list, validation: ValidationResult, strict: bool) -> Tuple[dict, int]:
    input_digest = compute_input_digest(events)

    counts = summarize_counts(validation.counts)
    step_start = counts.get("STEP_START", 0)
    step_end = counts.get("STEP_END", 0)

    step_end_missing_rate = compute_step_end_missing_rate(step_start, step_end)

    timing = {
        "step_total_ms": validation.step_total_ms,
        "allreduce_total_ms": validation.allreduce_total_ms,
        "checkpoint_total_ms": validation.checkpoint_total_ms,
        "known_total_ms": (
            validation.step_total_ms
            + validation.allreduce_total_ms
            + validation.checkpoint_total_ms
        ),
    }

    claims = []
    non_claims = []

    if step_end > 0:
        claims.append(_claim_useful_compute_floor(step_end))
        if step_end_missing_rate > 0:
            non_claims.append(
                {
                    "topic": "step_completeness",
                    "reason": "some STEP_END events are missing",
                }
            )
    else:
        non_claims.append(
            {
                "topic": "useful_compute_floor",
                "reason": "no STEP_END events observed",
            }
        )

    time_component = compute_time_component(
        validation.step_total_ms,
        validation.allreduce_total_ms,
        validation.checkpoint_total_ms,
        validation.allreduce_pairs,
        validation.checkpoint_pairs,
    )

    time_component_undecidable = False
    if time_component.label is not None:
        claims.append(
            _claim_dominant_time_component(
                time_component, validation.allreduce_pairs, validation.checkpoint_pairs
            )
        )
    else:
        reason = time_component.reason or "insufficient data"
        non_claims.append({"topic": "dominant_time_component", "reason": reason})
        if time_component.reason == "insufficient paired durations":
            time_component_undecidable = True
        elif time_component.reason == "no dominant fraction":
            time_component_undecidable = False
        else:
            time_component_undecidable = True

    _add_missing_pair_non_claims(validation.missing_pairs, non_claims)

    integrity_status = "ALERT" if validation.integrity_alerts > 0 else "OK"

    if integrity_status == "ALERT":
        non_claims.append(
            {
                "topic": "usefulness_under_integrity_alert",
                "reason": "integrity alerts present; interpret claims with caution",
            }
        )

    undecidable_reasons = list(validation.undecidable_reasons)
    if time_component_undecidable:
        undecidable_reasons.append("insufficient_data_for_time_component")

    if validation.reject_reasons:
        verdict = "REJECT"
    else:
        undecidable = bool(undecidable_reasons)
        if undecidable:
            verdict = "UNDECIDABLE"
        elif claims:
            verdict = "VERIFIED"
        else:
            verdict = "UNDECIDABLE"

    contract_ok = len(validation.obligations_violated) == 0
    claims.append(_claim_integrity(integrity_status, contract_ok))

    verdict_undecidable = undecidable_reasons if verdict != "REJECT" else []

    certificate = {
        "schema_version": "1.0.0",
        "tool": {"name": "batool", "version": __version__},
        "input_digest": input_digest,
        "run_id": validation.run_id or "",
        "strict_mode": strict,
        "verdict": verdict,
        "verdict_reasons": {
            "reject": validation.reject_reasons,
            "undecidable": verdict_undecidable,
        },
        "claims": claims,
        "non_claims": non_claims,
        "extensions": {},
        "obligations": {
            "satisfied": validation.obligations_satisfied,
            "violated": validation.obligations_violated,
        },
        "data_quality": {
            "counts": counts,
            "step_end_missing_rate": step_end_missing_rate,
            "duplicates_detected": validation.duplicates_detected,
            "clock_skew_flags": validation.clock_skew_flags,
        },
        "timing": timing,
    }

    if verdict == "UNDECIDABLE":
        if not verdict_undecidable:
            non_claims.append(
                {"topic": "verdict_undecidable", "reason": "unspecified"}
            )
        else:
            for reason in verdict_undecidable:
                non_claims.append({"topic": "verdict_undecidable", "reason": reason})

    if verdict == "REJECT":
        certificate["diagnostics"] = {
            "claims": claims,
            "note": "Informational only; verification rejected.",
        }
        certificate["claims"] = []
        non_claims.append(
            {
                "topic": "verifier_reject",
                "reason": "verification rejected; diagnostics are informational only",
            }
        )

    exit_code = 0 if verdict == "VERIFIED" else 1 if verdict == "UNDECIDABLE" else 2
    return certificate, exit_code


def verify_file(input_path: Path, out_path: Path, human_path: Path, strict: bool) -> int:
    events = load_events(input_path)
    validation = validate_events(events, strict)
    certificate, exit_code = build_certificate(events, validation, strict)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    human_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8") as handle:
        json.dump(certificate, handle, indent=2, sort_keys=True)
        handle.write("\n")

    from .render import render_summary

    summary = render_summary(certificate)
    with human_path.open("w", encoding="utf-8") as handle:
        handle.write(summary)

    return exit_code

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import jsonschema

from .digest import canonical_json_bytes

TOLERANCE_NS = 5_000_000_000

OBLIGATION_ORDER = [
    "schema_valid",
    "schema_version_supported",
    "payload_valid",
    "run_id_consistent",
    "event_id_unique",
    "seq_strictly_increasing",
    "clock_monotonic_with_tolerance",
    "pairing_complete",
    "tamper_checks_passed",
]

PAYLOAD_SPECS = {
    "RUN_START": {},
    "RUN_END": {},
    "STEP_START": {"step_index": int},
    "STEP_END": {"step_index": int, "duration_ms": int},
    "ALLREDUCE_START": {"op_id": str},
    "ALLREDUCE_END": {"op_id": str, "duration_ms": int, "bytes": int},
    "CHECKPOINT_START": {"ckpt_id": str},
    "CHECKPOINT_END": {"ckpt_id": str, "duration_ms": int, "bytes_written": int},
    "POWER_SAMPLE": {"watts": int},
    "INTEGRITY_ALERT": {"kind": str, "details": str},
    "LOG_DIGEST_CLAIM": {"target_event_id": str, "claimed_sha256": str},
}


@dataclass
class ValidationResult:
    run_id: str | None
    counts: Dict[str, int]
    reject_reasons: List[str]
    undecidable_reasons: List[str]
    duplicates_detected: bool
    clock_skew_flags: int
    step_pairs: int
    allreduce_pairs: int
    checkpoint_pairs: int
    step_total_ms: int
    allreduce_total_ms: int
    checkpoint_total_ms: int
    integrity_alerts: int
    missing_pairs: Dict[str, int]
    obligations_satisfied: List[str]
    obligations_violated: List[str]


def _schema_path() -> Path:
    return Path(__file__).resolve().parents[3] / "schema" / "event.schema.json"


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_payload(event: dict, reject_reasons: List[str]) -> bool:
    payload_valid = True
    event_type = event.get("type")
    payload = event.get("payload")
    spec = PAYLOAD_SPECS.get(event_type)
    if spec is None:
        reject_reasons.append(f"unknown_event_type:{event_type}")
        return False
    if not isinstance(payload, dict):
        reject_reasons.append(f"payload_not_object event_id={event.get('event_id')}")
        return False
    for key, expected_type in spec.items():
        if key not in payload:
            reject_reasons.append(f"payload_missing:{key} event_id={event.get('event_id')}")
            payload_valid = False
            continue
        value = payload.get(key)
        if expected_type is int:
            if not _is_int(value):
                reject_reasons.append(f"payload_type:{key} event_id={event.get('event_id')}")
                payload_valid = False
        elif not isinstance(value, expected_type):
            reject_reasons.append(f"payload_type:{key} event_id={event.get('event_id')}")
            payload_valid = False
    return payload_valid


def validate_events(events: List[dict], strict: bool) -> ValidationResult:
    reject_reasons: List[str] = []
    undecidable_reasons: List[str] = []
    counts: Dict[str, int] = {}
    duplicates_detected = False
    clock_skew_flags = 0
    integrity_alerts = 0

    schema_valid = True
    schema_version_supported = True
    payload_valid = True
    run_id_consistent = True
    event_id_unique = True
    seq_increasing = True
    clock_ok = True
    pairing_complete = True
    tamper_ok = True

    if not events:
        reject_reasons.append("no_events")
        schema_valid = False

    validator = None
    if events:
        schema_path = _schema_path()
        with schema_path.open("r", encoding="utf-8") as handle:
            schema_data = json.load(handle)
        validator = jsonschema.Draft202012Validator(schema_data)

    run_id = None
    event_id_seen: Dict[str, dict] = {}
    last_seq: Dict[Tuple[str, str, str], int] = {}
    last_ts: Dict[Tuple[str, str, str], int] = {}

    open_step: Dict[int, dict] = {}
    open_ckpt: Dict[str, dict] = {}
    open_allreduce: Dict[str, dict] = {}

    step_pairs = 0
    allreduce_pairs = 0
    checkpoint_pairs = 0
    step_total_ms = 0
    allreduce_total_ms = 0
    checkpoint_total_ms = 0

    reject_seen = set()
    undecidable_seen = set()

    def add_reject(reason: str, dedupe: bool = False) -> None:
        if dedupe:
            if reason in reject_seen:
                return
            reject_seen.add(reason)
        reject_reasons.append(reason)

    def add_undecidable(reason: str, dedupe: bool = False) -> None:
        if dedupe:
            if reason in undecidable_seen:
                return
            undecidable_seen.add(reason)
        undecidable_reasons.append(reason)

    for event in events:
        if validator is not None:
            errors = sorted(validator.iter_errors(event), key=lambda e: e.path)
            if errors:
                schema_valid = False
                add_reject(f"schema_invalid event_id={event.get('event_id')}")

        if not _validate_payload(event, reject_reasons):
            payload_valid = False

        counts[event.get("type")] = counts.get(event.get("type"), 0) + 1

        if event.get("type") == "INTEGRITY_ALERT":
            integrity_alerts += 1

        current_run_id = event.get("run_id")
        if run_id is None:
            run_id = current_run_id
        elif current_run_id != run_id:
            run_id_consistent = False
            add_reject("run_id_inconsistent", dedupe=True)

        schema_version = event.get("schema_version")
        if not isinstance(schema_version, str) or not schema_version.startswith("1."):
            schema_version_supported = False
            add_reject("schema_version_unsupported", dedupe=True)

        event_id = event.get("event_id")
        if event_id in event_id_seen:
            duplicates_detected = True
            event_id_unique = False
            add_reject(f"duplicate_event_id:{event_id}")
        else:
            event_id_seen[event_id] = event

        source = event.get("source") or {}
        source_key = (source.get("host"), source.get("process"), source.get("device"))

        seq = event.get("seq")
        if not _is_int(seq):
            seq_increasing = False
            add_reject(f"seq_not_int event_id={event_id}")
        else:
            if source_key in last_seq and seq <= last_seq[source_key]:
                seq_increasing = False
                add_reject(f"seq_not_increasing event_id={event_id}")
            last_seq[source_key] = seq

        ts = event.get("ts_unix_ns")
        if not _is_int(ts):
            clock_ok = False
            add_reject(f"ts_not_int event_id={event_id}")
        else:
            if source_key in last_ts and ts < last_ts[source_key]:
                clock_skew_flags += 1
                delta = last_ts[source_key] - ts
                if strict:
                    clock_ok = False
                    add_reject(f"clock_decrease_strict event_id={event_id}")
                elif delta > TOLERANCE_NS:
                    clock_ok = False
                    add_undecidable(
                        f"clock_skew_exceeds_tolerance event_id={event_id}"
                    )
            last_ts[source_key] = ts

        event_type = event.get("type")
        payload = event.get("payload") or {}

        if event_type == "STEP_START":
            step_index = payload.get("step_index")
            if step_index in open_step:
                pairing_complete = False
                add_reject(f"duplicate_step_start:{step_index}")
            else:
                open_step[step_index] = event
        elif event_type == "STEP_END":
            step_index = payload.get("step_index")
            if step_index not in open_step:
                pairing_complete = False
                add_reject(f"step_end_without_start:{step_index}")
            else:
                open_step.pop(step_index)
                step_pairs += 1
                duration_ms = payload.get("duration_ms")
                if _is_int(duration_ms):
                    step_total_ms += duration_ms
        elif event_type == "CHECKPOINT_START":
            ckpt_id = payload.get("ckpt_id")
            if ckpt_id in open_ckpt:
                pairing_complete = False
                add_reject(f"duplicate_checkpoint_start:{ckpt_id}")
            else:
                open_ckpt[ckpt_id] = event
        elif event_type == "CHECKPOINT_END":
            ckpt_id = payload.get("ckpt_id")
            if ckpt_id not in open_ckpt:
                pairing_complete = False
                add_reject(f"checkpoint_end_without_start:{ckpt_id}")
            else:
                open_ckpt.pop(ckpt_id)
                checkpoint_pairs += 1
                duration_ms = payload.get("duration_ms")
                if _is_int(duration_ms):
                    checkpoint_total_ms += duration_ms
        elif event_type == "ALLREDUCE_START":
            op_id = payload.get("op_id")
            if op_id in open_allreduce:
                pairing_complete = False
                add_reject(f"duplicate_allreduce_start:{op_id}")
            else:
                open_allreduce[op_id] = event
        elif event_type == "ALLREDUCE_END":
            op_id = payload.get("op_id")
            if op_id not in open_allreduce:
                pairing_complete = False
                add_reject(f"allreduce_end_without_start:{op_id}")
            else:
                open_allreduce.pop(op_id)
                allreduce_pairs += 1
                duration_ms = payload.get("duration_ms")
                if _is_int(duration_ms):
                    allreduce_total_ms += duration_ms

    missing_pairs: Dict[str, int] = {
        "STEP": len(open_step),
        "CHECKPOINT": len(open_ckpt),
        "ALLREDUCE": len(open_allreduce),
    }
    if any(count > 0 for count in missing_pairs.values()):
        pairing_complete = False
        if strict:
            add_reject("missing_end_event", dedupe=True)
        else:
            add_undecidable("missing_end_event", dedupe=True)

    for event in events:
        if event.get("type") != "LOG_DIGEST_CLAIM":
            continue
        payload = event.get("payload") or {}
        target_id = payload.get("target_event_id")
        claimed = payload.get("claimed_sha256")
        target_event = event_id_seen.get(target_id)
        if target_event is None:
            tamper_ok = False
            add_reject(f"digest_claim_target_missing:{target_id}")
            continue
        digest = hashlib.sha256(canonical_json_bytes(target_event)).hexdigest()
        if not isinstance(claimed, str) or claimed.lower() != digest:
            tamper_ok = False
            add_reject(f"digest_claim_mismatch:{target_id}")

    counts["events_total"] = len(events)

    obligations_status = {
        "schema_valid": schema_valid,
        "schema_version_supported": schema_version_supported,
        "payload_valid": payload_valid,
        "run_id_consistent": run_id_consistent,
        "event_id_unique": event_id_unique,
        "seq_strictly_increasing": seq_increasing,
        "clock_monotonic_with_tolerance": clock_ok,
        "pairing_complete": pairing_complete,
        "tamper_checks_passed": tamper_ok,
    }

    obligations_satisfied = [key for key in OBLIGATION_ORDER if obligations_status.get(key)]
    obligations_violated = [key for key in OBLIGATION_ORDER if not obligations_status.get(key)]

    return ValidationResult(
        run_id=run_id,
        counts=counts,
        reject_reasons=reject_reasons,
        undecidable_reasons=undecidable_reasons,
        duplicates_detected=duplicates_detected,
        clock_skew_flags=clock_skew_flags,
        step_pairs=step_pairs,
        allreduce_pairs=allreduce_pairs,
        checkpoint_pairs=checkpoint_pairs,
        step_total_ms=step_total_ms,
        allreduce_total_ms=allreduce_total_ms,
        checkpoint_total_ms=checkpoint_total_ms,
        integrity_alerts=integrity_alerts,
        missing_pairs=missing_pairs,
        obligations_satisfied=obligations_satisfied,
        obligations_violated=obligations_violated,
    )

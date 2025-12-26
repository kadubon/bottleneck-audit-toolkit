from __future__ import annotations


def render_summary(certificate: dict) -> str:
    lines = []
    lines.append("BATool Verification Summary")
    lines.append(f"Verdict: {certificate['verdict']}")
    lines.append(f"Run ID: {certificate['run_id']}")
    digest = certificate["input_digest"]
    lines.append(
        f"Input Digest ({digest['alg']}, {digest['canonicalization']}): {digest['value']}"
    )
    lines.append(f"Strict Mode: {str(certificate['strict_mode']).lower()}")
    lines.append("")
    lines.append("Claims:")
    claims = certificate.get("claims", [])
    if not claims:
        lines.append("- none")
    else:
        for claim in claims:
            ctype = claim.get("type")
            if ctype == "useful_compute_floor":
                lines.append(
                    f"- useful_compute_floor: {claim.get('value')} {claim.get('unit')}"
                )
            elif ctype == "dominant_time_component":
                label = claim.get("label")
                strength = claim.get("evidence_strength")
                lines.append(
                    f"- dominant_time_component: {label} (evidence={strength})"
                )
            elif ctype == "integrity":
                status = claim.get("status")
                contract_ok = str(claim.get("contract_ok")).lower()
                lines.append(f"- integrity: {status} (contract_ok={contract_ok})")
            else:
                lines.append(f"- {ctype}")
    lines.append("")
    lines.append("Reasons:")
    reasons = certificate.get("verdict_reasons", {})
    reject_reasons = reasons.get("reject", [])
    undecidable_reasons = reasons.get("undecidable", [])
    if not reject_reasons and not undecidable_reasons:
        lines.append("- none")
    else:
        for item in reject_reasons:
            lines.append(f"- reject: {item}")
        for item in undecidable_reasons:
            lines.append(f"- undecidable: {item}")
    lines.append("")
    lines.append("Non-claims:")
    non_claims = certificate.get("non_claims", [])
    if not non_claims:
        lines.append("- none")
    else:
        for item in non_claims:
            lines.append(f"- {item.get('topic')}: {item.get('reason')}")
    lines.append("")
    lines.append("Obligations Violated:")
    violated = certificate.get("obligations", {}).get("violated", [])
    if not violated:
        lines.append("- none")
    else:
        for item in violated:
            lines.append(f"- {item}")
    lines.append("")
    lines.append("Data Quality:")
    dq = certificate.get("data_quality", {})
    counts = dq.get("counts", {})
    lines.append(f"- events_total: {counts.get('events_total', 0)}")
    lines.append(f"- step_start: {counts.get('STEP_START', 0)}")
    lines.append(f"- step_end: {counts.get('STEP_END', 0)}")
    lines.append(f"- allreduce_pairs: {counts.get('ALLREDUCE_END', 0)}")
    lines.append(f"- checkpoint_pairs: {counts.get('CHECKPOINT_END', 0)}")
    lines.append(f"- duplicates_detected: {str(dq.get('duplicates_detected', False)).lower()}")
    lines.append(f"- clock_skew_flags: {dq.get('clock_skew_flags', 0)}")
    lines.append(f"- step_end_missing_rate: {dq.get('step_end_missing_rate', 0)}")
    lines.append("")
    return "\n".join(lines) + "\n"

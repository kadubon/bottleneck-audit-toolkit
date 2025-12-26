# Threat Model

BATool is an offline verifier for JSONL event logs. It is designed to **fail closed**: when evidence is missing, inconsistent, or indicates tampering, BATool prefers `UNDECIDABLE` or `REJECT` over guessing.

This document defines what BATool *does* and *does not* attempt to handle, so users can reason about what the certificate means.

## Security and integrity goal (what “protection” means here)

BATool aims to ensure:

- **Soundness of claims**: If a claim appears in the certificate, it is supported by the observed telemetry under the documented assumptions and validation rules.
- **Explicit uncertainty**: If telemetry is incomplete or ambiguous, the verifier emits `UNDECIDABLE` and states why.
- **Fail-closed behavior under violations**: Hard contract violations yield `REJECT`.

BATool does **not** claim to prevent attackers from generating plausible-looking logs. It only provides a rigorous, auditable interpretation of the logs it is given.

## In-scope (handled explicitly)

BATool treats the following as normal or adversarial conditions and responds with explicit reasons, non-claims, and/or rejection:

- **Missing START/END events**
  - Missing END for a paired operation (step/allreduce/checkpoint) triggers `UNDECIDABLE` (or `REJECT` in strict mode).
  - END without a corresponding START triggers `REJECT`.

- **Duplicate identifiers**
  - Duplicate `event_id` triggers `REJECT` (hard violation).

- **Reordering / timestamp anomalies**
  - Small timestamp non-monotonicity (within the configured tolerance) may be flagged but not necessarily rejected.
  - Larger timestamp decreases beyond tolerance trigger `UNDECIDABLE` (or `REJECT` in strict mode).
  - `seq` monotonicity is enforced per `(source.host, source.process, source.device)`.

- **Tampering detectable via explicit digest-claim events**
  - `LOG_DIGEST_CLAIM` can bind an event to a claimed hash.
  - Mismatch between `claimed_sha256` and the computed digest triggers `REJECT`.
  - Missing target event for a `LOG_DIGEST_CLAIM` triggers `REJECT`.

- **Integrity signals inside the log**
  - Presence of `INTEGRITY_ALERT` changes the integrity claim status to `ALERT` and is reflected in `non_claims` as appropriate.

## Out-of-scope (not handled / not claimed)

BATool does not provide guarantees against the following:

- **End-to-end authenticity of the entire log**
  - If an attacker can fabricate *all* events consistently (including digest-claim events), BATool cannot detect fabrication without an external trust anchor.

- **Key management / signatures / secure logging**
  - No cryptographic signing, key rotation, HSM integration, or secure timestamping is implemented.

- **Hardware or platform roots of trust**
  - No TPM/TEE assumptions.
  - No guarantee that device-reported telemetry is truthful.

- **Non-JSONL inputs or parser-level attacks outside the JSON model**
  - BATool assumes it receives well-formed JSONL text. Transport security and storage security are outside scope.

- **Causal attribution / root-cause analysis**
  - BATool does not identify the “true cause” of slowdowns or faults. It provides bounded, auditable statements derived from the provided telemetry.

## Operational note

If you need strong integrity guarantees (e.g., adversaries who can forge logs), treat BATool as one component in a larger system that includes:
- secure log transport and storage,
- cryptographic signing or transparency logs,
- and/or hardware-backed attestation.

BATool’s certificates remain useful in such systems because they provide a deterministic, fail-closed interpretation layer once a trust anchor exists.

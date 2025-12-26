# Bottleneck Audit Toolkit (BATool)

BATool is an **offline, fail-closed verifier** for **JSONL event logs**. It emits:

- a deterministic, machine-readable **certificate** (JSON), and
- a deterministic, human-readable **summary** (text),

while separating **claims** (supported by the observed log) from **non-claims** (what cannot be supported, and why).

## License

- Code and tooling: **Apache-2.0** (see `LICENSE`)
- TeX sources under `paper/`: **CC-BY-4.0** (see file headers)

## Support policy (no support)

This is a research / audit tool provided **"AS IS"**. **No support is provided.**
There are no integration commitments, environment-specific guidance, troubleshooting, SLAs, or maintenance obligations.
Use at your own risk.

## Quickstart (uv)

```bash
uv venv
uv pip install -e ./verifier
batool verify --input ./examples/ok_run/events.jsonl --out /tmp/certificate.json --human /tmp/summary.txt
```

## Quickstart (pip)

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ./verifier
batool verify --input ./examples/ok_run/events.jsonl --out /tmp/certificate.json --human /tmp/summary.txt
```

## Verdicts

- `VERIFIED`: no reject/undecidable triggers, and at least one claim is made.
- `UNDECIDABLE`: missing data or ambiguity (for example missing END events or clock skew beyond tolerance).
- `REJECT`: schema violations, inconsistent run_id, duplicate event_id, tamper mismatch, or strict-mode failures.

## Claims vs non-claims

- Claims are explicitly supported by the observed data under this tool's validation rules.
- Non-claims explain what could not be supported, and why.

This tool does **not** infer causality. It prefers `UNDECIDABLE` / `REJECT` over guessing.

## Strict mode

Use `--strict` to treat any clock decrease or missing END as `REJECT`. This is more conservative and intended for high-integrity pipelines.

## Sample output (summary excerpt)

```
BATool Verification Summary
Verdict: VERIFIED
Run ID: run-ok-001
Input Digest (sha256, KEYSORT_UTF8): 7f2b...

Claims:
- useful_compute_floor: 5 steps
- dominant_bottleneck: ALLREDUCE_TAIL (evidence=high)
- integrity: OK (contract_ok=true)

Non-claims:
- none
```

See `docs/` for:

- certificate format (`docs/CERTIFICATE_FORMAT.md`)
- threat model (`docs/THREAT_MODEL.md`)
- versioning (`docs/VERSIONING.md`)
- reproducibility steps (`docs/REPRODUCIBILITY.md`)

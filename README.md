````markdown
# Bottleneck Audit Toolkit (BATool)

BATool is an offline verifier for JSONL event logs. It is designed to **fail closed** under missing, inconsistent, or adversarial telemetry: when evidence is insufficient, it emits `UNDECIDABLE` or `REJECT` rather than guessing.

BATool emits:
- a machine-readable certificate (`certificate.json`)
- a human-readable one-page summary (`summary.txt`)

Both outputs explicitly separate **claims** (supported by observed data under documented assumptions) from **non-claims** (what is not supported and why), and surface data-quality issues.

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
````

## Quickstart (pip)

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ./verifier
batool verify --input ./examples/ok_run/events.jsonl --out /tmp/certificate.json --human /tmp/summary.txt
```

## Verdicts

* `VERIFIED`: no reject/undecidable triggers, and at least one claim is produced.
* `UNDECIDABLE`: evidence is missing or ambiguous (e.g., missing END events, or clock skew beyond tolerance).
* `REJECT`: contract violations that prevent certification (e.g., schema violations, inconsistent `run_id`, duplicate `event_id`, tamper mismatch, or strict-mode failures).

## Claims vs non-claims

* **Claims** are statements explicitly supported by the observed data (given the documented assumptions).
* **Non-claims** explicitly state what is not supported, and why (e.g., missing events, insufficient coverage, or contradictions).

BATool does **not** perform root-cause analysis (RCA) or causal attribution. It produces certificates about what can be supported by the provided telemetry, and it fails closed otherwise.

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
```

## Documentation

See `docs/` for:

* certificate format (`docs/CERTIFICATE_FORMAT.md`)
* threat model (`docs/THREAT_MODEL.md`)
* versioning (`docs/VERSIONING.md`)
* reproducibility steps (`docs/REPRODUCIBILITY.md`)

```
::contentReference[oaicite:0]{index=0}
```


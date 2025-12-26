# BATool Verifier

Install in editable mode from the repository root:

```bash
pip install -e ./verifier
```

Run verification:

```bash
batool verify --input ./examples/ok_run/events.jsonl --out /tmp/certificate.json --human /tmp/summary.txt
```

Strict mode:

```bash
batool verify --input ./examples/ok_run/events.jsonl --out /tmp/certificate.json --human /tmp/summary.txt --strict
```

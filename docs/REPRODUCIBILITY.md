# Reproducibility

Step-by-step

1) Create a virtual environment

```bash
python -m venv .venv
. .venv/bin/activate
```

2) Install the verifier

```bash
pip install -e ./verifier[dev]
```

3) Run verification

```bash
batool verify --input ./examples/ok_run/events.jsonl --out /tmp/certificate.json --human /tmp/summary.txt
```

4) Run tests

```bash
pytest ./verifier/tests
```

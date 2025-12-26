from __future__ import annotations

import json
from pathlib import Path

from batool.certificate import verify_file


def test_golden_examples(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    examples_dir = repo_root / "examples"

    for scenario in sorted(examples_dir.iterdir()):
        if not scenario.is_dir():
            continue
        input_path = scenario / "events.jsonl"
        expected_dir = scenario / "expected"
        out_cert = tmp_path / f"{scenario.name}_certificate.json"
        out_summary = tmp_path / f"{scenario.name}_summary.txt"

        exit_code = verify_file(input_path, out_cert, out_summary, strict=False)

        expected_cert_path = expected_dir / "certificate.json"
        expected_summary_path = expected_dir / "summary.txt"

        got_cert = out_cert.read_text(encoding="utf-8")
        got_summary = out_summary.read_text(encoding="utf-8")
        expected_cert = expected_cert_path.read_text(encoding="utf-8")
        expected_summary = expected_summary_path.read_text(encoding="utf-8")

        assert got_cert == expected_cert
        assert got_summary == expected_summary

        cert_obj = json.loads(got_cert)
        verdict = cert_obj.get("verdict")
        if verdict == "VERIFIED":
            assert exit_code == 0
        elif verdict == "UNDECIDABLE":
            assert exit_code == 1
        else:
            assert exit_code == 2

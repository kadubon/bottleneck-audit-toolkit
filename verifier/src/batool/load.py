import json
from pathlib import Path
from typing import List


def load_events(path: Path) -> List[dict]:
    events: List[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                event = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"json_parse_error line={line_no}: {exc.msg}") from exc
            events.append(event)
    return events

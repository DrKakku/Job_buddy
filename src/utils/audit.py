from pathlib import Path
import json
import datetime
from typing import Any, Dict


def log_agent_action(agent: str, action: str, details: Dict[str, Any], audit_log_path: Path = Path("logs/audit.log")) -> Dict[str, Any]:
    """Append a structured JSON audit entry to logs/audit.log.

    Returns the written entry as a dict.
    """
    audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "agent": agent,
        "action": action,
        "details": details,
    }
    with audit_log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


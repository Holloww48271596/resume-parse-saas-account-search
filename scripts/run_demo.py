import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.resume_service import InfraiClient, onboard_resume, process_pdf


def main() -> None:
    if len(sys.argv) == 1:
        account = onboard_resume(
            "demo-tenant",
            "Name: Mira Chen\nEmail: mira@example.com\nSkills: Python, editorial tools",
        )
    else:
        path = Path(sys.argv[1])
        account = process_pdf(path.stem, path.read_bytes(), InfraiClient())
    print(json.dumps({"tenant_id": account.tenant_id, "state": account.state, "fields": account.fields.__dict__}, default=list))


if __name__ == "__main__":
    main()

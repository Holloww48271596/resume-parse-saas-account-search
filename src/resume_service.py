from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import asdict, dataclass
from typing import Any
from urllib import error, request


@dataclass(frozen=True)
class ResumeFields:
    name: str
    email: str
    skills: tuple[str, ...]


@dataclass(frozen=True)
class TenantAccount:
    tenant_id: str
    fields: ResumeFields
    state: str


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url="https://api.infrai.cc/v1"):
        self.key = key or os.environ.get("INFRAI_API_KEY", "")
        self.base_url = base_url

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required for live document processing")
        payload = json.dumps(body).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
        }
        for attempt in range(4):
            req = request.Request(self.base_url + path, data=payload, headers=headers, method="POST")
            try:
                with request.urlopen(req, timeout=30) as response:
                    status = response.status
                    raw = response.read()
            except error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                if status == 429 and attempt < 3:
                    retry_after = exc.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
            except error.URLError:
                if attempt < 3:
                    time.sleep(2**attempt)
                    continue
                raise
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(str(detail.get("code", "REQUEST_REJECTED")), detail, status)
            if status >= 500 and attempt < 3:
                time.sleep(2**attempt)
                continue
            return envelope.get("data", {})
        raise RuntimeError("request retry budget exhausted")

    def extract_text(self, pdf_bytes: bytes) -> str:
        result = self._post("/v1/pdf/ocr", {"pdf": base64.b64encode(pdf_bytes).decode("ascii")})
        return str(result.get("text", ""))

    def index(self, account: TenantAccount) -> dict[str, Any]:
        vector = [float((ord(char) % 31) / 31) for char in account.fields.name[:8]]
        vector.extend([0.0] * (8 - len(vector)))
        return self._post(
            "/v1/vector/upsert",
            {
                "collection": f"tenant-{account.tenant_id}",
                "vectors": [{"id": account.tenant_id, "values": vector, "metadata": asdict(account.fields)}],
            },
        )


def parse_fields(text: str) -> ResumeFields:
    values: dict[str, str] = {}
    for line in text.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip().lower()] = value.strip()
    skills = tuple(item.strip() for item in values.get("skills", "").split(",") if item.strip())
    return ResumeFields(values.get("name", ""), values.get("email", ""), skills)


def onboard_resume(tenant_id: str, text: str) -> TenantAccount:
    fields = parse_fields(text)
    state = "ready_for_search" if fields.name and fields.email else "pending_review"
    return TenantAccount(tenant_id, fields, state)


def process_pdf(tenant_id: str, pdf_bytes: bytes, client: InfraiClient) -> TenantAccount:
    account = onboard_resume(tenant_id, client.extract_text(pdf_bytes))
    if account.state == "ready_for_search":
        client.index(account)
    return account

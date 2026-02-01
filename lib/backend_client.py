from __future__ import annotations

import json
import time
from typing import Any

import httpx

from .errors import BackendError


def _safe_error_message(resp: httpx.Response) -> str:
  try:
    payload = resp.json()
    if isinstance(payload, dict):
      # Common Calabi API envelope
      if payload.get("success") is False:
        data = payload.get("data")
        if isinstance(data, dict) and isinstance(data.get("message"), str):
          return data["message"]
      msg = payload.get("message")
      if isinstance(msg, list):
        msg = "; ".join(str(x) for x in msg)
      if isinstance(msg, str) and msg.strip():
        return msg
      if "error" in payload and isinstance(payload["error"], str):
        return payload["error"]
    return json.dumps(payload)[:500]
  except Exception:
    return (resp.text or "").strip()[:500]


class BackendClient:
  def __init__(self, base_url: str, access_token: str | None) -> None:
    self.base_url = base_url.rstrip("/")
    self.access_token = access_token

  def _headers(self) -> dict[str, str]:
    headers: dict[str, str] = {
      "Accept": "application/json",
      "Content-Type": "application/json",
    }
    if self.access_token:
      headers["Authorization"] = f"Bearer {self.access_token}"
    return headers

  def _request(
    self,
    method: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
    timeout_s: float = 20.0,
    retries: int = 2,
  ) -> Any:
    url = f"{self.base_url}{path}"
    last_exc: Exception | None = None

    for attempt in range(retries + 1):
      try:
        with httpx.Client(timeout=timeout_s) as client:
          resp = client.request(
            method,
            url,
            headers=self._headers(),
            params=params,
            json=json_body,
          )
        if 200 <= resp.status_code < 300:
          if resp.status_code == 204:
            return None
          payload = resp.json()
          if isinstance(payload, dict) and "data" in payload and "success" in payload:
            if payload.get("success") is True:
              return payload.get("data")
            raise BackendError(
              f"{method} {path} failed (enveloped): {_safe_error_message(resp)}",
              status_code=resp.status_code,
            )
          return payload
        raise BackendError(
          f"{method} {path} failed ({resp.status_code}): {_safe_error_message(resp)}",
          status_code=resp.status_code,
        )
      except (httpx.TimeoutException, httpx.NetworkError, BackendError) as e:
        last_exc = e
        status = e.status_code if isinstance(e, BackendError) else None
        retryable = status in (502, 503, 504) or isinstance(
          e, (httpx.TimeoutException, httpx.NetworkError)
        )
        if attempt >= retries or not retryable:
          raise
        time.sleep(0.5 * (attempt + 1))

    raise last_exc or BackendError("Unexpected backend error")

  def login(self, email: str, password: str) -> dict[str, Any]:
    return self._request(
      "POST",
      "/auth/login",
      json_body={"email": email, "password": password},
    )

  def me(self) -> dict[str, Any]:
    return self._request("GET", "/auth/me")

  def get_snapshot(self) -> dict[str, Any]:
    return self._request("GET", "/ontology/snapshot")

  def get_unclassified(
    self, *, since: str | None, min_mentions: int | None, limit: int | None
  ) -> list[dict[str, Any]]:
    params: dict[str, Any] = {}
    if since:
      params["since"] = since
    if min_mentions is not None:
      params["minMentions"] = min_mentions
    if limit is not None:
      params["limit"] = limit
    return self._request("GET", "/ontology/unclassified", params=params)

  def create_run(
    self,
    *,
    kind: str,
    input_json: dict[str, Any] | None,
    snapshot_json: dict[str, Any] | None,
    propose_json: dict[str, Any] | None,
    notes: str | None,
  ) -> dict[str, Any]:
    body: dict[str, Any] = {"kind": kind}
    if input_json is not None:
      body["input"] = input_json
    if snapshot_json is not None:
      body["snapshot"] = snapshot_json
    if propose_json is not None:
      body["propose"] = propose_json
    if notes:
      body["notes"] = notes
    return self._request("POST", "/ontology/runs", json_body=body)

  def confirm_run(
    self,
    run_id: str,
    *,
    confirm_json: dict[str, Any],
    diff_json: dict[str, Any] | None,
    notes: str | None,
  ) -> dict[str, Any]:
    body: dict[str, Any] = {"confirm": confirm_json}
    if diff_json is not None:
      body["diff"] = diff_json
    if notes:
      body["notes"] = notes
    return self._request("PATCH", f"/ontology/runs/{run_id}/confirm", json_body=body)

  def apply_run(self, run_id: str, *, apply_payload: dict[str, Any]) -> dict[str, Any]:
    return self._request("POST", f"/ontology/runs/{run_id}/apply", json_body=apply_payload)

  def list_runs(
    self,
    *,
    kind: str | None,
    status: str | None,
    offset: int = 0,
    limit: int = 50,
  ) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"offset": offset, "limit": limit}
    if kind:
      params["kind"] = kind
    if status:
      params["status"] = status
    return self._request("GET", "/ontology/runs", params=params)

  def get_run(self, run_id: str) -> dict[str, Any]:
    return self._request("GET", f"/ontology/runs/{run_id}")

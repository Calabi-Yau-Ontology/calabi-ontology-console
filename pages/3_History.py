from __future__ import annotations

import io
import json
import zipfile
from typing import Any

import streamlit as st

from lib.errors import BackendError
from lib.state import init_session_state
from lib.ui import get_backend_client, render_sidebar, require_login


st.set_page_config(page_title="History - Calabi Ontology Console", layout="wide")
init_session_state()
render_sidebar()
require_login()

st.title("History")

client = get_backend_client()

col1, col2, col3 = st.columns([1, 1, 1])
kind = col1.selectbox(
  "kind",
  options=["", "batch_classify", "cq_propose", "auto_classify"],
  index=1,
)
status = col2.selectbox(
  "status",
  options=["", "proposed", "confirmed", "apply_requested", "applied", "failed"],
  index=0,
)
limit = col3.number_input("limit", min_value=1, max_value=200, value=50, step=10)

reload_btn = st.button("Reload", type="primary")

if reload_btn or st.session_state.get("history_rows") is None:
  try:
    rows = client.list_runs(kind=kind or None, status=status or None, limit=int(limit))
    st.session_state["history_rows"] = rows
  except BackendError as e:
    st.error(str(e))
    st.stop()

rows: list[dict[str, Any]] = st.session_state.get("history_rows") or []

if not rows:
  st.info("조회 결과가 없습니다.")
  st.stop()

st.dataframe(rows, use_container_width=True, hide_index=True)

run_ids = [r.get("id") for r in rows if r.get("id")]
selected = st.selectbox("run id", options=run_ids)

if selected:
  try:
    run = client.get_run(selected)
  except BackendError as e:
    st.error(str(e))
    st.stop()

  st.subheader("Run Detail")
  st.json(run)

  run_json_bytes = json.dumps(run, ensure_ascii=False, indent=2).encode("utf-8")
  st.download_button(
    "Download run.json",
    data=run_json_bytes,
    file_name=f"run-{selected}.json",
    mime="application/json",
  )

  zbuf = io.BytesIO()
  with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as z:
    def _w(name: str, obj: Any) -> None:
      if obj is None:
        return
      z.writestr(name, json.dumps(obj, ensure_ascii=False, indent=2))

    _w("input.json", run.get("inputJson"))
    _w("snapshot.json", run.get("snapshotJson"))
    _w("propose.json", run.get("proposeJson"))
    _w("confirm.json", run.get("confirmJson"))
    _w("diff.json", run.get("diffJson"))
    _w("applyRequest.json", run.get("applyRequestJson"))
    _w("applyResult.json", run.get("applyResultJson"))

  st.download_button(
    "Download run.zip",
    data=zbuf.getvalue(),
    file_name=f"run-{selected}.zip",
    mime="application/zip",
  )

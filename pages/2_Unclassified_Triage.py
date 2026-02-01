from __future__ import annotations

from typing import Any

import streamlit as st

from lib.apply_builder import build_apply_payload
from lib.errors import BackendError
from lib.state import KEYS, init_session_state
from lib.taxonomy import leaf_options_by_facet
from lib.timeutil import default_since_rfc3339, now_rfc3339
from lib.ui import get_backend_client, render_sidebar, require_login


st.set_page_config(
  page_title="Unclassified Triage - Calabi Ontology Console", layout="wide"
)
init_session_state()
render_sidebar()
require_login()

st.title("Unclassified Triage (MVP)")
st.caption("한 화면에서 Event(Activity) + Mention(Entity) 미분류를 수동으로 처리합니다.")

col_a, col_b, col_c = st.columns([2, 1, 1])
since = col_a.text_input(
  "since (RFC3339 with timezone)",
  value=st.session_state.get("unclassified_since") or default_since_rfc3339(30),
  help="예: 2026-01-01T00:00:00Z",
)
min_mentions = col_b.number_input("minMentions", min_value=1, value=1, step=1)
limit = col_c.number_input("limit", min_value=1, max_value=500, value=100, step=10)

st.session_state["unclassified_since"] = since

replace_active = st.toggle(
  "replaceActive (default: true)", value=st.session_state[KEYS.replace_active]
)
st.session_state[KEYS.replace_active] = bool(replace_active)

load = st.button("Load snapshot + unclassified", type="primary")

client = get_backend_client()

if load or st.session_state.get(KEYS.snapshot) is None:
  try:
    snapshot = client.get_snapshot()
    st.session_state[KEYS.snapshot] = snapshot
  except BackendError as e:
    st.error(f"snapshot 로드 실패: {e}")
    st.stop()

if load:
  try:
    rows = client.get_unclassified(
      since=since or None,
      min_mentions=int(min_mentions) if min_mentions else None,
      limit=int(limit) if limit else None,
    )
    st.session_state[KEYS.unclassified_rows] = rows
  except BackendError as e:
    st.error(f"unclassified 로드 실패: {e}")
    st.stop()

snapshot = st.session_state.get(KEYS.snapshot) or {}
unclassified_rows: list[dict[str, Any]] = st.session_state.get(KEYS.unclassified_rows) or []

activity_leaf = leaf_options_by_facet(snapshot, "Activity")
entity_leaf = leaf_options_by_facet(snapshot, "Entity")
activity_options = ["(keep unclassified)"] + [o.label for o in activity_leaf]
activity_by_label = {o.label: o.id for o in activity_leaf}
entity_options = ["(keep unclassified)"] + [o.label for o in entity_leaf]
entity_by_label = {o.label: o.id for o in entity_leaf}

st.divider()

st.subheader("Snapshot Summary")
st.write(
  {
    "seedVersion": snapshot.get("seedVersion"),
    "conceptTypes": snapshot.get("conceptTypes"),
    "oClasses": len(snapshot.get("oClasses") or []),
    "subclassEdges": len(snapshot.get("subclassEdges") or []),
    "activityLeafCount": len(activity_leaf),
    "entityLeafCount": len(entity_leaf),
  }
)
if not activity_leaf or not entity_leaf:
  st.warning(
    "leaf 옵션이 비어있습니다. taxonomy seed/스냅샷(facet, OSUBCLASS_OF)이 정상인지 확인하세요."
  )

st.divider()
st.subheader("Unclassified Summary")
st.write({"rows": len(unclassified_rows)})

st.subheader("Event Section")
events = []
for r in unclassified_rows:
  ev = r.get("contextEvent") or {}
  events.append(
    {
      "eventId": ev.get("id"),
      "startTime": ev.get("startTime"),
      "title": ev.get("title"),
      "activityClassified": ev.get("activityClassified"),
      "unclassifiedMentionsCount": len(r.get("unclassifiedMentions") or []),
    }
  )

if not events:
  st.info("unclassified 데이터가 없습니다. Load 버튼으로 조회하거나 필터를 조정하세요.")
else:
  selected_event_ids = st.multiselect(
    "선택할 이벤트(eventId)",
    options=[e["eventId"] for e in events if e.get("eventId")],
    default=[],
  )

  st.dataframe(events, use_container_width=True, hide_index=True)

  st.write("선택된 이벤트 Activity 분류(leaf-only, facet=Activity):")
  for event_id in selected_event_ids:
    current = st.session_state[KEYS.event_selections].get(event_id)
    current_label = "(keep unclassified)"
    if current:
      for lbl, oid in activity_by_label.items():
        if oid == current:
          current_label = lbl
          break
    choice = st.selectbox(
      f"{event_id}",
      options=activity_options,
      index=activity_options.index(current_label)
      if current_label in activity_options
      else 0,
      key=f"event_sel::{event_id}",
    )
    st.session_state[KEYS.event_selections][event_id] = (
      None if choice == "(keep unclassified)" else activity_by_label.get(choice)
    )

st.divider()
st.subheader("Concept(Mention) Section")

mention_index: dict[str, dict[str, Any]] = {}
for r in unclassified_rows:
  ev = r.get("contextEvent") or {}
  for m in r.get("unclassifiedMentions") or []:
    name = m.get("name")
    ctype = m.get("type")
    if not name or not ctype:
      continue
    mention_key = f"{ctype}::{name}"
    if mention_key not in mention_index:
      mention_index[mention_key] = {
        "mentionKey": mention_key,
        "type": ctype,
        "name": name,
        "events": [],
      }
    mention_index[mention_key]["events"].append(
      {
        "id": ev.get("id"),
        "title": ev.get("title"),
        "startTime": ev.get("startTime"),
        "activityClassified": ev.get("activityClassified"),
      }
    )

mentions = list(mention_index.values())
mentions.sort(key=lambda x: (-len(x["events"]), x["mentionKey"]))

filter_q = st.text_input("멘션 검색(type/name)", value="", placeholder="예: Activity 또는 배드민턴")
if filter_q.strip():
  q = filter_q.strip().lower()
  mentions = [
    m
    for m in mentions
    if q in (m.get("mentionKey") or "").lower()
    or q in (m.get("name") or "").lower()
    or q in (m.get("type") or "").lower()
  ]

st.caption(f"멘션 수: {len(mentions)}")
max_rows = st.number_input(
  "표시 최대 멘션 수", min_value=10, max_value=5000, value=200, step=50
)
mentions = mentions[: int(max_rows)]

for m in mentions:
  mention_key = m["mentionKey"]
  events_for_m = m["events"]
  sample_titles = [e.get("title") for e in events_for_m[:5] if e.get("title")]

  cols = st.columns([2, 1, 3])
  cols[0].write(f"`{m['type']}` / **{m['name']}**")
  cols[1].write(f"{len(events_for_m)} events")
  if sample_titles:
    cols[2].caption(" / ".join(sample_titles))

  current = st.session_state[KEYS.mention_selections].get(mention_key)
  current_label = "(keep unclassified)"
  if current:
    for lbl, oid in entity_by_label.items():
      if oid == current:
        current_label = lbl
        break
  choice = st.selectbox(
    f"Entity classification for {mention_key}",
    options=entity_options,
    index=entity_options.index(current_label)
    if current_label in entity_options
    else 0,
    key=f"mention_sel::{mention_key}",
    label_visibility="collapsed",
  )
  st.session_state[KEYS.mention_selections][mention_key] = (
    None if choice == "(keep unclassified)" else entity_by_label.get(choice)
  )

st.divider()
st.subheader("Run (batch_classify)")

notes = st.text_area("notes (optional)", value="")

def _count_selected(d: dict[str, str | None]) -> int:
  return sum(1 for v in d.values() if v)

selected_events_n = _count_selected(st.session_state[KEYS.event_selections])
selected_mentions_n = _count_selected(st.session_state[KEYS.mention_selections])
st.write(f"선택됨: events={selected_events_n}, mentions={selected_mentions_n}")

create_confirm = st.button("Create Run & Confirm", type="primary")

if create_confirm:
  if selected_events_n + selected_mentions_n == 0:
    st.error("선택된 분류가 0건입니다. 최소 1건 이상 선택하세요.")
    st.stop()

  confirm_payload = build_apply_payload(
    event_selections=st.session_state[KEYS.event_selections],
    mention_selections=st.session_state[KEYS.mention_selections],
    replace_active=st.session_state[KEYS.replace_active],
  )

  propose_json = {
    "manualSelections": {
      "events": st.session_state[KEYS.event_selections],
      "mentions": st.session_state[KEYS.mention_selections],
    },
    "replaceActive": st.session_state[KEYS.replace_active],
    "decidedAt": now_rfc3339(),
  }
  input_json = {
    "since": since or None,
    "minMentions": int(min_mentions),
    "limit": int(limit),
    "selectedEventCount": selected_events_n,
    "selectedMentionCount": selected_mentions_n,
  }

  try:
    run = client.create_run(
      kind="batch_classify",
      input_json=input_json,
      snapshot_json=snapshot,
      propose_json=propose_json,
      notes=notes or None,
    )
    run_id = run.get("id")
    if not run_id:
      st.error("run 생성 응답에서 id를 찾지 못했습니다.")
      st.stop()
    client.confirm_run(run_id, confirm_json=confirm_payload, diff_json=None, notes=None)
    st.session_state[KEYS.current_run_id] = run_id
    st.session_state[KEYS.current_confirm_payload] = confirm_payload
    st.success(f"run 생성+confirm 완료: {run_id}")
  except BackendError as e:
    st.error(f"run 생성/confirm 실패: {e}")

run_id = st.session_state.get(KEYS.current_run_id)
confirm_payload = st.session_state.get(KEYS.current_confirm_payload)

if run_id and confirm_payload:
  st.subheader("Apply")
  st.caption("원칙: run 생성 → confirm → apply (3단계)")
  apply_btn = st.button("Apply run", type="primary")
  if apply_btn:
    try:
      applied = client.apply_run(run_id, apply_payload=confirm_payload)
      st.success("apply 완료")
      st.json(applied.get("applyResultJson") or applied)
    except BackendError as e:
      st.error(f"apply 실패: {e}")

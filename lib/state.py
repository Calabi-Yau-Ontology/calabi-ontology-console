from __future__ import annotations

import os
from dataclasses import dataclass

import streamlit as st


@dataclass(frozen=True)
class SessionKeys:
  backend_base_url: str = "backend_base_url"
  ml_base_url: str = "ml_base_url"
  access_token: str = "access_token"
  me: str = "me"

  snapshot: str = "snapshot"
  unclassified_rows: str = "unclassified_rows"

  replace_active: str = "replace_active"
  event_selections: str = "event_selections"
  mention_selections: str = "mention_selections"

  current_run_id: str = "current_run_id"
  current_confirm_payload: str = "current_confirm_payload"


KEYS = SessionKeys()


def init_session_state() -> None:
  st.session_state.setdefault(
    KEYS.backend_base_url,
    os.environ.get("BACKEND_BASE_URL", "http://localhost:4000/api").rstrip("/"),
  )
  st.session_state.setdefault(
    KEYS.ml_base_url,
    os.environ.get("ML_BASE_URL", "http://localhost:8000").rstrip("/"),
  )
  st.session_state.setdefault(KEYS.access_token, None)
  st.session_state.setdefault(KEYS.me, None)
  st.session_state.setdefault(KEYS.snapshot, None)
  st.session_state.setdefault(KEYS.unclassified_rows, None)

  st.session_state.setdefault(KEYS.replace_active, True)
  st.session_state.setdefault(KEYS.event_selections, {})
  st.session_state.setdefault(KEYS.mention_selections, {})

  st.session_state.setdefault(KEYS.current_run_id, None)
  st.session_state.setdefault(KEYS.current_confirm_payload, None)


def logout() -> None:
  st.session_state[KEYS.access_token] = None
  st.session_state[KEYS.me] = None
  st.session_state[KEYS.snapshot] = None
  st.session_state[KEYS.unclassified_rows] = None
  st.session_state[KEYS.event_selections] = {}
  st.session_state[KEYS.mention_selections] = {}
  st.session_state[KEYS.current_run_id] = None
  st.session_state[KEYS.current_confirm_payload] = None

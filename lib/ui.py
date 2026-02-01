from __future__ import annotations

from typing import Any

import streamlit as st

from .backend_client import BackendClient
from .errors import BackendError
from .state import KEYS, init_session_state, logout


def get_backend_client() -> BackendClient:
  init_session_state()
  return BackendClient(
    st.session_state[KEYS.backend_base_url],
    st.session_state[KEYS.access_token],
  )


def render_sidebar() -> None:
  init_session_state()
  st.sidebar.header("Calabi Ontology Console")

  backend_url = st.sidebar.text_input(
    "BACKEND_BASE_URL",
    value=st.session_state[KEYS.backend_base_url],
    help="예: http://localhost:4000/api",
  ).rstrip("/")
  st.session_state[KEYS.backend_base_url] = backend_url

  ml_url = st.sidebar.text_input(
    "ML_BASE_URL",
    value=st.session_state[KEYS.ml_base_url],
    help="예: http://localhost:8000",
  ).rstrip("/")
  st.session_state[KEYS.ml_base_url] = ml_url

  if st.session_state[KEYS.access_token]:
    me = st.session_state.get(KEYS.me)
    if isinstance(me, dict) and me.get("email"):
      st.sidebar.caption(f"Logged in as {me.get('email')}")
    if st.sidebar.button("Logout"):
      logout()
      st.rerun()
  else:
    st.sidebar.caption("Not logged in")


def require_login() -> dict[str, Any] | None:
  init_session_state()
  token = st.session_state.get(KEYS.access_token)
  if not token:
    st.warning("로그인이 필요합니다.")
    st.stop()

  if st.session_state.get(KEYS.me):
    return st.session_state.get(KEYS.me)

  try:
    me = get_backend_client().me()
    st.session_state[KEYS.me] = me
    return me
  except BackendError as e:
    st.session_state[KEYS.access_token] = None
    st.session_state[KEYS.me] = None
    st.error(f"세션이 만료되었거나 유효하지 않습니다: {e}")
    st.stop()

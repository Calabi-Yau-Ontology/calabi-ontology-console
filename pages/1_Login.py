from __future__ import annotations

import streamlit as st

from lib.errors import BackendError
from lib.state import KEYS, init_session_state
from lib.ui import get_backend_client, render_sidebar


st.set_page_config(page_title="Login - Calabi Ontology Console", layout="wide")
init_session_state()
render_sidebar()

st.title("Login")

with st.form("login_form"):
  email = st.text_input("Email", value="")
  password = st.text_input("Password", value="", type="password")
  submitted = st.form_submit_button("Login")

if submitted:
  try:
    out = get_backend_client().login(email=email, password=password)
    print(out)
    token = out.get("access_token")
    if not token:
      st.error("로그인 응답에서 access_token을 찾지 못했습니다.")
      st.stop()
    st.session_state[KEYS.access_token] = token
    st.session_state[KEYS.me] = out.get("user")
    st.success("로그인 성공")
    st.rerun()
  except BackendError as e:
    st.error(str(e))

st.divider()
st.caption("환경 변수: BACKEND_BASE_URL")

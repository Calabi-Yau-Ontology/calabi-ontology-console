from __future__ import annotations

import streamlit as st

from lib.state import init_session_state
from lib.ui import render_sidebar


def main() -> None:
  st.set_page_config(page_title="Calabi Ontology Console", layout="wide")
  init_session_state()
  render_sidebar()

  st.title("Calabi Ontology Console")
  st.write(
    "Developer-only 운영 콘솔입니다. Neo4j에 직접 접속하지 않고 Backend API를 통해 run 생성 -> confirm -> apply 흐름으로 반영합니다."
  )
  st.info("왼쪽 메뉴에서 `Login` -> `Unclassified Triage` 순으로 진행하세요.")


if __name__ == "__main__":
  main()

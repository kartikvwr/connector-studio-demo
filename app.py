"""Run locally on loopback for new model extractions and private account checks."""

import json
import os
from collections import Counter
from pathlib import Path

import streamlit as st

from benchmark import MODELS, evaluate, query
from extract import project
from generator import generate

st.set_page_config(page_title="Connector Studio", layout="wide")
root = Path(__file__).parent
if os.getenv("LOCAL_MODE") == "1":
    import yaml

    st.title("Connector Studio")
    st.caption(
        "Local workspace · For a walkthrough without credentials, scroll to the interactive demo."
    )
    with st.expander("Generate a new connector with a local model", expanded=True):
        st.write(
            "Use the saved Calendly operation catalog or provide official OpenAPI 3 documentation. Only structural metadata goes to Ollama on this computer."
        )
        file = st.file_uploader(
            "Calendly OpenAPI (optional)", type=["yaml", "json", "yml"]
        )
        model = st.selectbox("Installed model", MODELS, index=1)
        if st.button("Generate connector", type="primary"):
            try:
                if file is not None:
                    if file.size > 8000000:
                        raise ValueError("Document too large")
                    catalog = project(yaml.safe_load(file.getvalue()))
                else:
                    catalog = json.loads((root / "evidence/catalog.json").read_text())[
                        "operations"
                    ]
                with st.spinner(
                    "Checking the proposed operations and response fields…"
                ):
                    trial, plan = evaluate(query(model, catalog), catalog)
                st.write(
                    f"{trial['paths_correct']}/3 paths · {trial['scopes_correct']}/3 scopes · {trial['fields_correct']}/10 fields · {trial['seconds']} s"
                )
                if trial["approved"]:
                    code = generate(plan)
                    st.success(
                        "Mapping verified. Review the client before using credentials."
                    )
                    st.download_button(
                        "Download validated Python",
                        code,
                        "connector.py",
                        on_click="ignore",
                    )
                    st.code(code, language="python")
                else:
                    st.error("Unverified mapping. No code was generated.")
                st.json(trial["output"])
            except Exception as error:
                st.error(
                    "Generation blocked. Check the document and local Ollama installation. "
                    + type(error).__name__
                )
    with st.expander("Private account check · Optional"):
        st.write(
            "Use an administrator token with the three reviewed read scopes. Only aggregate results are displayed."
        )
        with st.form("credentials", clear_on_submit=True):
            token = st.text_input("Personal access token", type="password")
            submit = st.form_submit_button("Read Calendly")
        if submit and token:
            try:
                from connector import run

                st.json(dict(Counter(r["result"] for r in run(token))))
            except Exception:
                st.error(
                    "Incomplete sync. Check permissions or network. Seat review withheld."
                )
st.iframe(root / "index.html", height=1020)

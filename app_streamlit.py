# app_streamlit.py
import streamlit as st
import requests
import hashlib
import json
from datetime import datetime

API_BASE = "http://localhost:5000/api"   # adjust if your API is on a different host/port

st.set_page_config(page_title="ID Registry (Blockchain)", layout="wide")

st.title("📇 ID Registry — Blockchain-backed (Streamlit)")

col1, col2 = st.columns([2, 1])

with col1:
    st.header("All registered IDs")
    if st.button("Refresh list"):
        st.experimental_rerun()

    try:
        r = requests.get(f"{API_BASE}/ids", timeout=6)
        if r.status_code == 200:
            ids = r.json()
        else:
            st.error(f"API error {r.status_code}: {r.text}")
            ids = []
    except Exception as e:
        st.error(f"Could not reach API: {e}")
        ids = []

    if ids:
        # show as table
        st.write(f"Found {len(ids)} IDs (as of {datetime.utcnow().isoformat()}Z)")
        st.table(ids)
    else:
        st.info("No IDs found (or API unreachable).")

with col2:
    st.header("Create new ID")
    st.markdown(
        "Upload an ID document (or paste a known hash). The app will compute the SHA-256 of the file bytes and submit that hash to the blockchain via the API."
    )

    with st.form("create_id_form"):
        id_value = st.text_input("ID (unique key)", value="", help="e.g. ID12345")
        owner = st.text_input("Owner / Name", value="", help="Owner display name")
        uploaded_file = st.file_uploader("Upload ID document (optional)", type=None)
        use_file_hash = st.checkbox("Use file SHA256 (if file uploaded)", value=True)
        manual_hash = st.text_input("Or enter hash manually (leave blank to use file hash)", value="")
        submitted = st.form_submit_button("Create ID on blockchain")

    hash_value = None
    if uploaded_file is not None and use_file_hash:
        # compute SHA256 of file content
        file_bytes = uploaded_file.read()
        sha256 = hashlib.sha256()
        sha256.update(file_bytes)
        hash_value = sha256.hexdigest()
        st.success(f"Computed file SHA256: `{hash_value}`")
        # allow preview of first few KB
        preview_size = min(4096, len(file_bytes))
        try:
            st.text_area("File preview (first 4 KB, bytes -> interpreted as utf-8 if possible):",
                         value=file_bytes[:preview_size].decode("utf-8", errors="replace"),
                         height=150)
        except Exception:
            pass

    if manual_hash:
        hash_value = manual_hash.strip()

    if submitted:
        if not id_value:
            st.error("Please provide an ID value.")
        elif not owner:
            st.error("Please provide an owner/name.")
        elif not hash_value:
            st.error("No hash provided — upload a file or enter a hash.")
        else:
            payload = {"id": id_value, "name": owner, "hash": hash_value}
            try:
                resp = requests.post(f"{API_BASE}/ids", json=payload, timeout=10)
                if resp.status_code == 200:
                    st.success("✅ ID created successfully on the blockchain")
                    st.json({"request": payload, "response": resp.json()})
                    # refresh list
                    st.experimental_rerun()
                else:
                    st.error(f"API returned {resp.status_code}: {resp.text}")
            except Exception as e:
                st.error(f"Failed to reach API: {e}")

st.markdown("---")
st.header("Utilities / Debug")

colA, colB = st.columns(2)

with colA:
    st.subheader("Query single ID")
    query_key = st.text_input("ID to read", value="")
    if st.button("Read ID"):
        if not query_key:
            st.error("Enter an ID to read")
        else:
            try:
                # read endpoint not implemented? if you have one at /read/<id> change accordingly
                resp = requests.get(f"{API_BASE}/ids", timeout=6)
                if resp.status_code != 200:
                    st.error(f"API error {resp.status_code}: {resp.text}")
                else:
                    items = resp.json()
                    found = [x for x in items if str(x.get("id", "")).lower() == query_key.lower()]
                    if found:
                        st.json(found[0])
                    else:
                        st.info("Not found in cached list — try refreshing list on the left first.")
            except Exception as e:
                st.error(f"Failed to reach API: {e}")

with colB:
    st.subheader("API / network diagnostics")
    if st.button("Ping API"):
        try:
            r = requests.get(f"{API_BASE}/ids", timeout=5)
            st.write("Status:", r.status_code)
            st.write("Response (first 1000 chars):")
            st.text(r.text[:1000])
        except Exception as e:
            st.error(f"API ping failed: {e}")

st.markdown(
    """
    **Notes**
    - This UI computes the SHA-256 of the uploaded file bytes. If you want to hash text extracted from a PDF/image instead (OCR), we can add an optional step that uses `pytesseract` or `pdfminer`.
    - If your API uses a different endpoint path or port, update `API_BASE` at top of this file.
    """
)

"""Streamlit UI for Revit family (.rfa) filename renaming (local only)."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from renamer import apply_renames, build_preview, items_to_dicts, scan_folder


st.set_page_config(
    page_title="Revit Family Renamer",
    page_icon="R",
    layout="wide",
)

st.title("Revit Family Renamer")
st.caption(
    "Replace spaces and dashes with underscores in `.rfa` filenames. "
    "Also strips GTAA from the stem when present. No API key required."
)

with st.sidebar:
    st.header("Settings")
    recursive = st.checkbox("Scan subfolders", value=False)

# Use rename_items — not "items", which collides with SessionState.items()
if "rename_items" not in st.session_state:
    st.session_state.rename_items = []
if "apply_log" not in st.session_state:
    st.session_state.apply_log = []
if "folder" not in st.session_state:
    st.session_state.folder = ""

folder_input = st.text_input(
    "Folder path",
    value=st.session_state.folder,
    placeholder=r"C:\Path\To\RevitFamilies",
    help="Absolute path to the folder containing .rfa files.",
)

col_scan, col_apply = st.columns(2)

with col_scan:
    scan_clicked = st.button("Scan", type="primary", use_container_width=True)
with col_apply:
    apply_clicked = st.button(
        "Apply renames",
        use_container_width=True,
        disabled=not st.session_state.rename_items,
    )

if scan_clicked:
    st.session_state.apply_log = []
    folder = Path(folder_input.strip().strip('"'))
    st.session_state.folder = str(folder)
    try:
        files = scan_folder(folder, recursive=recursive)
        if not files:
            st.session_state.rename_items = []
            st.warning(f"No `.rfa` files found in `{folder}`.")
        else:
            st.session_state.rename_items = build_preview(files)
            st.success(f"Found {len(files)} `.rfa` file(s).")
    except (FileNotFoundError, NotADirectoryError, OSError) as exc:
        st.session_state.rename_items = []
        st.error(str(exc))

if apply_clicked and st.session_state.rename_items:
    ready_count = sum(
        1 for i in st.session_state.rename_items if i.status == "ready"
    )
    if ready_count == 0:
        st.warning("Nothing to rename (all rows are unchanged or conflicted).")
    else:
        result = apply_renames(st.session_state.rename_items)
        st.session_state.apply_log = result.log
        st.session_state.rename_items = (
            result.renamed + result.skipped + result.errors
        )
        st.success(
            f"Done: {len(result.renamed)} renamed, "
            f"{len(result.skipped)} skipped, "
            f"{len(result.errors)} errors."
        )

rename_items = st.session_state.rename_items
if rename_items:
    rows = items_to_dicts(rename_items)
    display_rows = [
        {
            "Old name": r["old_name"],
            "New name": r["proposed_name"],
            "Status": r["status"],
            "Note": r["note"],
        }
        for r in rows
    ]
    st.subheader("Rename preview")
    st.dataframe(display_rows, use_container_width=True, hide_index=True)

    ready = sum(1 for i in rename_items if i.status == "ready")
    unchanged = sum(1 for i in rename_items if i.status == "unchanged")
    conflicts = sum(1 for i in rename_items if i.status == "conflict")
    renamed = sum(1 for i in rename_items if i.status == "renamed")
    errors = sum(1 for i in rename_items if i.status == "error")
    st.caption(
        f"Ready: {ready} · Unchanged: {unchanged} · Conflicts: {conflicts} "
        f"· Renamed: {renamed} · Errors: {errors}"
    )

if st.session_state.apply_log:
    st.subheader("Apply log")
    st.code("\n".join(st.session_state.apply_log), language="text")

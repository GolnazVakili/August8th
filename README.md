# Revit Family Renamer

Streamlit prototype that renames Revit family (`.rfa`) files on disk: spaces, hyphens, and dashes become underscores. Also strips `GTAA` from the stem when present. Runs fully locally — no API key required.

## Setup

```bash
cd August8th-main
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

1. Enter the absolute path to a folder containing `.rfa` files.
2. Click **Scan** to preview proposed names.
3. Click **Apply renames** to rename files in place.

## Notes

- Renames filenames only; does not edit Revit family contents.
- Conflicts (duplicate targets or existing files) are skipped.

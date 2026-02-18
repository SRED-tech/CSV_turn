import io
import csv
import streamlit as st

st.set_page_config(page_title="BED → CSV Converter", page_icon="🧬", layout="centered")

st.title("🧬 BED → CSV Converter")
st.write("Upload a BED file, convert it to CSV, and download the result.")

uploaded = st.file_uploader("Upload a .bed file", type=["bed", "txt", "tsv"])

st.subheader("Options")
skip_meta = st.checkbox("Skip BED metadata lines (track/browser/#)", value=True)

header_mode = st.selectbox(
    "Header row",
    options=[
        "No header",
        "BED3 (chrom,start,end)",
        "BED6 (chrom,start,end,name,score,strand)",
        "Generic (col1..colN based on detected columns)",
    ],
    index=0,
)

delimiter = st.selectbox("Input delimiter", options=["Tab (\\t)", "Space"], index=0)

st.caption("Note: BED is typically tab-delimited. If your file is space-delimited, choose Space.")


def iter_rows(text_stream, delim):
    """Yield parsed rows from a text stream."""
    for line in text_stream:
        if not line.strip():
            continue
        if skip_meta and (line.startswith("track") or line.startswith("browser") or line.startswith("#")):
            continue
        # Split respecting delimiter choice
        if delim == "\t":
            yield line.rstrip("\n").split("\t")
        else:
            # split on any whitespace
            yield line.rstrip("\n").split()


def build_header(mode, ncols):
    if mode == "No header":
        return None
    if mode.startswith("BED3"):
        return ["chrom", "start", "end"]
    if mode.startswith("BED6"):
        return ["chrom", "start", "end", "name", "score", "strand"]
    if mode.startswith("Generic"):
        return [f"col{i}" for i in range(1, ncols + 1)]
    return None


if uploaded is not None:
    # Decode as UTF-8 with fallback
    raw = uploaded.getvalue()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")

    # Stream the content line-by-line via StringIO (70k lines is fine)
    text_stream = io.StringIO(text)

    delim = "\t" if delimiter.startswith("Tab") else " "
    rows_iter = iter_rows(text_stream, delim)

    # We need to peek at first row to know column count for header (generic)
    try:
        first_row = next(rows_iter)
    except StopIteration:
        st.error("The uploaded file appears to be empty (or only metadata lines were skipped).")
        st.stop()

    # Determine max columns as we write, but start with first row length
    max_cols = len(first_row)

    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    header = build_header(header_mode, max_cols)
    if header is not None:
        writer.writerow(header)

    # Write first row
    writer.writerow(first_row)

    # Write remaining rows
    row_count = 1
    for r in rows_iter:
        if len(r) > max_cols:
            max_cols = len(r)
        writer.writerow(r)
        row_count += 1

    csv_bytes = output.getvalue().encode("utf-8")

    st.success(f"Converted {row_count:,} data lines to CSV.")
    st.download_button(
        label="⬇️ Download CSV",
        data=csv_bytes,
        file_name=(uploaded.name.rsplit(".", 1)[0] + ".csv"),
        mime="text/csv",
    )

    with st.expander("Preview (first 20 lines)"):
        # quick preview: rebuild a small sample safely
        preview_lines = "\n".join(output.getvalue().splitlines()[:20])
        st.code(preview_lines, language="csv")

# modules/export.py
import streamlit as st
from io import BytesIO
import lasio
import numpy as np
from utils.state_manager import get_meta, get_unit_flexible
import io
import pandas as pd

FIELD_MAPPING = {
    # BASIC
    "COMPANY": "COMP",
    "WELL NAME": "WELL",
    "FIELD": "FLD",
    "LOCATION": "LOC",

    # GEO
    "LATITUDE": "LATI",
    "LONGITUDE": "LONG",
    "COUNTY": "CNTY",
    "STATE": "STAT",
    "PROVINCE": "PROV",
    "COUNTRY": "CTRY",

    # SERVICE
    "SERVICE COMPANY": "SRVC",
    "DATE": "DATE",

    # IDENTIFIER
    "UNIQUE WELL ID": "UWI",
    "API REFERENCE NUMBER": "API",

    # ADDITIONAL
    "RIG": "RIG",
    "ELEVATION": "ELEV",
    "KB": "EKB",
    "GL": "EGL",
    "DF": "EDF",
    "GEODETIC DATUM": "GDAT",
}

DESCR_MAPPING = {
    "COMP": "COMPANY",
    "WELL": "WELL",
    "FLD": "FIELD",
    "LOC": "LOCATION",
    "LATI": "LATITUDE",
    "LONG": "LONGITUDE",
    "CNTY": "COUNTY",
    "STAT": "STATE",
    "PROV": "PROVINCE",
    "CTRY": "COUNTRY",
    "SRVC": "SERVICE COMPANY",
    "DATE": "LOG DATE",
    "UWI": "UNIQUE WELL ID",
    "API": "API REFERENCE NUMBER",
    "RIG": "RIG",
    "ELEV": "ELEVATION",
    "EKB": "KELLY BUSHING",
    "EGL": "GROUND LEVEL",
    "EDF": "DERRICK FLOOR",
    "GDAT": "GEODETIC DATUM",
}

UNIT_MAPPING = {
    "LATI": "DEG",
    "LONG": "DEG",

    "ELEV": "M",
    "EKB": "M",
    "EGL": "M",
    "EDF": "M",

    # optional
    "STRT": "M",
    "STOP": "M",
    "STEP": "M",
}

FIELDS_WITH_UNIT = {
    "LATI", "LONG",
    "ELEV", "EKB", "EGL", "EDF",
    "STRT", "STOP", "STEP"
}



def normalize_curve_name(name: str) -> str:
    return name.strip().lower().replace(".", "").replace("_", "")

def format_curve_line(line):
    if ":" not in line:
        return line

    left, desc = line.split(":", 1)
    desc = desc.strip()

    left = left.strip()

    # 🔥 HANDLE MNEM.UNIT PROPERLY
    if "." in left:
        mnem, unit = left.split(".", 1)
    else:
        parts = left.split()
        mnem = parts[0]
        unit = parts[1] if len(parts) > 1 else ""

    mnem = mnem.strip()
    unit = unit.strip()

    # 🔥 CLEAN UNIT (VERY IMPORTANT)
    unit = unit.replace(" ", "").lower()

    # 🔥 FINAL FORMAT (LAS STANDARD)
    return f"{mnem:<25}.{unit:<22} : {desc}"

def format_well_line(line):
    if ":" not in line:
        return line

    left, desc = line.split(":", 1)
    desc = desc.strip()
    left = left.strip()

    parts = left.split()

    if not parts:
        return line

    raw_mnem = parts[0]

    mnem = ""
    unit = ""
    value = ""

    # =========================================
    # 🔥 FIX 1: SPLIT MNEM.UNIT kalau ada
    # =========================================
    if "." in raw_mnem:
        mnem, unit = raw_mnem.split(".", 1)
    else:
        mnem = raw_mnem

    # =========================================
    # 🔥 FIX 2: HANDLE sisa kolom
    # =========================================
    rest = parts[1:]

    # 🔥 HANDLE ".M", ".FT", dll
    if rest:
        first = rest[0]

        if first.startswith("."):   # <-- INI KUNCI FIX
            unit = first.replace(".", "").strip()
            rest = rest[1:]

    value = " ".join(rest)
    # =========================================
    # CLEAN
    # =========================================
    mnem = mnem.strip().rstrip(".")
    unit = unit.strip().lstrip(".")
    value = value.strip().lstrip(".")

    # =========================================
    # FINAL FORMAT (ONLY 1 DOT!)
    # =========================================
    return f"{mnem:<12}.{unit:<9}{value:<26} : {desc}"

def format_param_line(line):
    if ":" not in line:
        return line

    left, desc = line.split(":", 1)
    desc = desc.strip()
    left = left.strip()

    parts = left.split()

    mnem = parts[0] if len(parts) > 0 else ""
    value = " ".join(parts[1:]) if len(parts) > 1 else ""

    # ❗ NO TRUNCATION
    return f"{mnem:<16}{value} : {desc}"

def section_break(new_lines):
    if new_lines and new_lines[-1].strip() != "":
        new_lines.append("")  # 1 baris kosong

def format_las_header(las_text):
    lines = las_text.splitlines()

    new_lines = []
    in_well = False
    in_curve = False
    in_param = False

    for line in lines:

        if line.startswith("~Version"):
            new_lines.append("~Version Information ---------------------------------------------------")
            continue

        elif line.startswith("~Well"):
            section_break(new_lines)
            in_well = True
            in_curve = False
            in_param = False
            new_lines.append("~Well ------------------------------------------------------")
            new_lines.append("#MNEM       UNIT      DATA                       DESCRIPTION")
            new_lines.append("#----       ----      ----                       -----------")
            continue

        elif line.startswith("~Curve"):
            section_break(new_lines)
            in_well = False
            in_curve = True
            in_param = False
            new_lines.append("~Curve Information -----------------------------------------")
            new_lines.append("#MNEM                    UNIT                    DESCRIPTION")
            new_lines.append("#----                    ----                    -----------")
            continue

        elif line.strip().lower().startswith("~param"):
            section_break(new_lines)
            in_well = False
            in_curve = False
            in_param = True
            new_lines.append("~Tools Information ----------------------------------------------------")
            continue

        elif line.startswith("~Other"):
            new_lines.append("~Other -----------------------------------------------------")
            continue

        elif line.startswith("~ASCII"):
            new_lines.append("~ASCII -----------------------------------------------------")
            section_break(new_lines)
            continue

        # skip default comment
        if line.strip().startswith("#"):
            continue

        # apply formatting
        if in_well:
            new_lines.append(format_well_line(line))
        elif in_curve:
            new_lines.append(format_curve_line(line))
        elif in_param:
            new_lines.append(format_param_line(line))
        else:
            new_lines.append(line)

    return "\n".join(new_lines)

def build_ascii_block(df):
    cols = df.columns.tolist()

    # header row
    header = "  ".join(f"{c:<15}" for c in cols)
    sep = "-" * len(header)

    lines = [header, sep]

    for i in range(len(df)):
        row = "  ".join(f"{str(df.iloc[i][c]):<15}" for c in cols)
        lines.append(row)

    return "\n".join(lines)

def build_las_file(df, selected_columns, well_override=None):
    las_obj = get_meta("las") 

    if las_obj is None:
        st.error("No LAS object found in session")
        return None

    # =========================================
    # Copy LAS (biar original tidak rusak)
    # =========================================
    las_new = lasio.LASFile()

    # =========================================
    # VERSION
    # =========================================
    las_new.version = las_obj.version

    # =========================================
    # WELL SECTION (CLEAN + NORMALIZE)
    # =========================================
    def normalize_well_section(well_section):
        temp = {}

        for item in well_section:
            base = item.mnemonic.split(":")[0].upper()

            # skip STRT/STOP/STEP (akan kita handle sendiri)
            if base in ["STRT", "STOP", "STEP"]:
                continue

            # overwrite → keep last occurrence (biasanya paling valid)
            temp[base] = lasio.HeaderItem(
                mnemonic=base,
                unit=item.unit,
                value=item.value,
                descr=item.descr
            )

        return lasio.SectionItems(list(temp.values()))


    # apply normalization
    base_well = normalize_well_section(las_obj.well)

    # convert ke dict biar gampang overwrite
    well_dict = {
        item.mnemonic.upper(): item for item in base_well
    }

    # =========================================
    # APPLY USER OVERRIDE (WITH DESCR SUPPORT)
    # =========================================
    if well_override:

        for ui_key, item in well_override.items():

            val = item.get("value")
            unit = item.get("unit")

            if not val:
                continue

            las_key = FIELD_MAPPING.get(ui_key, ui_key).upper()

            # 🔥 descr mapping
            descr = DESCR_MAPPING.get(las_key, ui_key)

            # 🔥 unit priority:
            # 1. user input
            # 2. existing LAS
            # 3. default mapping
            if not unit:
                if las_key in well_dict:
                    unit = well_dict[las_key].unit
                else:
                    unit = UNIT_MAPPING.get(las_key, "")

            if las_key in well_dict:
                well_dict[las_key].value = val
                well_dict[las_key].unit = unit
                well_dict[las_key].descr = descr
            else:
                well_dict[las_key] = lasio.HeaderItem(
                    mnemonic=las_key,
                    unit=unit,
                    value=val,
                    descr=descr
                )

    # balik lagi ke SectionItems
    las_new.well = lasio.SectionItems(list(well_dict.values()))

    # =========================================
    # PARAMETER SECTION (replace EXPORT)
    # =========================================
    for p in las_obj.params:
        if p.mnemonic.upper() != "EXPORT":
            las_new.params.append(p)

    las_new.params.append(
        lasio.HeaderItem(
            mnemonic="EXPORT",
            unit="",
            value="Subsurface Intelligence Platform",
            descr="EXPORT TOOL"
        )
    )

    # =========================================
    # OTHER SECTION (replace total)
    # =========================================
    las_new.other = (
        "Exported from Subsurface Intelligence Platform - "
        "An integrated environment for visualization, analysis, and interpretation of subsurface data."
    )

    # =========================================
    # CURVES
    # =========================================
    curve_unit_map = get_meta("curve_unit_map") or {}

    # pastikan depth di depan
    selected_columns = sorted(
        selected_columns,
        key=lambda x: x.upper() not in ["DEPTH", "DEPT"]
    )

    for col in selected_columns:
        unit = ""
        unit = get_unit_flexible(col)

        las_new.append_curve(
            col,
            df[col].fillna(-999.25).values,
            unit=unit,
            descr=col
        )

    # =========================================
    # ADD CLEAN STRT / STOP / STEP
    # =========================================
    depth_col = None

    for c in df.columns:
        if c.upper() in ["DEPTH", "DEPT"]:
            depth_col = c
            break

    if depth_col:
        depth = df[depth_col].values

        STRT = float(np.nanmin(depth))
        STOP = float(np.nanmax(depth))

        if len(depth) > 1:
            STEP = float(np.nanmedian(np.diff(depth)))
        else:
            STEP = 0.0

        las_new.well.append(lasio.HeaderItem("STRT", "M", STRT, "START DEPTH"))
        las_new.well.append(lasio.HeaderItem("STOP", "M", STOP, "STOP DEPTH"))
        las_new.well.append(lasio.HeaderItem("STEP", "M", STEP, "STEP"))

    buf = io.StringIO()
    las_new.write(buf)   # tulis ke buffer
    las_text = buf.getvalue()
    las_text = format_las_header(las_text)
    return las_text

# -----------------------------
# CSV
# -----------------------------
def export_csv_separate_row(df, selected_columns):
    units = [get_unit_flexible(c) or "" for c in selected_columns]

    df_clean = df[selected_columns].copy()
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan).fillna(-999.25)

    output = io.StringIO()

    output.write(",".join(selected_columns) + "\n")
    output.write(",".join(units) + "\n")

    df_clean.to_csv(output, index=False, header=False)

    return output.getvalue().encode("utf-8")

def export_csv_inline(df, selected_columns):
    """
    CSV export with inline unit:
    GR (gAPI), RHOB (g/cm3), etc.
    """

    df_clean = df[selected_columns].copy()

    # safety clean
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan).fillna(-999.25)

    # build header with unit inline
    header = []
    for col in selected_columns:
        unit = get_unit_flexible(col) or ""
        if unit:
            header.append(f"{col} ({unit})")
        else:
            header.append(col)

    output = io.StringIO()

    # write header row
    output.write(",".join(header) + "\n")

    # write data
    df_clean.to_csv(
        output,
        index=False,
        header=False
    )

    return output.getvalue().encode("utf-8")

def export_csv_metadata_sheet(df, selected_columns):
    """
    CSV export with metadata row (LAS-style):
    Row 1 = curve name
    Row 2 = unit
    Row 3+ = data
    """

    df_clean = df[selected_columns].copy()

    # safety clean
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan).fillna(-999.25)

    units = [get_unit_flexible(c) or "" for c in selected_columns]

    output = io.StringIO()

    # ROW 1: CURVE NAMES
    output.write(",".join(selected_columns) + "\n")

    # ROW 2: UNITS
    output.write(",".join(units) + "\n")

    # ROW 3+: DATA
    df_clean.to_csv(
        output,
        index=False,
        header=False
    )

    return output.getvalue().encode("utf-8")

# -----------------------------
# EXCEL
# -----------------------------
def export_excel_separate_row(df, selected_columns):
    units = [get_unit_flexible(c) or "" for c in selected_columns]

    df_clean = df[selected_columns].copy()
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan).fillna(-999.25)

    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        pd.DataFrame([selected_columns]).to_excel(writer, index=False, header=False, sheet_name="DATA")
        pd.DataFrame([units]).to_excel(writer, index=False, header=False, sheet_name="DATA", startrow=1)

        df_clean.to_excel(writer, index=False, header=False, sheet_name="DATA", startrow=2)

    return buffer.getvalue()

def export_excel_inline(df, selected_columns):
    """
    Excel export with inline unit:
    GR (gAPI), RHOB (g/cm3), etc.
    """

    df_clean = df[selected_columns].copy()

    # safety clean
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan).fillna(-999.25)

    # build column names with units
    new_columns = []
    for col in selected_columns:
        unit = get_unit_flexible(col) or ""
        if unit:
            new_columns.append(f"{col} ({unit})")
        else:
            new_columns.append(col)

    df_clean.columns = new_columns

    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_clean.to_excel(
            writer,
            sheet_name="DATA",
            index=False
        )

    return buffer.getvalue()

def export_excel_metadata_sheet(df, selected_columns):
    """
    Excel export with metadata sheet (Curve + Unit)
    """

    df_clean = df[selected_columns].copy()

    # safety clean
    df_clean = df_clean.replace([np.inf, -np.inf], np.nan).fillna(-999.25)

    # build unit table
    meta_df = pd.DataFrame({
        "Curve": selected_columns,
        "Unit": [get_unit_flexible(col) or "" for col in selected_columns]
    })

    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:

        # MAIN DATA
        df_clean.to_excel(
            writer,
            sheet_name="DATA",
            index=False
        )

        # METADATA
        meta_df.to_excel(
            writer,
            sheet_name="UNITS",
            index=False
        )

    return buffer.getvalue()

def render_fields(fields, default_well, well_override, cols=2):
    columns = st.columns(cols)
    for i, ui_key in enumerate(fields):
        las_key = FIELD_MAPPING[ui_key]
        default_val = default_well.get(las_key, "")
        las_obj = get_meta("las")

        # 🔹 ambil unit lama
        default_unit = ""
        if las_obj:
            for item in las_obj.well:
                if item.mnemonic.upper() == las_key:
                    default_unit = item.unit or ""
                    break

        if not default_unit:
            default_unit = UNIT_MAPPING.get(las_key, "")

        with columns[i % cols]:

            # 🔥 INLINE LAYOUT
            if las_key in FIELDS_WITH_UNIT:

                c1, c2 = st.columns([3, 1])

                with c1:
                    value_input = st.text_input(
                        ui_key,
                        value=default_val,
                        key=f"well_val_{ui_key}"
                    )

                with c2:
                    unit_input = st.text_input(
                        label="Unit",
                        value=default_unit,
                        key=f"well_unit_{ui_key}"
                    )

            else:
                value_input = st.text_input(
                    ui_key,
                    value=default_val,
                    key=f"well_val_{ui_key}"
                )
                unit_input = ""

            well_override[ui_key] = {
                "value": value_input,
                "unit": unit_input
            }

def export_data(df):
    """
    Flexible export:
    - full dataset
    - filtered dataset from Data Table
    - calculated curves included
    - user can rename file before download
    """

    # =====================================================
    # Select data source
    # =====================================================

    has_filtered = "export_df" in st.session_state
    st.markdown("### Data source")
    source_option = st.radio(
        "Data source",
        ["Full dataset", "Filtered dataset from Data Table"]
        if has_filtered else ["Full dataset"],
        horizontal=True,
        label_visibility="collapsed"
    )

    if source_option == "Filtered dataset from Data Table":
        df_export = st.session_state["export_df"].copy()

        st.info(
            f"Using filtered data ({len(df_export)} rows)"
        )
    else:
        df_export = df.copy()
        st.info(
            f"Using full dataset ({len(df_export)} rows)"
        )


    # =====================================================
    # Append calculated curves
    # =====================================================

    if 'df_vsh' in st.session_state and 'vsh_method' in st.session_state:

        method = st.session_state['vsh_method']
        col_name = f"VSH_{method.replace(' ', '_')}"
        df_export[col_name] = st.session_state.df_vsh


    if 'df_poro' in st.session_state and 'por_method' in st.session_state:

        method = st.session_state['por_method']
        col_name = f"PHI_{method.replace(' ', '_')}"
        df_export[col_name] = st.session_state.df_poro


    if 'df_sw' in st.session_state and 'sw_method_used' in st.session_state:

        method = st.session_state['sw_method_used']
        col_name = f"SW_{method.replace(' ', '_')}"
        df_export[col_name] = st.session_state.df_sw


    if 'Perm' in st.session_state and 'Perm_method' in st.session_state:

        method = st.session_state['Perm_method']
        col_name = f"PERM_{method}"
        df_export[col_name] = st.session_state['Perm']


    # =====================================================
    # Column selector
    # =====================================================
    st.markdown("### Select curves")

    selected_columns = st.multiselect(
        "Columns to export",
        options=df_export.columns.tolist(),
        default=df_export.columns.tolist()
    )

    if not selected_columns:
        st.warning("Select at least one column")
        return

    df_selected = df_export[selected_columns]

    df_selected = df_export[selected_columns].copy()

    # 🔥 FIX: ensure depth is column
    if df_selected.index.name:
        depth_name = df_selected.index.name

        if depth_name not in df_selected.columns:
            df_selected = df_selected.reset_index()
            selected_columns = [depth_name] + selected_columns
    # =====================================================
    # Preview
    # =====================================================
    st.markdown("### Preview")
    st.dataframe(
        df_selected,
        use_container_width=True,
        height=300
    )

    # =====================================================
    # Format
    # =====================================================
    export_format = st.radio(
        "Export Format",
        ["LAS", "CSV", "Excel"],
        horizontal=True
    )

    # =====================================================
    # WELL METADATA (LAS ONLY)
    # =====================================================
    well_override = {}
    if export_format == "LAS":

        st.markdown("### 🧾 WELL Metadata Editor")

        las_obj = get_meta("las")

        default_well = {}
        if las_obj:
            for item in las_obj.well:
                default_well[item.mnemonic.upper()] = str(item.value or "")

        # =========================
        # GROUPED UI
        # =========================

        with st.expander("🏢 Basic Info", expanded=True):
            render_fields(["COMPANY", "WELL NAME", "FIELD", "LOCATION", "DATE"],
                          default_well=default_well,
                          well_override=well_override)

        with st.expander("🌍 Geography"):
            render_fields(["LATITUDE", "LONGITUDE", "COUNTY", "STATE", "PROVINCE", "COUNTRY"],
                          default_well=default_well,
                          well_override=well_override)

        with st.expander("🛠 Service"):
            render_fields(["SERVICE COMPANY", "RIG"],
                          default_well=default_well,
                          well_override=well_override)

        with st.expander("🆔 Identifier"):
            render_fields(["UNIQUE WELL ID", "API REFERENCE NUMBER"],
                          default_well=default_well,
                          well_override=well_override)

        with st.expander("📏 Elevation"):
            render_fields(["ELEVATION", "KB", "GL", "DF", "GEODETIC DATUM"],
                          default_well=default_well,
                          well_override=well_override)

    # =====================================================
    # File name input
    # =====================================================
    default_name = "well_export"
    file_name_input = st.text_input(
        "File Name",
        value=default_name,
        help="Extension will be added automatically"
    )

    unit_style = None  # default

    if export_format == "CSV":
        unit_style = st.selectbox(
            "Unit style",
            ["inline", "separate row"]
        )

    elif export_format == "Excel":
        unit_style = st.selectbox(
            "Unit style",
            ["inline", "separate row", "metadata sheet"]
        )

    # =====================================================
    # Prepare file (no auto download)
    # =====================================================
    if st.button(
        "Prepare file",
        use_container_width=True
    ):
        if export_format == "LAS":
            st.session_state["export_file"] = build_las_file(df_selected, selected_columns, well_override=well_override)
            st.session_state["export_name"] = file_name_input + ".las"

        elif export_format == "CSV":

            if unit_style == "inline":
                st.session_state["export_file"] = export_csv_inline(df_selected, selected_columns)

            elif unit_style == "separate row":
                st.session_state["export_file"] = export_csv_separate_row(df_selected, selected_columns)
            st.session_state["export_name"] = file_name_input + ".csv"

        elif export_format == "Excel":

            if unit_style == "inline":
                st.session_state["export_file"] = export_excel_inline(df_selected, selected_columns)

            elif unit_style == "separate row":
                st.session_state["export_file"] = export_excel_separate_row(df_selected, selected_columns)

            else:
                st.session_state["export_file"] = export_excel_metadata_sheet(df_selected, selected_columns)
            st.session_state["export_name"] = file_name_input + ".xlsx"

        st.success("File ready for download")
    # =====================================================
    # Download button appears only after prepare
    # =====================================================
    if "export_file" in st.session_state:
        st.download_button(
            "Download file",
            st.session_state["export_file"],
            file_name=st.session_state["export_name"],
            use_container_width=True
        )

# modules/loaders/project_folder_loader.py

from pathlib import Path
import pandas as pd

SUPPORTED = {
    "well": [".las", ".csv", ".xlsx", ".xls"],
    "trajectory": [".csv", ".xlsx"],
    "seismic": [".sgy", ".segy"],
    "horizon": [
        ".xyz",
        ".csv",
        ".txt",
        ".dat"
    ],
    "fault": [
        ".xyz",
        ".csv",
        ".txt",
        ".dat"
    ]
}

def detect_type(file_path):

    name = file_path.name.lower()
    ext = file_path.suffix.lower()

    # WELL DATA
    if ext in [".las", ".csv", ".xlsx", ".xls"]:

        if (
            "traj" in name
            or "trajectory" in name
            or "survey" in name
        ):
            return "trajectory"

        return "well"

    # Seismic
    if ext in [".sgy", ".segy"]:
        return "seismic"

    # Trajectory
    if (
        "traj" in name
        or "trajectory" in name
        or "survey" in name
    ):
        return "trajectory"

    # Fault
    if "fault" in name:
        return "fault"

    # Horizon
    if any(
        k in name
        for k in [
            "horizon",
            "top",
            "surface",
            "pick"
        ]
    ):
        return "horizon"

    # Generic horizon extensions
    if ext in [
        ".xyz",
        ".txt",
        ".dat"
    ]:
        return "horizon"

    if ext in [".csv", ".xlsx"]:
        return "trajectory"

    return None


def scan_project_folder(base_path):
    base = Path(base_path)

    results = {
        "well": [],
        "trajectory": [],
        "seismic": [],
        "horizon": [],
        "fault": []
    }

    if not base.exists():
        raise ValueError(f"path not found: {base_path}")

    for f in base.rglob("*"):
        if not f.is_file():
            continue

        dtype = detect_type(f)
        if dtype:
            results[dtype].append(f)

    return results


def build_file_table(scan_result):
    rows = []

    for dtype, files in scan_result.items():
        for f in files:
            rows.append({
                "Type": dtype,
                "File": f.name,
                "Folder": str(f.parent),
                "Path": str(f)
            })

    return pd.DataFrame(rows)

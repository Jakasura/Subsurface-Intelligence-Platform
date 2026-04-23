# modules/loaders/project_folder_loader.py

from pathlib import Path
import pandas as pd

SUPPORTED = {
    "las": [".las"],
    "trajectory": [".csv", ".xlsx"],
    "seismic": [".sgy", ".segy"],
    "horizon": [".xyz", ".csv"],
    "fault": [".xyz", ".csv"]
}


def detect_type(file_path):
    """smarter detection using filename keywords"""
    name = file_path.name.lower()
    ext = file_path.suffix.lower()

    if ext == ".las":
        return "las"
    if ext in [".sgy", ".segy"]:
        return "seismic"
    if "traj" in name or "survey" in name:
        return "trajectory"
    if "horizon" in name or "top" in name:
        return "horizon"
    if "fault" in name:
        return "fault"
    if ext in [".csv", ".xlsx"]:
        return "trajectory"
    if ext == ".xyz":
        return "horizon"

    return None


def scan_project_folder(base_path):
    base = Path(base_path)

    results = {
        "las": [],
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

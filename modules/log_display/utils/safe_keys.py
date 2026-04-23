# utils/safe_keys.py

from typing import Dict, Any
import re


def get_safe(
    data: Dict[str, Any],
    key: str,
    default: Any = None
) -> Any:
    return data.get(key, default)


def require_key(
    data: Dict[str, Any],
    key: str
) -> Any:
    if key not in data:
        raise KeyError(f"Missing required key: '{key}'")
    return data[key]


# =========================================
# NEW: Safe Streamlit Key Generator
# =========================================
def safe_key(value: str) -> str:
    """
    Convert any string into a Streamlit-safe key.
    Removes spaces and special characters.
    """
    if not isinstance(value, str):
        value = str(value)

    # Replace non-alphanumeric characters with underscore
    value = re.sub(r"[^a-zA-Z0-9_]", "_", value)

    # Avoid leading digit
    if value and value[0].isdigit():
        value = f"key_{value}"

    return value.lower()
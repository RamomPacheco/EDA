"""Add project root to sys.path when running notebooks without editable install."""

from __future__ import annotations

import sys
from pathlib import Path


def setup_project_path() -> Path:
    """Ensure the repository root is importable and return it."""
    root = Path(__file__).resolve().parents[2]
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    return root

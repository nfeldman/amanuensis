"""Slug, id, and path helpers.

Consistent routing for cross-reference resolution: every subsystem,
concern, seam, finding, diagnosticity matrix, and field note gets a
deterministic slug. The cross-ref resolver pass uses the same rules
to turn text like "B-01", "CC-1", "SM-3", "B01-1" into links.
"""
from __future__ import annotations

import re


def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9-]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-") or "untitled"


def subsystem_slug(subsystem_id: str, name: str | None = None) -> str:
    sid = subsystem_id.lower().replace("-", "")
    if name:
        return f"{sid}-{slugify(name)}"
    return sid


def subsystem_page(subsystem_id: str, name: str | None = None) -> str:
    return f"subsystems/{subsystem_slug(subsystem_id, name)}.html"


def matrix_slug(matrix_id: int) -> str:
    return f"dm-{matrix_id}"


def matrix_page(matrix_id: int) -> str:
    return f"diagnosticity/{matrix_slug(matrix_id)}.html"

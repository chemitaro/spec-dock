"""Version 1 patches describe disk contents, independently of sidecar history."""

from __future__ import annotations

import base64
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

Patch = list[dict[str, str]]


def make_patch(initial: Mapping[str, tuple[str, bytes]], final: Mapping[str, tuple[str, bytes]]) -> Patch:
    patch = [{"op": "delete", "path": name} for name in sorted(initial.keys() - final.keys())]
    for name in sorted(final):
        mode, raw = final[name]
        if initial.get(name) != (mode, raw):
            patch.append({
                "op": "put",
                "path": name,
                "mode": mode,
                "content_base64": base64.b64encode(raw).decode("ascii"),
            })
    return patch

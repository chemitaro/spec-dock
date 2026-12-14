"""Read only fixed Git objects. Never follow a symlink or materialize a checkout."""

from __future__ import annotations

import base64
import hashlib
import re
from typing import TYPE_CHECKING, Any

from spec_dock.runtime.domain.canonical_layout import scope_relative
from spec_dock.runtime.infra.pr_gate import require, sha, string

if TYPE_CHECKING:
    from spec_dock.runtime.infra.github_structure import GithubStructureClient


class InvalidDocuments(ValueError):
    """A confirmed catalog violation, distinct from an incomplete Git read."""


class Catalog:
    def __init__(self, client: GithubStructureClient, default_sha: str):
        self.client = client
        self.default_sha = default_sha
        self.trees: dict[str, dict[str, Any]] = {}
        ref = self._get("ref/heads/spec-dock/canonical")
        require(ref["ref"] == "refs/heads/spec-dock/canonical" and ref["object"]["type"] == "commit")
        self.canonical_sha = sha(ref["object"]["sha"])

    def _get(self, path: str) -> Any:
        return self.client.api.request(
            "GET", f"repos/{self.client.repository.slug}/git/{path}", wait_rate_limit=False
        ).body

    def _tree(self, oid: str) -> dict[str, Any]:
        if oid not in self.trees:
            data = self._get(f"trees/{oid}")
            require(data["sha"] == oid and data["truncated"] is False and isinstance(data["tree"], list))
            entries = {string(item["path"]): item for item in data["tree"]}
            require(len(entries) == len(data["tree"]))
            self.trees[oid] = entries
        return self.trees[oid]

    def _directory(self, commit: str, parts: tuple[str, ...], *, optional: bool = False) -> dict[str, Any]:
        data = self._get(f"commits/{commit}")
        require(data["sha"] == commit)
        tree = self._tree(sha(data["tree"]["sha"]))
        for part in parts:
            if part not in tree:
                if optional:
                    return {}
                raise InvalidDocuments
            item = tree[part]
            if item["type"] != "tree" or item["mode"] != "040000":
                raise InvalidDocuments
            tree = self._tree(sha(item["sha"]))
        return tree

    def _blob(self, item: dict[str, Any]) -> bytes:
        if item["type"] != "blob" or item["mode"] not in ("100644", "100755"):
            raise InvalidDocuments
        oid = sha(item["sha"])
        data = self._get(f"blobs/{oid}")
        require(
            data["sha"] == oid
            and data["encoding"] == "base64"
            and type(data["size"]) is int
            and 0 <= data["size"] <= 1024**2
        )
        content = base64.b64decode(string(data["content"], empty=True).replace("\n", ""), validate=True)
        require(
            len(content) == data["size"]
            and hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest() == oid
        )
        return content

    def documents(self, target: str) -> tuple[dict[str, bytes], dict[str, bytes]]:
        parts = scope_relative(target).parts
        bucket = self._directory(self.canonical_sha, parts[:-1])
        number = target.partition("-")[2]
        if any(f"{kind}-{number}" in bucket for kind in ("epic", "init")):
            raise InvalidDocuments
        tree = self._directory(self.canonical_sha, parts)
        if "cue.mod" in tree or any(".conflict-" in name for name in tree):
            raise InvalidDocuments
        required = {"requirement", "design", "plan"}
        cue = {name + ".cue" for name in required}
        legacy = {name + ".md" for name in required}
        if legacy <= tree.keys() and not cue.intersection(tree):
            if not all(self._blob(tree[name]).strip() for name in legacy):
                raise InvalidDocuments
            return {}, {}
        if not cue <= tree.keys() or legacy.intersection(tree):
            raise InvalidDocuments
        docs = {name: self._blob(tree[name]) for name in (cue | {"explanation.html"}) & tree.keys()}
        types = self._directory(self.default_sha, ("spec-dock", "cue"), optional=True)
        if "cue.mod" in types or any(".conflict-" in name for name in types):
            raise InvalidDocuments
        definitions: dict[str, bytes] = {}
        for name, item in types.items():
            if not name.endswith(".cue"):
                continue
            if not re.fullmatch(r"[a-zA-Z0-9_.-]+\.cue", name) or len(definitions) >= 64:
                raise InvalidDocuments
            definitions[name] = self._blob(item)
        return docs, definitions

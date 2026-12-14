"""Evaluate downloaded documents in a disposable, credential-free process."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from spec_dock.runtime.infra.pr_catalog import InvalidDocuments


def _check_source(source: str) -> None:
    """Ignore literal text and line comments, checking interpolated expressions as code."""
    tokens = re.compile(r"""//[^\n]*|(?P<hash>#+)?(?P<quote>"{3}|'{3}|"|')|#+|@(?:embed|extern|if)\b|\bimport\b|[()]""")

    def scan(start: int, depth: int, *, nested: bool = False) -> int:
        while match := tokens.search(source, start):
            start = match.end()
            # Consume a bare run once, without retrying the quoted form at every hash.
            if match[0].startswith("//") or (not match["quote"] and match[0].startswith("#")):
                continue
            if match["quote"]:
                hashes = match["hash"] or ""
                end = match["quote"] + hashes
                escape = "\\" + hashes
                marker = re.compile(re.escape(end) + "|" + re.escape(escape))
                while part := marker.search(source, start):
                    start = part.end()
                    if part[0] == end:
                        break
                    if source.startswith("(", start):
                        start = scan(start + 1, 1, nested=True)
                    else:
                        start += 1
                else:
                    raise InvalidDocuments
            elif match[0] == "(":
                depth += 1
            elif match[0] == ")":
                depth -= 1
                if depth == 0 and nested:
                    return start
            else:
                raise InvalidDocuments
        return len(source)

    scan(0, 1)


def check_remote_documents(docs: dict[str, bytes], definitions: dict[str, bytes]) -> tuple[str, ...]:
    if not docs:
        return ()
    cue = shutil.which("cue")
    if not cue:
        raise RuntimeError
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for folder, files in ((root / "scope", docs), (root / "spec-dock/cue", definitions)):
            folder.mkdir(parents=True)
            for name, content in files.items():
                if Path(name).name != name or name in (".", ".."):
                    raise InvalidDocuments
                if name.endswith(".cue"):
                    # Only the shipped types can import packages. Disable file and code attributes too.
                    source = content.decode("utf-8-sig")
                    _check_source(source)
                with (folder / name).open("xb") as stream:
                    stream.write(content)
        env = {
            "PATH": str(Path(cue).absolute().parent) + os.pathsep + os.defpath,
            "HOME": temp,
            "TMPDIR": temp,
            "CUE_REGISTRY": "none",
            "CUE_CACHE_DIR": temp,
            "GOMEMLIMIT": "256MiB",
            "GOMAXPROCS": "2",
        }
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-m", "spec_dock.runtime.application.pr_documents"],
                env=env,
                cwd=root,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=25,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise RuntimeError from error
        if result.returncode == 3:
            raise InvalidDocuments
        if result.returncode:
            raise RuntimeError
        return tuple(json.loads(result.stdout))


def _isolated() -> int:
    import resource

    from spec_dock.runtime.application.scope_check import check_scope_documents
    from spec_dock.runtime.infra.cue_tool import locate_cue

    resource.setrlimit(resource.RLIMIT_CPU, (12, 12))
    resource.setrlimit(resource.RLIMIT_FSIZE, (8 * 1024**2, 8 * 1024**2))
    if sys.platform == "linux":
        resource.setrlimit(resource.RLIMIT_AS, (2 * 1024**3, 2 * 1024**3))
    if locate_cue(timeout=3).version != "v0.17.1":
        return 5
    report = check_scope_documents(Path("scope"), kind="issue", shown="scope", repository_root=Path.cwd(), timeout=5)
    if report.errors or not report.checked:
        return 3
    print(json.dumps([w.code for w in report.warnings]))
    return 0


if __name__ == "__main__":
    sys.exit(_isolated())

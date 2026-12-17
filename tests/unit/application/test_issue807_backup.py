"""Protected roots may have different lexical and physical spellings."""

import os
from pathlib import Path
from unittest.mock import Mock

import pytest

from spec_dock.runtime.application import direct_static_update as update


def test_protected_roots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    roots = [tmp_path / name / "root" for name in ("target", "other", "common", "prefix", "package")]
    for root in roots:
        root.mkdir(parents=True)
    package_file = roots[4] / "runtime/application/update.py"
    package_file.parent.mkdir(parents=True)
    package_file.touch()
    monkeypatch.setattr(update, "__file__", str(package_file))
    monkeypatch.setattr(update.sys, "prefix", str(roots[3]))
    context = Mock(root=roots[0], common_dir=roots[2])
    registered = tmp_path / "registered"
    registered.symlink_to(roots[1])
    for root in roots:
        alias = root.parent / "alias"
        alias.symlink_to(root)
        for path in (root, root.parent, root / "new", alias, alias / "new"):
            with pytest.raises(ValueError):
                update.update_backup_destination(str(path), context, (registered,))
        assert update.update_backup_destination(str(root.parent / "root-other"), context, (registered,))
    roots[1].rmdir()
    with pytest.raises(ValueError, match="registered"):
        update.update_backup_destination(str(tmp_path / "new"), context, (registered,))


def test_same_physical_ancestor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "protected"
    root.mkdir()
    alternate = tmp_path / "alternate"
    (alternate / "child").mkdir(parents=True)
    native = Path.stat

    def stat(path: Path, *, follow_symlinks: bool = True) -> os.stat_result:
        return native(root if path == alternate else path, follow_symlinks=follow_symlinks)

    monkeypatch.setattr(Path, "stat", stat)
    with pytest.raises(ValueError):
        update.update_backup_destination(str(alternate / "child/new"), Mock(root=root, common_dir=root), ())

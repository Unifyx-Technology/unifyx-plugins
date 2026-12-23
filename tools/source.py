"""Inspect the upstream gitlink offline. Only fetch() can initialize it."""

import os
import re
import subprocess
from pathlib import Path

URL = "https://github.com/cursor/plugins.git"
DIRECTORIES = {
    "unifyx": "plugins/unifyx_plugins",
    "cursor": "plugins/cursor_plugins",
}
PATH = DIRECTORIES["cursor"]
# Keep the Git module name stable when its working directory moves.
NAME = "cursor-plugins"


def _git(root, *args, optional=False):
    result = subprocess.run(
        [
            "git",
            "-c",
            f"core.hooksPath={os.devnull}",
            "-c",
            "submodule.recurse=false",
            "-c",
            "fetch.recurseSubmodules=false",
            *args,
        ],
        cwd=root,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
        text=True,
        capture_output=True,
        timeout=180,
    )
    if optional and result.returncode == 1:
        return ""
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"Git 检查失败 {PATH}")
    return result.stdout.removesuffix("\n")


def pin(root: Path) -> str:
    """Return the fixed commit from the catalog index, never upstream HEAD."""
    if Path(_git(root, "rev-parse", "--show-toplevel")) != root.resolve():
        raise ValueError("请在插件目录仓库中核验上游来源")
    modules = root / ".gitmodules"
    if modules.is_symlink() or not modules.is_file():
        raise ValueError("请核对 .gitmodules 文件")
    owner = _git(
        root,
        "config",
        "-f",
        ".gitmodules",
        "--get-regexp",
        r"^submodule\..*\.path$",
        r"^plugins(/cursor_plugins)?$",
    )
    key = f"submodule.{NAME}.url"
    if (
        owner != f"submodule.{NAME}.path {PATH}"
        or _git(root, "config", "-f", ".gitmodules", "--get-all", key) != URL
        or _git(root, "config", "--get-all", key, optional=True) not in ("", URL)
        or _git(root, "ls-remote", "--get-url", URL) != URL
    ):
        raise ValueError(f"请核对 {PATH} 来源及本地 URL 配置")
    entry = _git(root, "ls-files", "--stage", "--", PATH)
    match = re.fullmatch(r"160000 ([0-9a-f]{40}) 0\t" + re.escape(PATH), entry)
    if not match:
        raise ValueError(f"缺少有效的 Git 子模块指针 {PATH}")
    return match[1]


def _current(root: Path) -> str:
    path = root / PATH
    for item in (path.parent, path):
        if item.is_symlink() or (item.exists() and not item.is_dir()):
            raise ValueError(f"请保护已有路径 {item}")
    gitdir = Path(_git(root, "rev-parse", "--absolute-git-dir"))
    expected = gitdir / "modules" / NAME
    if expected.resolve() != expected:
        raise ValueError(f"请检查子模块元数据路径 {expected}")
    if not path.exists() or not any(path.iterdir()):
        if expected.exists():
            raise ValueError(f"已有未检出的子模块元数据，请先核对 {expected}")
        return ""
    link = path / ".git"
    if (
        link.is_symlink()
        or not link.is_file()
        or Path(_git(path, "rev-parse", "--absolute-git-dir")) != expected
        or Path(_git(path, "rev-parse", "--show-toplevel")) != path.resolve()
        or _git(path, "remote", "get-url", "--all", "origin") != URL
    ):
        raise ValueError(f"请核对 {PATH} 的工作区及远程仓库")
    if _git(
        path,
        "status",
        "--porcelain",
        "--untracked-files=all",
        "--ignored",
        "--ignore-submodules=none",
    ):
        raise ValueError(f"请先保存 {PATH} 的本地改动和额外文件")
    return _git(path, "rev-parse", "HEAD")


def ready(root: Path) -> bool:
    """An absent source is valid offline. A different checkout is not."""
    target = pin(root)
    current = _current(root)
    if current and current != target:
        raise ValueError(f"{PATH} 版本与目录锁定提交不一致，请核对后更新")
    return bool(current)


def fetch(root: Path) -> None:
    """Check out the indexed gitlink without following branches or hooks."""
    target = pin(root)
    current = _current(root)
    if current == target:
        return
    # A shallow submodule may have fetched the previous pin by SHA only.
    # Accept a commit recorded at this path, even outside origin/main.
    if (
        current
        and _git(root / PATH, "rev-list", "-1", "HEAD", "--not", "--remotes=origin")
        and not _git(
            root,
            "log",
            "-1",
            "--all",
            "--reflog",
            "--format=%H",
            f"--find-object={current}",
            "--",
            PATH,
        )
    ):
        raise ValueError(f"请先保护 {PATH} 尚未确认来源的提交")
    _git(root, "submodule", "update", "--init", "--checkout", "--", PATH)
    if not ready(root):
        raise ValueError(f"未检出 {PATH}，请检查子模块配置")

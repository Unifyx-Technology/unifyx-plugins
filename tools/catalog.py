"""Resolve reviewed Markdown references without running any of them."""

import argparse
import json
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import source

ROOT = Path(__file__).resolve().parents[1]
BASE = {"base", "engineering"}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def names(items, known):
    if (
        not isinstance(items, list)
        or any(not isinstance(i, str) or i not in known for i in items)
        or len(set(items)) != len(items)
    ):
        raise ValueError(f"目录选项无效或重复 {items!r}")
    return set(items)


def document(root, path):
    file = root / path
    if (
        file.resolve() != file
        or not file.is_file()
        or not file.read_text(encoding="utf-8").strip()
    ):
        raise ValueError(f"入口缺失、为空或为链接 {path}")


def read_registry(root, available):
    document(root, "registry.toml")
    data = tomllib.loads((root / "registry.toml").read_text(encoding="utf-8"))
    entries, profiles = data.get("entries"), data.get("profiles")
    if (
        set(data) != {"version", "entries", "profiles"}
        or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", str(data.get("version")))
        or not isinstance(entries, dict)
        or not entries
        or not isinstance(profiles, dict)
        or not BASE <= profiles.keys()
    ):
        raise ValueError("工作流目录格式无效")
    for name, entry in entries.items():
        if (
            not SLUG.fullmatch(name)
            or not isinstance(entry, dict)
            or set(entry) - {"origin", "policy", "about", "paths"}
            or entry.get("policy", "optional")
            not in ("optional", "required", "restricted", "blocked")
            or not isinstance(entry.get("about"), str)
            or not entry["about"].strip()
        ):
            raise ValueError(f"条目无效 {name}")
        origin = entry.get("origin", "cursor")
        if not isinstance(origin, str) or origin not in source.DIRECTORIES:
            raise ValueError(f"条目来源无效 {name}")
        base = Path(source.DIRECTORIES[origin]) / name
        paths = entry.get("paths")
        if not isinstance(paths, list) or not paths:
            raise ValueError(f"缺少入口 {name}")
        for path in paths:
            if not isinstance(path, str) or not re.fullmatch(
                r"(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.md", path
            ):
                raise ValueError(f"仅支持条目内的 Markdown 路径 {path!r}")
            if origin == "unifyx" or available:
                document(root, base / path)
        if len(paths) != len(set(paths)):
            raise ValueError(f"条目存在重复路径 {name}")
        entry["paths"] = [(base / path).as_posix() for path in paths]
    for profile, selected in profiles.items():
        if not SLUG.fullmatch(profile) or not names(selected, allowed(entries)):
            raise ValueError(f"组合无效 {profile}")
    return data


def allowed(entries):
    return {
        name
        for name, e in entries.items()
        if e.get("policy") not in ("restricted", "blocked")
    }


def resolve(data, config):
    entries, profiles = data["entries"], data["profiles"]
    if not isinstance(config, dict) or set(config) - {"profiles", "include"}:
        raise ValueError("请检查 unifyx.toml 的 [plugins] 表")
    groups = names(config.get("profiles"), profiles)
    if not BASE <= groups:
        raise ValueError("项目需包含 base 和 engineering")
    required = {name for name, e in entries.items() if e.get("policy") == "required"}
    chosen = required | names(config.get("include", []), allowed(entries))
    for group in groups:
        chosen.update(profiles[group])
    return required, chosen


def preference_file(project):
    def git(*args):
        return subprocess.check_output(
            ["git", *args], cwd=project, text=True
        ).removesuffix("\n")

    marker = project / ".git"
    if marker.is_symlink() or Path(git("rev-parse", "--show-toplevel")) != project:
        raise ValueError("请在目标仓库根目录管理个人选择")
    directory = Path(git("rev-parse", "--absolute-git-dir"))
    # A .git file alone can point to another repository. Require a backlink.
    owned = marker.is_dir() and directory == marker
    if marker.is_file():
        link = directory / "gitdir"
        if link.is_file() and not link.is_symlink():
            back = link.read_text(encoding="utf-8").removesuffix("\n")
            owned = (directory / back).resolve() == marker
        elif git("rev-parse", "--show-superproject-working-tree"):
            tree = git("config", "--local", "--get", "core.worktree")
            owned = (directory / tree).resolve() == project
    if not owned:
        raise ValueError("Git 元数据与目标工作区不匹配")
    path = directory / "unifyx-workflows.json"
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"个人选择路径无效 {path}")
    return path


def preferences(path, valid):
    if not path.exists():
        return set(), set()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) - {"enable", "disable"}:
        raise ValueError("个人选择格式无效，请核对后运行 restore")
    on, off = (names(data.get(k, []), valid) for k in ("enable", "disable"))
    if on & off:
        raise ValueError("个人选择存在冲突")
    return on, off


def save(path, selected, defaults):
    choices = {
        "enable": sorted(selected - defaults),
        "disable": sorted(defaults - selected),
    }
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, delete=False, encoding="utf-8"
    ) as stream:
        json.dump(choices, stream, sort_keys=True)
        stream.write("\n")
    Path(stream.name).replace(path)


def display(entries, selected, required):
    for number, (name, item) in enumerate(entries.items(), 1):
        mark = "x" if name in selected else " "
        status = {"restricted": "受限", "blocked": "禁用", "required": "必选"}.get(
            item.get("policy"), "已选" if name in selected else "可选"
        )
        print(f"{number:2}. [{mark}] {name:22} {status}  {item['about']}")


def choose(entries, selected, required):
    choices = list(entries)
    result = selected.copy()
    while True:
        display(entries, result, required)
        reply = input("输入编号切换，s 保存，q 取消 > ").strip().lower()
        if reply == "q":
            return None
        if reply == "s":
            return result
        if reply not in {str(i) for i in range(1, len(choices) + 1)}:
            continue
        name = choices[int(reply) - 1]
        if name in allowed(entries) - required:
            result.symmetric_difference_update({name})
        else:
            print("团队策略锁定，不能更改。")


def run(args):
    project = args.project.resolve() if args.project else ROOT
    config = {"profiles": sorted(BASE)}
    if args.project:
        document(project, "unifyx.toml")
        config = tomllib.loads(
            (project / "unifyx.toml").read_text(encoding="utf-8")
        ).get("plugins")
    action = args.action
    revision = source.pin(ROOT)
    if action == "fetch":
        resolve(read_registry(ROOT, False), config)
        source.fetch(ROOT)
    available = source.ready(ROOT)
    if args.sources and not available:
        raise ValueError("尚未检出上游资料")
    data = read_registry(ROOT, available)
    entries = data["entries"]
    required, defaults = resolve(data, config)
    status = "已检出" if available else "未检出，请在项目中运行 make plugins-fetch"
    if action in ("check", "fetch"):
        print(f"团队目录 v{data['version']} · {revision} · {status}")
        return
    valid = allowed(entries) - required
    path = preference_file(project)
    if action == "restore":
        save(path, defaults, defaults)
    on, off = preferences(path, valid)
    selected = (defaults | on) - off
    if action == "select" and (args.enable or args.disable):
        on, off = names(args.enable, valid), names(args.disable, valid)
        if on & off:
            raise ValueError("同一条目不可同时启用和禁用")
        selected = (selected | on) - off
        save(path, selected, defaults)
    elif (
        action == "select"
        and not args.json
        and sys.stdin.isatty()
        and sys.stdout.isatty()
    ):
        selected = choose(entries, selected, required)
        if selected is None:
            return
        save(path, selected, defaults)
    if action == "list":
        display(entries, selected, required)
        return
    docs = {
        name: [str((ROOT / p).relative_to(project, walk_up=True)) for p in e["paths"]]
        for name, e in entries.items()
        if name in selected
    }
    if args.json:
        print(
            json.dumps(
                {"revision": revision, "available": available, "selected": docs},
                ensure_ascii=False,
            )
        )
        return
    print(f"cursor/plugins · {revision[:12]} · {status}")
    for name, paths in docs.items():
        print(f"{name} · {entries[name]['about']}")
        for doc in paths:
            print("  " + doc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("list", "plan", "select", "restore", "check", "fetch")
    )
    parser.add_argument("--project", type=Path)
    parser.add_argument("--enable", action="append", default=[])
    parser.add_argument("--disable", action="append", default=[])
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--sources", action="store_true", help="要求上游已检出")
    args = parser.parse_args()
    if args.action != "select" and (args.enable or args.disable):
        parser.error("--enable/--disable 只用于 select")
    try:
        run(args)
    except (OSError, ValueError, EOFError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"工作流目录检查失败 · {exc}") from exc


if __name__ == "__main__":
    main()

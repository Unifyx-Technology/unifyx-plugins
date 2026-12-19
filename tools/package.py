"""离线核对三端入口，生成只含清单、工作流和使用说明的发行包。"""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

BASE = Path(__file__).resolve().parents[1]
NAME = "unifyx-dev"
ROOT = f"plugins/{NAME}"
SKILL = f"{ROOT}/skills/unifyx-flow"
ENTRY = f"{SKILL}/SKILL.md"
CARDS = {"plan", "feature", "bugfix", "review", "verify"}
REFERENCES = {f"references/{name}.md" for name in CARDS}
CODEX, CLAUDE, CURSOR = (
    f"{ROOT}/.{client}-plugin/plugin.json"
    for client in ("codex", "claude", "cursor")
)
SOURCES = {
    ".agents/plugins/marketplace.json": {
        "source": "local",
        "path": f"./{ROOT}",
    },
    ".claude-plugin/marketplace.json": f"./{ROOT}",
    ".cursor-plugin/marketplace.json": f"./{ROOT}",
}
FILES = {
    "LICENSE",
    "README.md",
    *SOURCES,
    CODEX,
    CLAUDE,
    CURSOR,
    ENTRY,
    *(f"{SKILL}/{ref}" for ref in REFERENCES),
}


def read_files() -> dict[str, bytes]:
    result = {}
    for name in (
        "plugins",
        ".agents",
        ".claude-plugin",
        ".cursor-plugin",
        "README.md",
        "LICENSE",
    ):
        root = BASE / name
        for path in (root, *root.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"不接受符号链接 {path}")
            if path.is_file():
                result[path.relative_to(BASE).as_posix()] = path.read_bytes()
    return result


def validate(files: dict[str, bytes], expected: str | None = None) -> str:
    if files.keys() != FILES:
        raise ValueError(f"发行文件差异 {sorted(FILES ^ files.keys())}")
    base = json.loads(files[CLAUDE])
    version = base["version"]
    if not re.fullmatch(r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}", version):
        raise ValueError("请使用 X.Y.Z 版本号")
    if expected is not None and expected != version:
        raise ValueError(f"清单版本 {version} 与目标版本 {expected} 不符")
    if (
        set(base)
        != {"name", "version", "description", "author", "repository", "license"}
        or base["name"] != NAME
        or base["author"] != {"name": "Unifyx Technology"}
        or base["repository"]
        != "https://github.com/Unifyx-Technology/unifyx-plugins"
        or not base["description"].strip()
        or base["license"] != "Apache-2.0"
    ):
        raise ValueError(f"插件元数据或权限有误 {CLAUDE}")
    common = {**base, "skills": "./skills/"}
    if json.loads(files[CODEX]) != common or json.loads(files[CURSOR]) != {
        **common,
        "displayName": "Unifyx Dev",
    }:
        raise ValueError("三端插件清单不一致或含有未声明的能力")
    for path, source in SOURCES.items():
        catalog = json.loads(files[path])
        entry = {"name": NAME, "source": source}
        if path.startswith(".agents/"):
            metadata = {"interface": {"displayName": "Unifyx"}}
            entry["policy"] = {
                "installation": "AVAILABLE",
                "authentication": "ON_INSTALL",
            }
            entry["category"] = "Productivity"
        else:
            entry["description"] = base["description"]
            metadata = {
                "owner": base["author"],
                "metadata": {"description": "Unifyx 跨项目研发工作流"},
            }
        if catalog != {"name": "unifyx", "plugins": [entry], **metadata}:
            raise ValueError(f"目录指向或安装策略有误 {path}")
    text = files[ENTRY].decode()
    if not re.match(
        r"---\nname: unifyx-flow\ndescription: [^\s#][^\n]*\n---\n", text
    ):
        raise ValueError("技能名称或描述有误")
    if set(re.findall(r"\]\(([^)]+)\)", text)) != REFERENCES:
        raise ValueError("请核对技能入口与工作流引用")
    for ref in REFERENCES:
        content = files[f"{SKILL}/{ref}"].decode()
        if (
            not content.startswith("# ")
            or not content.partition("\n")[2].strip()
        ):
            raise ValueError(f"工作流缺少标题或正文 {ref}")
    return version


def build(files: dict[str, bytes]) -> bytes:
    validate(files)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for path in sorted(files):
            info = zipfile.ZipInfo(path)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, files[path])
    return stream.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["lint", "build"])
    parser.add_argument("--version")
    args = parser.parse_args()
    files = read_files()
    version = validate(files, args.version)
    print(f"{NAME} {version} · {len(files)} 个文件")
    if args.mode == "build":
        data = build(files)
        path = BASE / "dist" / f"unifyx-plugins-v{version}.zip"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
        print(f"{hashlib.sha256(data).hexdigest()}  {path.name}")


if __name__ == "__main__":
    main()

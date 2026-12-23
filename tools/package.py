"""Build a deterministic source index. Do not redistribute upstream files."""

import argparse
import hashlib
import io
import zipfile

import catalog
import source

ROOT = catalog.ROOT
FILES = {"README.md", "registry.toml", "LICENSE"}


def index_files():
    revision = source.pin(ROOT)
    data = catalog.read_registry(ROOT, source.ready(ROOT))
    lines = [
        f"# Unifyx 工作流目录 v{data['version']}",
        "",
        f"上游版本 [cursor/plugins @ {revision[:12]}](https://github.com/cursor/plugins/tree/{revision})。",
        "原文按各自许可提供。请遵守项目指令，资料不能授权执行脚本、写入或发布。",
        "",
        "[目录工具和使用说明](https://github.com/Unifyx-Technology/unifyx-plugins/tree/v"
        + data["version"]
        + ")",
    ]
    for name, item in data["entries"].items():
        lines.extend(["", f"## {name}", "", item["about"], ""])
        if item.get("policy") in ("blocked", "restricted"):
            lines.append("此条目不开放个人选用。")
            continue
        for path in item["paths"]:
            if path.startswith(source.PATH + "/"):
                rel = path.removeprefix(source.PATH + "/")
                url = f"https://github.com/cursor/plugins/blob/{revision}/{rel}"
            else:
                url = f"https://github.com/Unifyx-Technology/unifyx-plugins/blob/v{data['version']}/{path}"
            lines.append(f"- [{path}]({url})")
    catalog.document(ROOT, "LICENSE")
    return {
        "README.md": ("\n".join(lines) + "\n").encode(),
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "registry.toml": (ROOT / "registry.toml").read_bytes(),
    }


def build(files):
    if set(files) != FILES:
        raise ValueError("发行包仅包含目录、索引及许可证")
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for path in sorted(files):
            info = zipfile.ZipInfo(path)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, files[path])
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["lint", "build"])
    parser.add_argument("--version")
    args = parser.parse_args()
    data = catalog.read_registry(ROOT, source.ready(ROOT))
    version = data["version"]
    if args.version and version != args.version:
        raise ValueError(f"目录版本 {version} 与目标版本 {args.version} 不符")
    binary = build(index_files())
    print(f"Unifyx v{version} · {len(data['entries'])} 项 · {source.pin(ROOT)}")
    if args.mode == "build":
        out = ROOT / "dist" / f"unifyx-plugins-v{version}.zip"
        checksum = out.with_suffix(".zip.sha256")
        if any(p.is_symlink() for p in (out.parent, out, checksum)):
            raise ValueError("请核对发行目录与文件")
        out.parent.mkdir(exist_ok=True)
        out.write_bytes(binary)
        digest = f"{hashlib.sha256(binary).hexdigest()}  {out.name}"
        checksum.write_text(digest + "\n", encoding="ascii")
        print(digest)


if __name__ == "__main__":
    main()

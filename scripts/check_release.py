from __future__ import annotations

import hashlib
import re
import zipfile
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
PUBLIC = REPO / "public"
DIST = REPO / "dist"
VERSION = (REPO / "VERSION").read_text(encoding="utf-8").strip()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"发布检查失败：{message}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    required = [
        PUBLIC / "index.html",
        PUBLIC / "评审使用说明.txt",
        PUBLIC / "deliverables" / "prd-score-overview.docx",
        PUBLIC / "deliverables" / "ai-development-handoff.md",
    ]
    for path in required:
        require(path.is_file() and path.stat().st_size > 0, f"缺少或空文件：{path.name}")

    index = (PUBLIC / "index.html").read_text(encoding="utf-8")
    require('data-module="score"' in index, "统一原型缺少得分总览模块")
    require('data-module="batch"' in index, "统一原型缺少批量赋分模块")
    require('id="embedded-grade-frame"' in index, "统一原型缺少内嵌等次配置页面")
    require('id="embedded-grade-source"' in index, "统一原型缺少内嵌等次配置源")
    require('id="delivery-fab"' in index, "统一原型缺少交付产物入口")
    require("deliverables/prd-score-overview.docx" in index, "缺少产品需求文档链接")
    require("deliverables/ai-development-handoff.md" in index, "缺少研发交付说明链接")
    require("127.0.0.1" not in index, "原型仍包含本机地址")
    require("file:///" not in index, "原型仍包含本机绝对文件地址")

    handoff = (PUBLIC / "deliverables" / "ai-development-handoff.md").read_text(encoding="utf-8")
    prd = (REPO / "docs" / "prd-score-overview.md").read_text(encoding="utf-8")
    require(f"**交付版本：** {VERSION}" in handoff, "研发交付说明版本与 VERSION 不一致")
    require(f"**文档版本：** {VERSION}" in prd, "产品需求文档版本与 VERSION 不一致")
    require("| 版本 | 日期 | 变更内容 |" in prd, "产品需求文档缺少版本记录")
    require("| 版本 | 日期 | 更新内容 | 影响范围 |" in handoff, "研发说明缺少版本记录")

    docx = PUBLIC / "deliverables" / "prd-score-overview.docx"
    with zipfile.ZipFile(docx) as archive:
        require("[Content_Types].xml" in archive.namelist(), "产品需求 DOCX 结构无效")

    DIST.mkdir(parents=True, exist_ok=True)
    package = DIST / "performance-center-1.0-review.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(PUBLIC.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(PUBLIC).as_posix())

    manifest = DIST / "manifest.txt"
    manifest.write_text(
        "\n".join(
            [
                f"version={VERSION}",
                f"package={package.name}",
                f"sha256={sha256(package)}",
                f"files={sum(1 for p in PUBLIC.rglob('*') if p.is_file())}",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(manifest.read_text(encoding="utf-8").strip())


if __name__ == "__main__":
    main()

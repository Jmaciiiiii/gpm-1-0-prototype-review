from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
ASSET_ROOT = REPO.parent
SOURCE = ASSET_ROOT / "绩效中心1.0统一原型"
PRD_SOURCE = ASSET_ROOT / "需求文档" / "绩效中心1.0_季度年度得分总览_产品需求文档.md"
PUBLIC = REPO / "public"
DOCS = REPO / "docs"

REQUIRED_FILES = [
    SOURCE / "index.html",
    SOURCE / "评审使用说明.txt",
    SOURCE / "deliverables" / "prd-score-overview.docx",
    SOURCE / "deliverables" / "ai-development-handoff.md",
    PRD_SOURCE,
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    missing = [str(path) for path in REQUIRED_FILES if not path.is_file()]
    if missing:
        raise SystemExit("缺少发布源文件：\n" + "\n".join(missing))

    public_deliverables = PUBLIC / "deliverables"
    public_deliverables.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)

    shutil.copy2(SOURCE / "index.html", PUBLIC / "index.html")
    shutil.copy2(SOURCE / "评审使用说明.txt", PUBLIC / "评审使用说明.txt")
    for source_file in (SOURCE / "deliverables").iterdir():
        if source_file.is_file():
            shutil.copy2(source_file, public_deliverables / source_file.name)
    shutil.copy2(PRD_SOURCE, DOCS / "prd-score-overview.md")
    shutil.copy2(
        SOURCE / "deliverables" / "ai-development-handoff.md",
        DOCS / "ai-development-handoff.md",
    )

    version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
    build_info = {
        "version": version,
        "builtAt": datetime.now(timezone.utc).isoformat(),
        "files": {},
    }
    for path in sorted(PUBLIC.rglob("*")):
        if path.is_file():
            build_info["files"][path.relative_to(PUBLIC).as_posix()] = digest(path)
    (PUBLIC / "BUILD_INFO.json").write_text(
        json.dumps(build_info, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"同步完成：{PUBLIC}")


if __name__ == "__main__":
    main()

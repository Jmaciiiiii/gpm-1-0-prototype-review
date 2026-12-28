from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
GITHUB_REPO = "Jmaciiiiii/gpm-1-0-prototype-review"


def git(*args: str, binary: bool = False):
    result = subprocess.run(
        ["git", *args],
        cwd=REPO,
        check=True,
        capture_output=True,
        text=not binary,
    )
    return result.stdout


def gh(endpoint: str, method: str = "GET", payload: dict | None = None):
    command = ["gh", "api", endpoint, "--method", method]
    input_text = None
    if payload is not None:
        command.extend(["--input", "-"])
        input_text = json.dumps(payload, ensure_ascii=True)
    result = subprocess.run(
        command,
        cwd=REPO,
        input=input_text,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return json.loads(result.stdout) if result.stdout.strip() else {}


def main() -> None:
    status = git("status", "--porcelain").strip()
    if status:
        raise SystemExit("工作区存在未提交内容。先提交，再运行 GitHub API 发布。")

    local_head = git("rev-parse", "HEAD").strip()
    try:
        remote_head = gh(
            f"repos/{GITHUB_REPO}/git/ref/heads/main",
            "GET",
        )["object"]["sha"]
    except RuntimeError as error:
        text = str(error).lower()
        if (
            "not found" not in text
            and "does not exist" not in text
            and "404" not in text
            and "empty" not in text
        ):
            raise
        bootstrap = gh(
            f"repos/{GITHUB_REPO}/contents/bootstrap.txt",
            "PUT",
            {
                "message": "chore: initialize prototype review repository",
                "content": base64.b64encode(b"bootstrap\n").decode("ascii"),
                "branch": "main",
            },
        )
        remote_head = bootstrap["commit"]["sha"]

    entries = git("ls-tree", "-r", "-z", "HEAD", binary=True).split(b"\0")
    tree_entries = []
    uploaded = 0
    for entry in entries:
        if not entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        mode, kind, _ = meta.decode().split()
        if kind != "blob":
            continue
        path = raw_path.decode("utf-8")
        content = (REPO / path).read_bytes()
        response = gh(
            f"repos/{GITHUB_REPO}/git/blobs",
            "POST",
            {
                "content": base64.b64encode(content).decode("ascii"),
                "encoding": "base64",
            },
        )
        tree_entries.append(
            {
                "path": path,
                "mode": "100755" if mode == "100755" else "100644",
                "type": "blob",
                "sha": response["sha"],
            }
        )
        uploaded += 1

    tree = gh(
        f"repos/{GITHUB_REPO}/git/trees",
        "POST",
        {"tree": tree_entries},
    )

    metadata = git(
        "show",
        "-s",
        "--format=%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI%x00%B",
        "HEAD",
    ).split("\0")
    author_name, author_email, author_date = metadata[0:3]
    committer_name, committer_email, committer_date = metadata[3:6]
    message = metadata[6].rstrip("\n")

    commit = gh(
        f"repos/{GITHUB_REPO}/git/commits",
        "POST",
        {
            "message": message,
            "tree": tree["sha"],
            "parents": [remote_head],
            "author": {
                "name": author_name,
                "email": author_email,
                "date": author_date,
            },
            "committer": {
                "name": committer_name,
                "email": committer_email,
                "date": committer_date,
            },
        },
    )

    gh(
        f"repos/{GITHUB_REPO}/git/refs/heads/main",
        "PATCH",
        {"sha": commit["sha"], "force": False},
    )
    print(
        json.dumps(
            {
                "uploadedBlobs": uploaded,
                "tree": tree["sha"],
                "localCommit": local_head,
                "remoteCommit": commit["sha"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

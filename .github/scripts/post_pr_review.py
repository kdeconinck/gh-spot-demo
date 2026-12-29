#!/usr/bin/env python3
"""Post rSpot JSON findings as inline GitHub PR review comments."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
MARKER_RE = re.compile(r"<!-- rspot:([^>]+) -->")

SEVERITY_LABELS = {
    "error": "ERROR",
    "warning": "WARNING",
    "info": "INFO",
}


def gh_api_json(endpoint: str, *, method: str = "GET", payload: dict | None = None, paginate: bool = False):
    cmd = ["gh", "api", "-X", method]
    if paginate:
        cmd.extend(["--paginate", "--slurp"])
    cmd.append(endpoint)
    input_data = None
    if payload is not None:
        cmd.extend(["--input", "-"])
        input_data = json.dumps(payload)
    result = subprocess.run(cmd, input=input_data, text=True, capture_output=True, check=True)
    return json.loads(result.stdout) if result.stdout.strip() else None


def parse_diff_lines(patch: str) -> set[int]:
    lines: set[int] = set()
    right_line = 0
    for raw in patch.splitlines():
        match = HUNK_RE.match(raw)
        if match:
            right_line = int(match.group(1))
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            lines.add(right_line)
            right_line += 1
        elif raw.startswith(" "):
            lines.add(right_line)
            right_line += 1
    return lines


def load_pr_diff_lines(repo: str, pr_number: str) -> dict[str, set[int]]:
    pages = gh_api_json(f"repos/{repo}/pulls/{pr_number}/files", paginate=True) or []
    diff_lines: dict[str, set[int]] = {}
    for page in pages:
        for entry in page:
            patch = entry.get("patch")
            if patch:
                diff_lines[entry["filename"]] = parse_diff_lines(patch)
    return diff_lines


def load_existing_markers(repo: str, pr_number: str) -> set[str]:
    pages = gh_api_json(f"repos/{repo}/pulls/{pr_number}/comments", paginate=True) or []
    markers: set[str] = set()
    for page in pages:
        for comment in page:
            body = comment.get("body") or ""
            markers.update(MARKER_RE.findall(body))
    return markers


def format_comment_body(diag: dict, marker_key: str) -> str:
    severity = SEVERITY_LABELS.get(diag.get("severity", ""), str(diag.get("severity", "")).upper())
    rule_id = diag["ruleId"]
    message = diag["message"]
    parts = [f"**[{severity}] `{rule_id}`** — {message}"]
    why = diag.get("why")
    if why:
        parts.append(f"\n\n> {why}")
    parts.append(f"\n\n<!-- rspot:{marker_key} -->")
    return "".join(parts)


def build_review_payload(
    report: dict,
    diff_lines: dict[str, set[int]],
    existing_markers: set[str],
    head_sha: str,
) -> dict | None:
    diagnostics = report.get("diagnostics", [])
    if not diagnostics:
        return None

    comments = []
    outside = []
    for diag in diagnostics:
        path = diag.get("path")
        line = diag.get("startLine")
        rule_id = diag["ruleId"]
        if path and line is not None and line in diff_lines.get(path, set()):
            marker_key = f"{rule_id}@{path}:{line}"
            if marker_key in existing_markers:
                continue
            comments.append(
                {
                    "path": path,
                    "line": line,
                    "side": "RIGHT",
                    "body": format_comment_body(diag, marker_key),
                }
            )
        else:
            severity = SEVERITY_LABELS.get(diag.get("severity", ""), str(diag.get("severity", "")).upper())
            location = f"`{path}:{line}`" if path and line is not None else "repository"
            outside.append(f"- **[{severity}] `{rule_id}`** at {location} — {diag['message']}")

    if not comments:
        print("No new inline review comments to post.")
        return None

    summary = report.get("summary", {})
    header = (
        f"rSpot analyzed **{summary.get('files', 0)}** file(s): "
        f"**{summary.get('errors', 0)}** error(s), "
        f"**{summary.get('warnings', 0)}** warning(s), "
        f"**{summary.get('info', 0)}** info."
    )
    body_lines = [header]
    if outside:
        body_lines.append("")
        body_lines.append("Findings outside the PR diff:")
        body_lines.extend(outside)

    return {
        "commit_id": head_sha,
        "event": "COMMENT",
        "body": "\n".join(body_lines),
        "comments": comments,
    }


def main() -> int:
    findings_path = Path(os.environ.get("FINDINGS_PATH", "findings.json"))
    if not findings_path.is_file() or findings_path.stat().st_size == 0:
        print(f"No findings report at {findings_path}; skipping review comments.")
        return 0

    report = json.loads(findings_path.read_text(encoding="utf-8"))
    repo = os.environ["GITHUB_REPOSITORY"]
    pr_number = os.environ["PR_NUMBER"]
    head_sha = os.environ["HEAD_SHA"]

    diff_lines = load_pr_diff_lines(repo, pr_number)
    existing_markers = load_existing_markers(repo, pr_number)
    payload = build_review_payload(report, diff_lines, existing_markers, head_sha)
    if payload is None:
        return 0

    gh_api_json(f"repos/{repo}/pulls/{pr_number}/reviews", method="POST", payload=payload)
    print(f"Posted {len(payload['comments'])} inline PR review comment(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

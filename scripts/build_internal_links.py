#!/usr/bin/env python3
"""Add a limited number of contextual internal links from the curated keyword library."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
POSTS = ROOT / "content" / "posts"
LIBRARY = ROOT / "data" / "keyword_library.yaml"
DEFAULT_REPORT = ROOT / "internal-link-report.csv"

FRONT_MATTER = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n(.*)\Z", re.DOTALL)
PROTECTED_PATTERNS = (
    re.compile(r"(?ms)^```.*?^```"),
    re.compile(r"(?s)<script\b.*?</script>"),
    re.compile(r"(?m)^#{1,6}\s+.*$"),
    re.compile(r"(?s)\*\*.*?\*\*|__.*?__|(?<!\*)\*[^*\r\n]+\*(?!\*)"),
    re.compile(r"!?\[[^\]]*\]\([^)]+\)"),
    re.compile(r"\[[^\]]+\]\[[^\]]*\]"),
    re.compile(r"`[^`\r\n]+`"),
    re.compile(r"<[^>]+>"),
)


def parse_post(path: Path) -> tuple[str, str, str]:
    raw = path.read_text(encoding="utf-8")
    match = FRONT_MATTER.match(raw)
    if not match:
        raise ValueError(f"{path}: missing front matter")
    front = match.group(1)
    body = match.group(2)
    title_match = re.search(r'(?m)^title:\s*["\']?(.*?)["\']?\s*$', front)
    title = title_match.group(1) if title_match else path.stem
    return front, title, body


def masked_body(body: str) -> str:
    chars = list(body)
    for pattern in PROTECTED_PATTERNS:
        for match in pattern.finditer("".join(chars)):
            for index in range(match.start(), match.end()):
                chars[index] = "\0"
    return "".join(chars)


def phrase_pattern(phrase: str) -> re.Pattern[str]:
    words = [re.escape(word) for word in phrase.split()]
    return re.compile(
        r"(?i)(?<![a-z0-9-])" + r"\s+".join(words) + r"(?![a-z0-9-])"
    )


def load_clusters(path: Path) -> list[dict]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    clusters = data.get("clusters", [])
    clusters.sort(key=lambda item: int(item.get("priority", 0)), reverse=True)
    return clusters


def count_existing_targets(clusters: list[dict]) -> dict[str, int]:
    targets = {str(cluster["target"]) for cluster in clusters}
    counts = {target: 0 for target in targets}
    for path in POSTS.glob("*.md"):
        if path.name.startswith("_"):
            continue
        _, _, body = parse_post(path)
        for target in targets:
            counts[target] += body.count(target)
    return counts


def add_links_to_post(
    body: str,
    slug: str,
    clusters: list[dict],
    max_links: int,
    target_counts: dict[str, int],
) -> tuple[str, list[dict]]:
    added: list[dict] = []
    used_targets: set[str] = set()
    managed_targets = {str(cluster["target"]) for cluster in clusters}
    if any(target in body for target in managed_targets):
        return body, added

    for cluster in clusters:
        if len(added) >= max_links:
            break
        target = str(cluster["target"])
        target_limit = int(cluster.get("max_links", 1000))
        if target_counts.get(target, 0) >= target_limit:
            continue
        if target in used_targets or target in body:
            continue
        if target.rstrip("/").endswith(f"/{slug}"):
            continue

        keywords = sorted(cluster.get("keywords", []), key=lambda value: len(value), reverse=True)
        masked = masked_body(body)
        for keyword in keywords:
            match = phrase_pattern(str(keyword)).search(masked)
            if not match:
                continue
            anchor = body[match.start() : match.end()]
            body = f"{body[:match.start()]}[{anchor}]({target}){body[match.end():]}"
            used_targets.add(target)
            target_counts[target] = target_counts.get(target, 0) + 1
            added.append(
                {
                    "anchor": anchor,
                    "target": target,
                    "cluster": cluster["id"],
                    "intent": cluster.get("intent", ""),
                }
            )
            break

    return body, added


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write modified posts")
    parser.add_argument("--max-links", type=int, default=3)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    clusters = load_clusters(LIBRARY)
    all_rows: list[dict] = []
    changed_posts = 0
    processed_posts = 0
    target_counts = count_existing_targets(clusters)

    for path in sorted(POSTS.glob("*.md")):
        if path.name.startswith("_"):
            continue
        processed_posts += 1
        front, title, body = parse_post(path)
        new_body, added = add_links_to_post(
            body, path.stem, clusters, args.max_links, target_counts
        )
        if not added:
            continue
        changed_posts += 1
        for link in added:
            all_rows.append(
                {
                    "file": path.name,
                    "title": title,
                    **link,
                }
            )
        if args.apply:
            path.write_text(
                f"---\n{front}\n---\n{new_body}",
                encoding="utf-8",
                newline="\n",
            )

    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["file", "title", "anchor", "target", "cluster", "intent"],
        )
        writer.writeheader()
        writer.writerows(all_rows)

    mode = "APPLIED" if args.apply else "DRY RUN"
    print(
        f"{mode}: posts={processed_posts} changed_posts={changed_posts} "
        f"links={len(all_rows)} report={args.report}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

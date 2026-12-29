#!/usr/bin/env python3
"""Remove legacy Alibaba promotional sections and one retired product URL."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
POSTS = ROOT / "content" / "posts"
RETIRED_URL = (
    "https://www.alibaba.com/product-detail/"
    "Catholic-Rosary-Prayer-Beads-8-10mm_1601629510892.html"
)
PROMO_SECTION = re.compile(
    r"(?ms)\n*---[ \t]*\n+##\s+Shop Wholesale Rosary Beads\s*\n.*?(?=\n##\s+|\Z)"
)
RETIRED_LINK = re.compile(
    rf"\[([^\]]+)\]\({re.escape(RETIRED_URL)}(?:\s+\"[^\"]*\")?\)"
)
STORE_SELF_LINK = re.compile(
    r"\[https://mecrt\.en\.alibaba\.com/?\]"
    r"\(https://mecrt\.en\.alibaba\.com/?\)",
    re.IGNORECASE,
)
SENTENCE_BREAK = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9"“*(\[])')
ALIBABA = re.compile(r"alibaba", re.IGNORECASE)
SCRIPT_BLOCK = re.compile(r"(?is)<script\b[^>]*>.*?</script>")


def split_front_matter(text: str) -> tuple[str, str]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return "", text
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "".join(lines[: index + 1]), "".join(lines[index + 1 :])
    return "", text


def mask_script_blocks(text: str) -> tuple[str, list[str]]:
    scripts: list[str] = []

    def replace(match: re.Match[str]) -> str:
        scripts.append(match.group(0))
        return f"@@SAFE_SCRIPT_BLOCK_{len(scripts) - 1}@@"

    return SCRIPT_BLOCK.sub(replace, text), scripts


def remove_promo_sections(text: str) -> tuple[str, int]:
    front_matter, body = split_front_matter(text)
    body, count = PROMO_SECTION.subn("", body)
    return front_matter + body, count


def remove_retired_links(text: str) -> tuple[str, int]:
    front_matter, body = split_front_matter(text)
    removed = 0
    output: list[str] = []
    for line in body.splitlines():
        if RETIRED_URL not in line:
            output.append(line)
            continue

        stripped = line.strip()
        if stripped.startswith(("- ", "* ")) and "View Product on Alibaba" in stripped:
            removed += 1
            continue

        def delink(match: re.Match[str]) -> str:
            nonlocal removed
            removed += 1
            return match.group(1).replace("**", "")

        line = RETIRED_LINK.sub(delink, line)
        if RETIRED_URL in line:
            line = line.replace(RETIRED_URL, "")
            removed += 1
        output.append(line)
    return front_matter + "\n".join(output), removed


def remove_store_self_links(text: str) -> tuple[str, int]:
    front_matter, body = split_front_matter(text)
    body, count = STORE_SELF_LINK.subn("", body)
    return front_matter + body, count


def remove_alibaba_from_body(text: str) -> tuple[str, int, int]:
    front_matter, body = split_front_matter(text)
    if not front_matter:
        return text, 0, 0
    body, scripts = mask_script_blocks(body)
    output: list[str] = []
    removed = 0
    total_occurrences = 0

    for line in body.splitlines():
        occurrences = len(ALIBABA.findall(line))
        if not occurrences:
            output.append(line)
            continue
        total_occurrences += occurrences

        stripped = line.lstrip()
        is_list_item = bool(
            re.match(r"^(?:[-*+]\s+|\d+[.)]\s+)", stripped)
        )
        is_heading = stripped.startswith("#")
        if is_list_item or is_heading:
            removed += occurrences
            continue

        sentences = SENTENCE_BREAK.split(line)
        kept = [sentence for sentence in sentences if not ALIBABA.search(sentence)]
        removed += len(sentences) - len(kept)
        if kept:
            output.append(" ".join(sentence.strip() for sentence in kept))

    if removed == 0:
        return text, 0, 0
    cleaned_body = "\n".join(output)
    for index, script in enumerate(scripts):
        cleaned_body = cleaned_body.replace(
            f"@@SAFE_SCRIPT_BLOCK_{index}@@", script
        )
    cleaned_body = cleaned_body.rstrip() + "\n"
    return front_matter + cleaned_body, total_occurrences, removed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    section_files = 0
    sections_removed = 0
    link_files = 0
    links_removed = 0
    store_link_files = 0
    store_links_removed = 0
    alibaba_body_files = 0
    alibaba_mentions_removed = 0

    for path in sorted(POSTS.glob("*.md")):
        if path.name.startswith("_"):
            continue
        original = path.read_text(encoding="utf-8")

        # Pass 1: remove the complete promotional block.
        text, count = remove_promo_sections(original)
        if count:
            section_files += 1
            sections_removed += count
            text = text.rstrip() + "\n"

        # Pass 2: remove residual links to the explicitly retired product URL.
        text, count = remove_retired_links(text)
        if count:
            link_files += 1
            links_removed += count
            text = text.rstrip() + "\n"

        # Pass 3: remove the explicitly named Alibaba storefront self-link.
        text, count = remove_store_self_links(text)
        if count:
            store_link_files += 1
            store_links_removed += count

        # Pass 4: remove every remaining Alibaba mention/link from article body.
        text, changed, count = remove_alibaba_from_body(text)
        if changed:
            alibaba_body_files += 1
            alibaba_mentions_removed += count

        if args.apply and text != original:
            path.write_text(text, encoding="utf-8", newline="\n")

    mode = "APPLIED" if args.apply else "DRY RUN"
    print(
        f"{mode}: section_files={section_files} sections={sections_removed} "
        f"link_files={link_files} residual_links={links_removed} "
        f"store_link_files={store_link_files} store_links={store_links_removed} "
        f"alibaba_body_files={alibaba_body_files} "
        f"alibaba_mentions={alibaba_mentions_removed}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

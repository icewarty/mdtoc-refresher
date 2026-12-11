#!/usr/bin/env python3
'''Refresh a Markdown table of contents between marker comments.'''

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

DEFAULT_START = '<!-- TOC -->'
DEFAULT_END = '<!-- /TOC -->'
HEADING_RE = re.compile(r'^(#{1,6})\s+(.+?)\s*#*\s*$')
FENCE_RE = re.compile(r'^\s*(```|~~~)')
PUNCT_RE = re.compile(r'[^\w\s-]', re.UNICODE)
SPACE_RE = re.compile(r'[\s_]+')
DASH_RE = re.compile(r'-{2,}')


@dataclass(frozen=True)
class Heading:
    level: int
    title: str
    anchor: str


def slugify(text: str) -> str:
    value = text.strip().lower()
    value = PUNCT_RE.sub('', value)
    value = SPACE_RE.sub('-', value)
    value = DASH_RE.sub('-', value).strip('-')
    return value or 'section'


def iter_headings(lines: Sequence[str]) -> list[Heading]:
    headings: list[Heading] = []
    used: dict[str, int] = {}
    in_fence = False
    fence_marker = ''
    for raw in lines:
        line = raw.rstrip('\n')
        fence = FENCE_RE.match(line)
        if fence:
            marker = fence.group(1)
            if not in_fence:
                in_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_fence = False
                fence_marker = ''
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match is None:
            continue
        level = len(match.group(1))
        title = match.group(2).strip()
        base = slugify(title)
        count = used.get(base, 0)
        used[base] = count + 1
        anchor = base if count == 0 else f'{base}-{count}'
        headings.append(Heading(level, title, anchor))
    return headings


def build_toc(headings: Sequence[Heading]) -> str:
    if not headings:
        return ''
    min_level = min(item.level for item in headings)
    rows: list[str] = []
    for item in headings:
        depth = max(0, item.level - min_level)
        indent = '  ' * depth
        rows.append(f'{indent}- [{item.title}](#{item.anchor})')
    return '\n'.join(rows)


def replace_section(text: str, body: str, start: str, end: str) -> tuple[str, bool]:
    start_at = text.find(start)
    end_at = text.find(end)
    if start_at == -1 or end_at == -1 or end_at < start_at:
        raise ValueError('TOC markers are missing or out of order')
    prefix = text[: start_at + len(start)]
    suffix = text[end_at:]
    if body:
        updated = f'{prefix}\n{body}\n{suffix}'
    else:
        updated = f'{prefix}\n{suffix}'
    return updated, updated != text


def refresh_text(text: str, start: str = DEFAULT_START, end: str = DEFAULT_END) -> tuple[str, bool]:
    headings = iter_headings(text.splitlines(keepends=True))
    toc = build_toc(headings)
    return replace_section(text, toc, start, end)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog='mdtoc',
        description='Insert or refresh a Markdown table of contents between markers.',
    )
    parser.add_argument('path', type=Path, help='Markdown file to update')
    parser.add_argument(
        '--check',
        action='store_true',
        help='report a stale table of contents without writing the file',
    )
    parser.add_argument('--start-marker', default=DEFAULT_START)
    parser.add_argument('--end-marker', default=DEFAULT_END)
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> int:
    try:
        original = args.path.read_text(encoding='utf-8')
    except OSError as exc:
        print(f'mdtoc: cannot read {args.path}: {exc}', file=sys.stderr)
        return 2
    try:
        updated, changed = refresh_text(original, args.start_marker, args.end_marker)
    except ValueError as exc:
        print(f'mdtoc: {exc}', file=sys.stderr)
        return 2
    if not changed:
        print(f'{args.path}: table of contents is current')
        return 0
    if args.check:
        print(f'{args.path}: table of contents is stale')
        return 1
    try:
        args.path.write_text(updated, encoding='utf-8')
    except OSError as exc:
        print(f'mdtoc: cannot write {args.path}: {exc}', file=sys.stderr)
        return 2
    print(f'{args.path}: table of contents updated')
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return run(parse_args(argv))


if __name__ == '__main__':
    raise SystemExit(main())

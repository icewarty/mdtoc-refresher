#!/usr/bin/env python3
'''Collect Markdown headings and build a table of contents.'''

from __future__ import annotations

import re
from dataclasses import dataclass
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

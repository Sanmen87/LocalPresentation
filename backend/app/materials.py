"""Lossless source storage and auditable, context-bounded lecture excerpts."""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import re

HEADING = re.compile(r"^[ \t]*(?:#{1,4}[ \t]*)?(?:Слайд|Slide)[ \t]+(\d{1,3})[.:)\-–—][ \t]*([^\r\n]*)", re.IGNORECASE | re.MULTILINE)


def estimate_tokens(value):
    """A conservative display/planning estimate, not the model's tokenizer."""
    return math.ceil(len(value.encode("utf-8")) / 3)


def input_tokens(messages):
    return estimate_tokens(json.dumps(messages, ensure_ascii=False)) + 512


def context_settings(settings, provider, brief):
    default = settings.lmstudio_context_length if provider == "lmstudio" else settings.ollama_context_length
    return brief.context_tokens or default, settings.lmstudio_max_tokens if provider == "lmstudio" else 4096


class SourceMaterial:
    def __init__(self, brief, total=None):
        self.total = total or brief.slide_count
        if brief.source_text:
            self.text = (brief.topic + "\n\n" if len(brief.topic) > 2000 else "") + brief.source_text
        else:
            self.text = brief.topic if len(brief.topic) > 2000 else ""
        self.headings = list(HEADING.finditer(self.text))
        self.aligned = len(self.headings) == self.total and [int(m[1]) for m in self.headings] == list(range(1, self.total + 1))
        if self.aligned:
            self.boundaries = [0] + [m.start() for m in self.headings[1:]] + [len(self.text)]
        else:
            # Partition all characters, preferring paragraph/line boundaries.
            candidates = [0] + [m.end() for m in re.finditer(r"\r?\n", self.text)] + [len(self.text)]
            if len(candidates) < self.total + 1:
                candidates = [0] + [m.end() for m in re.finditer(r"[.!?。]\s+|\s+", self.text)] + [len(self.text)]
            self.boundaries = [0]
            for index in range(1, self.total):
                ideal = len(self.text) * index // self.total
                at = bisect.bisect_left(candidates, ideal)
                nearby = candidates[max(0, at - 1):at + 1]
                position = min(nearby, key=lambda x: abs(x - ideal)) if nearby else ideal
                self.boundaries.append(max(self.boundaries[-1], position))
            self.boundaries.append(len(self.text))

    def excerpt(self, offset, count, whole=False):
        start, end = (0, len(self.text)) if whole else (self.boundaries[offset], self.boundaries[offset + count])
        inside = [i for i, match in enumerate(self.headings) if start <= match.start() < end]
        chosen = sorted({0, len(self.headings) - 1, *(i for at in inside for i in range(max(0, at - 1), min(len(self.headings), at + 2)))}) if self.headings else []
        if len(chosen) > 16:
            chosen = [chosen[round(i * (len(chosen) - 1) / 15)] for i in range(16)]
        return {"source_excerpt": self.text[start:end], "source_range": [start, end], "source_total_characters": len(self.text),
                "source_mode": "whole" if whole else "slide_sections" if self.aligned else "parts",
                "source_heading_count": len(self.headings), "source_headings": [{"number": int(self.headings[i][1]), "title": self.headings[i][2][:120]} for i in chosen]}

    def metadata(self):
        return {"characters": len(self.text), "sha256": hashlib.sha256(self.text.encode()).hexdigest(),
                "heading_count": len(self.headings), "aligned_slides": self.aligned, "batches": []}

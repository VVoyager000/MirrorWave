from __future__ import annotations

import math
import re
from dataclasses import dataclass

import jieba

SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?；;…])")
ATOMIC_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/+\-%$]*|[\u4e00-\u9fff]+|[^\s\u4e00-\u9fffA-Za-z0-9]+")
TRAILING_PUNCT = set("，,。！？!?；;：:、）】》」』”’")
LEADING_PUNCT = set("（【《「『“‘")


@dataclass(frozen=True)
class SubtitleCue:
    index: int
    start_ms: int
    end_ms: int
    text: str


def display_len(text: str) -> float:
    total = 0.0
    for ch in text:
        if ord(ch) < 128:
            total += 0.55
        else:
            total += 1.0
    return total


def tokenize_atomic(text: str) -> list[str]:
    """中文 jieba 分词 + 英文/数字整体原子锁死，杜绝跨行劈词。"""
    tokens: list[str] = []
    for chunk in ATOMIC_TOKEN_RE.findall(text.strip()):
        if re.fullmatch(r"[\u4e00-\u9fff]+", chunk):
            for w in jieba.lcut(chunk, HMM=True):
                if w:
                    tokens.append(w)
        else:
            tokens.append(chunk)
    # 标点粘连，避免行首孤立标点
    merged: list[str] = []
    for tok in tokens:
        if merged and all(ch in TRAILING_PUNCT for ch in tok):
            merged[-1] += tok
        elif merged and all(ch in LEADING_PUNCT for ch in merged[-1]):
            merged[-1] += tok
        else:
            merged.append(tok)
    return merged


def _join_tokens(tokens: list[str]) -> str:
    out: list[str] = []
    for tok in tokens:
        if out and re.search(r"[A-Za-z0-9]$", out[-1]) and re.match(r"^[A-Za-z0-9]", tok):
            out.append(" " + tok)
        else:
            out.append(tok)
    return "".join(out).strip()


def segment_chinese_text(text: str, *, max_chars: int = 16, min_chars: int = 6) -> list[str]:
    """基于 DP 动态规划的最优语义断句器：100% 在词边界切分，绝不硬劈语义词。"""
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return []
    raw_sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(cleaned) if s.strip()]
    lines: list[str] = []

    for sent in raw_sentences:
        if display_len(sent) <= max_chars:
            lines.append(sent)
            continue
        tokens = tokenize_atomic(sent)
        n = len(tokens)
        if n <= 1:
            lines.append(sent)
            continue

        dp = [math.inf] * (n + 1)
        prev = [-1] * (n + 1)
        dp[0] = 0.0
        target = max_chars * 0.78

        for i in range(n):
            if dp[i] == math.inf:
                continue
            for j in range(i + 1, n + 1):
                seg = _join_tokens(tokens[i:j])
                w = display_len(seg)
                if w > max_chars + 1.5 and j > i + 1:
                    break
                penalty = (w - target) ** 2
                if j < n and w < min_chars:
                    penalty += 36.0
                if seg.endswith(("，", ",", "、", "：", ":")):
                    penalty -= 6.0
                cost = dp[i] + max(0.1, penalty)
                if cost < dp[j]:
                    dp[j] = cost
                    prev[j] = i

        seg_lines: list[str] = []
        cur = n
        while cur > 0:
            p = prev[cur]
            if p < 0:
                p = cur - 1
            seg_lines.append(_join_tokens(tokens[p:cur]))
            cur = p
        seg_lines.reverse()
        lines.extend(s for s in seg_lines if s)
    return lines


def format_srt_time(ms: int) -> str:
    ms = max(0, int(ms))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, milli = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{milli:03d}"


def format_srt(cues: list[SubtitleCue]) -> str:
    blocks: list[str] = []
    for idx, c in enumerate(cues, start=1):
        blocks.append(f"{idx}\n{format_srt_time(c.start_ms)} --> {format_srt_time(c.end_ms)}\n{c.text}\n")
    return "\n".join(blocks)


def parse_srt_texts(srt_text: str) -> list[str]:
    lines: list[str] = []
    for block in re.split(r"\r?\n\r?\n+", srt_text.strip()):
        parts = [p.strip() for p in block.splitlines() if p.strip()]
        if len(parts) >= 3 and "-->" in parts[1]:
            lines.append(" ".join(parts[2:]))
    return lines


def audit_srt_split_words(srt_text: str) -> list[dict[str, str]]:
    """审计 SRT 相邻行交界处是否存在被硬劈开的中文词语。"""
    lines = parse_srt_texts(srt_text)
    splits: list[dict[str, str]] = []
    for i in range(len(lines) - 1):
        a = lines[i].rstrip()
        b = lines[i + 1].lstrip()
        if not a or not b:
            continue
        if a[-1] in TRAILING_PUNCT or b[0] in TRAILING_PUNCT or b[0] in LEADING_PUNCT:
            continue
        tail = re.findall(r"[\u4e00-\u9fff]{1,3}$", a)
        head = re.findall(r"^[\u4e00-\u9fff]{1,3}", b)
        if not tail or not head:
            continue
        joined = tail[0] + head[0]
        words = jieba.lcut(joined, HMM=False)
        pos = 0
        boundary = len(tail[0])
        for w in words:
            start, end = pos, pos + len(w)
            if start < boundary < end and len(w) >= 2:
                splits.append(
                    {
                        "line_index": str(i + 1),
                        "prev_line": a,
                        "next_line": b,
                        "split_word": w,
                    }
                )
                break
            pos = end
    return splits

"""AI document summary and Q&A.

This module has TWO modes:

1. Demo mode (default, works offline, no API key, no internet).
   - Summaries use a simple word-frequency sentence ranker.
   - Q&A returns the passages most relevant to your question.
   This is great for portfolios and demos because it always runs.

2. Real API mode (optional).
   - Set the environment variable AI_API_KEY (and optionally AI_API_BASE
     and AI_MODEL) to route requests to any OpenAI-compatible chat API.
   - The network call lives in `_call_chat_api` below. It is the ONLY
     place you need to touch to plug in a real provider.

The app automatically uses real API mode when AI_API_KEY is set, and falls
back to demo mode if the key is missing or the call fails.
"""

from __future__ import annotations

import os
import re
from collections import Counter

# Words too common to be useful when ranking sentences.
_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "of", "to", "in",
    "on", "for", "with", "as", "by", "at", "from", "is", "are", "was", "were",
    "be", "been", "this", "that", "these", "those", "it", "its", "we", "you",
    "they", "he", "she", "i", "our", "your", "their", "will", "can", "has",
    "have", "had", "not", "no", "do", "does", "did", "so", "than", "too",
}


# --------------------------------------------------------------------------- #
# Public helpers
# --------------------------------------------------------------------------- #
def is_api_configured() -> bool:
    """True when an API key is present in the environment."""
    return bool(os.getenv("AI_API_KEY"))


def current_mode() -> str:
    return "Real API" if is_api_configured() else "Demo (offline)"


def summarize(text: str, max_sentences: int = 5) -> str:
    """Return a short summary of `text`."""
    text = (text or "").strip()
    if not text:
        return "No text was found to summarize."

    if is_api_configured():
        prompt = (
            "Summarize the following document in clear, concise bullet "
            "points for a busy manager:\n\n" + text[:12000]
        )
        result = _try_real_api(prompt)
        if result:
            return result

    return _offline_summary(text, max_sentences)


def answer_question(text: str, question: str, df=None) -> str:
    """Answer `question` using the document `text` and, when available, the
    actual table `df` (a pandas DataFrame).

    Passing `df` lets the offline mode answer structured questions about a
    spreadsheet directly and cleanly (columns, row count, missing values)
    instead of dumping raw table text.
    """
    text = (text or "").strip()
    question = (question or "").strip()
    has_table = df is not None and getattr(df, "empty", True) is False
    if not text and not has_table:
        return "Upload and select a document first."
    if not question:
        return "Type a question to get started."

    if is_api_configured():
        prompt = (
            "Answer the question using ONLY the document below. If the "
            "answer is not in the document, say so.\n\n"
            f"Document:\n{text[:12000]}\n\nQuestion: {question}"
        )
        result = _try_real_api(prompt)
        if result:
            return result

    return _offline_answer(text, question, df if has_table else None)


# --------------------------------------------------------------------------- #
# Demo mode (offline) implementations
# --------------------------------------------------------------------------- #
def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    return [p.strip() for p in parts if len(p.strip()) > 0]


def _tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zA-Z']+", text.lower()) if w not in _STOPWORDS]


def _rank_sentences(text: str, n: int) -> list[str]:
    """Return the top `n` sentences in their original reading order.

    Sentences are scored by the average frequency of their (non-stopword)
    words, so the most representative sentences float to the top.
    """
    sentences = _split_sentences(text)
    if len(sentences) <= n:
        return sentences

    freq = Counter(_tokenize(text))
    if not freq:
        return sentences[:n]

    scored = []
    for idx, sentence in enumerate(sentences):
        words = _tokenize(sentence)
        if not words:
            continue
        score = sum(freq[w] for w in words) / len(words)
        scored.append((score, idx, sentence))

    top = sorted(scored, reverse=True)[:n]
    top.sort(key=lambda item: item[1])  # restore original reading order
    return [s for _, _, s in top]


def _bulleted(sentences: list[str]) -> str:
    cleaned = [s.lstrip("-*•\u2022 ").strip() for s in sentences]
    return "\n".join(f"- {s}" for s in cleaned if s)


def _offline_summary(text: str, max_sentences: int) -> str:
    sentences = _rank_sentences(text, max_sentences)
    return ("(Demo summary - set AI_API_KEY for a real model)\n\n"
            + _bulleted(sentences))


# Words that signal a "general" question about the whole document, mapped to
# the kind of answer we should build. Order matters (first match wins).
_GENERAL_INTENTS = [
    ("keypoints", ("key point", "key points", "main point", "main points",
                   "takeaway", "takeaways", "highlights", "bullet")),
    ("problems",  ("problem", "problems", "issue", "issues", "challenge",
                   "challenges", "solve", "solved", "fix", "fixed", "pain")),
    ("summary",   ("summarize", "summary", "what is this", "what's this",
                   "about", "overview", "tldr", "tl;dr", "gist",
                   "explain this", "tell me about", "what does this")),
]


def _detect_general_intent(question: str) -> str | None:
    q = question.lower()
    for intent, keywords in _GENERAL_INTENTS:
        if any(k in q for k in keywords):
            return intent
    return None


def _extract_key_points(text: str) -> str:
    """Prefer bullet lines already in the document; otherwise rank sentences."""
    bullets = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped[:1] in {"-", "*", "•"} and len(stripped) > 2:
            bullets.append(stripped.lstrip("-*• ").strip())
    if len(bullets) >= 2:
        return _bulleted(bullets[:6])
    return _bulleted(_rank_sentences(text, 5))


def _extract_problems(text: str) -> str | None:
    """Return sentences that talk about problems/solutions, if any."""
    cues = ("problem", "issue", "challenge", "solve", "solved", "fix",
            "fixed", "reduce", "reduced", "improve", "improved", "error",
            "errors", "manual", "bottleneck", "slow", "saved time")
    hits = [s for s in _split_sentences(text)
            if any(c in s.lower() for c in cues)]
    return _bulleted(hits[:4]) if hits else None


# --------------------------------------------------------------------------- #
# Table-aware answers (used when a DataFrame is available)
# --------------------------------------------------------------------------- #
def _column_names(df) -> list[str]:
    return [str(c).strip() for c in df.columns]


def _join_with_and(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def _is_columns_question(q: str) -> bool:
    return any(w in q for w in ("column", "columns", "fields", "field names",
                                "headers", "what are the headers"))


def _is_rowcount_question(q: str) -> bool:
    return any(w in q for w in ("how many rows", "row count", "number of rows",
                                "how many records", "how many entries",
                                "rows are there", "how many lines"))


def _is_missing_question(q: str) -> bool:
    return any(w in q for w in ("missing", "null", "nulls", "blank", "blanks",
                                "empty value", "na value", "incomplete"))


def _is_raw_question(q: str) -> bool:
    return any(w in q for w in ("raw", "show me the data", "show the data",
                                "show rows", "sample rows", "first rows",
                                "print the table", "raw content", "raw table",
                                "see the data", "show the table"))


def _answer_columns(df) -> str:
    cols = _column_names(df)
    n = len(cols)
    lead = f"This table has {n} column{'s' if n != 1 else ''}:"
    return lead + "\n" + "\n".join(f"- {c}" for c in cols)


def _answer_rowcount(df) -> str:
    n = len(df)
    return f"This table has {n:,} row{'s' if n != 1 else ''}."


def _answer_missing(df) -> str:
    missing = df.isna().sum()
    missing = missing[missing > 0]
    if missing.empty:
        return "No columns have missing values - the table looks complete."
    total = int(df.isna().sum().sum())
    head = (f"{len(missing)} column{'s' if len(missing) != 1 else ''} "
            f"have missing values ({total} cell{'s' if total != 1 else ''} total):")
    lines = [f"- {str(col).strip()}: {int(count)} missing"
             for col, count in missing.items()]
    return head + "\n" + "\n".join(lines)


def _answer_raw(df, n: int = 5) -> str:
    shown = min(n, len(df))
    preview = df.head(n).to_string(index=False)
    return f"First {shown} row{'s' if shown != 1 else ''} of the table:\n\n{preview}"


def _table_overview(df) -> str:
    rows, cols = df.shape
    names = _column_names(df)
    paragraph = (f"This is a table with {rows:,} rows and {cols} "
                 f"column{'s' if cols != 1 else ''}: {_join_with_and(names)}.")
    bullets = [f"{rows:,} rows x {cols} columns"]
    missing = df.isna().sum()
    missing = missing[missing > 0]
    if missing.empty:
        bullets.append("No missing values")
    else:
        bullets.append("Missing values in: "
                       + ", ".join(str(c).strip() for c in missing.index))
    return paragraph + "\n\n" + _bulleted(bullets)


def _answer_table_question(df, question: str) -> str:
    """Answer a question about a spreadsheet cleanly, never dumping raw text
    unless the user explicitly asks to see the raw content."""
    q = question.lower()
    if _is_raw_question(q):
        return "(Demo answer)\n\n" + _answer_raw(df)
    # Missing is checked before columns, so "which columns have missing
    # values?" is treated as a missing-values question, not a column list.
    if _is_missing_question(q):
        return "(Demo answer)\n\n" + _answer_missing(df)
    if _is_columns_question(q):
        return "(Demo answer)\n\n" + _answer_columns(df)
    if _is_rowcount_question(q):
        return "(Demo answer)\n\n" + _answer_rowcount(df)
    # Anything else about a table -> a clean overview (no raw dump).
    return "(Demo answer - table overview)\n\n" + _table_overview(df)


# --------------------------------------------------------------------------- #
# Document overview (paragraph + key bullets)
# --------------------------------------------------------------------------- #
def _document_overview(text: str) -> str:
    sentences = _split_sentences(text)
    paragraph = " ".join(sentences[:2]).strip()
    key = [s for s in _rank_sentences(text, 5)
           if s.strip() not in {x.strip() for x in sentences[:2]}][:4]
    if not key:
        key = _rank_sentences(text, 4)
    return paragraph + "\n\nKey points:\n" + _bulleted(key)


def _offline_answer(text: str, question: str, df=None) -> str:
    # 0) If we have the actual table, answer structured questions directly.
    if df is not None:
        return _answer_table_question(df, question)

    sentences = _split_sentences(text)
    q_words = set(_tokenize(question))

    # 1) General questions -> answer from the WHOLE document, never "not found".
    intent = _detect_general_intent(question)
    if intent == "keypoints":
        return "(Demo answer - key points)\n\n" + _extract_key_points(text)
    if intent == "problems":
        problems = _extract_problems(text)
        if problems:
            return "(Demo answer - problems addressed)\n\n" + problems
        return "(Demo answer)\n\n" + _document_overview(text)
    if intent == "summary":
        return "(Demo answer)\n\n" + _document_overview(text)

    if not q_words:
        return "(Demo answer)\n\nPlease ask a more specific question."

    # 2) Specific question -> find the most relevant passages by word overlap.
    scored = []
    for sentence in sentences:
        overlap = len(q_words & set(_tokenize(sentence)))
        if overlap:
            scored.append((overlap, sentence))

    if scored:
        scored.sort(key=lambda item: item[0], reverse=True)
        best = [s for _, s in scored[:3]]
        return "(Demo answer - most relevant passages)\n\n" + "\n\n".join(best)

    # 3) No keyword match -> still answer from the text with a short overview.
    return "(Demo answer - overview)\n\n" + _document_overview(text)


# --------------------------------------------------------------------------- #
# Real API mode (optional) - the single integration point
# --------------------------------------------------------------------------- #
def _try_real_api(prompt: str) -> str | None:
    """Call the real API, returning None on any problem so we can fall back."""
    try:
        return _call_chat_api(prompt)
    except Exception as exc:  # pragma: no cover - network path
        print(f"[ai] real API call failed, using demo mode: {exc}")
        return None


def _call_chat_api(prompt: str) -> str:
    """Send one chat message to an OpenAI-compatible endpoint.

    Replace nothing else in this file to switch providers - just set:
        AI_API_KEY   your secret key            (required)
        AI_API_BASE  base url of the API        (default: OpenAI)
        AI_MODEL     model name                 (default: gpt-4o-mini)
    """
    import json
    import urllib.request

    api_key = os.environ["AI_API_KEY"]
    base = os.getenv("AI_API_BASE", "https://api.openai.com/v1")
    model = os.getenv("AI_MODEL", "gpt-4o-mini")

    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a helpful business operations assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }).encode("utf-8")

    request = urllib.request.Request(
        f"{base}/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()

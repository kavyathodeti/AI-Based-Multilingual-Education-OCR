"""
Module 7 - AI Explanation & Summarization
--------------------------------------------
Turns extracted/translated educational text into:
  - A simple explanation (easy language, suitable for a college student)
  - A short summary
  - A list of important points

Two modes are supported:
  1. LLM mode (preferred): if an ANTHROPIC_API_KEY environment variable is
     set, the module calls the Claude API to generate a grounded
     explanation/summary/points from the given text.
  2. Offline fallback mode: if no API key is configured (or the API call
     fails for any reason, e.g. no internet), a lightweight, dependency-free
     extractive summarizer is used instead so the app never breaks.

The API key is NEVER hard-coded - it is read from the environment
(see .env / README) so the module can be safely shared/demoed.
"""

import os
import re
from collections import Counter

_client = None


def _get_client():
    """Lazily create an Anthropic client only if a key is configured."""
    global _client
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    if _client is None:
        try:
            import anthropic
            _client = anthropic.Anthropic(api_key=api_key)
        except Exception:
            return None
    return _client


class AIExplanationError(Exception):
    pass


# ---------------------------------------------------------------------------
# Offline fallback: simple, dependency-free extractive summarizer
# ---------------------------------------------------------------------------

_STOPWORDS = set("""
a an the and or but if while is are was were be been being to of in on at
for with as by from this that these those it its it's into over under
again further then once here there when where why how all any both each
few more most other some such no nor not only own same so than too very
can will just should now i you he she we they them his her their our your
""".split())


def _split_sentences(text):
    text = re.sub(r"\s+", " ", text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if len(s.strip()) > 0]


def _score_sentences(sentences):
    words = re.findall(r"[a-zA-Z]{3,}", " ".join(sentences).lower())
    freq = Counter(w for w in words if w not in _STOPWORDS)
    if not freq:
        return {i: 0 for i in range(len(sentences))}
    max_freq = max(freq.values())
    for w in freq:
        freq[w] /= max_freq

    scores = {}
    for i, sent in enumerate(sentences):
        sent_words = re.findall(r"[a-zA-Z]{3,}", sent.lower())
        score = sum(freq.get(w, 0) for w in sent_words)
        # Slightly favor earlier sentences (topic sentences) and penalize very long ones
        length_penalty = 1.0 if len(sent_words) <= 40 else 0.7
        scores[i] = (score / max(len(sent_words), 1)) * length_penalty
    return scores


def _offline_summary(text, num_summary_sentences=3, num_points=3):
    sentences = _split_sentences(text)
    if not sentences:
        raise AIExplanationError("No text available to summarize.")

    scores = _score_sentences(sentences)
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)

    top_summary_idx = sorted(i for i, _ in ranked[:num_summary_sentences])
    summary = " ".join(sentences[i] for i in top_summary_idx)

    remaining = [i for i, _ in ranked if i not in top_summary_idx]
    top_points_idx = sorted(remaining[:num_points]) if remaining else top_summary_idx[:num_points]
    points = [sentences[i] for i in top_points_idx] or sentences[:num_points]

    # A very simple "explanation": the summary rephrased as a short, plain
    # walkthrough of the top-scoring sentences in original order.
    explanation_sentences = sorted(set(top_summary_idx) | set(top_points_idx))
    explanation = " ".join(sentences[i] for i in explanation_sentences[:5])

    return {
        "explanation": explanation or summary,
        "summary": summary,
        "points": points,
    }


# ---------------------------------------------------------------------------
# LLM-backed mode
# ---------------------------------------------------------------------------

_PROMPT_TEMPLATE = """You are an educational assistant helping a college student understand \
study material that was extracted from a scanned document using OCR.

Using ONLY the information in the text below (do not add outside facts), produce:
1. A simple explanation of the content in easy, plain language suitable for a college student.
2. A short summary (2-4 sentences).
3. 3 to 6 important points as a bullet list.

Respond strictly in this exact format, with no extra commentary:

EXPLANATION:
<your explanation here>

SUMMARY:
<your summary here>

POINTS:
- <point 1>
- <point 2>
- <point 3>

TEXT:
\"\"\"
{text}
\"\"\"
"""


def _parse_llm_response(raw):
    explanation = ""
    summary = ""
    points = []

    exp_match = re.search(r"EXPLANATION:\s*(.*?)\s*SUMMARY:", raw, re.S)
    sum_match = re.search(r"SUMMARY:\s*(.*?)\s*POINTS:", raw, re.S)
    pts_match = re.search(r"POINTS:\s*(.*)", raw, re.S)

    if exp_match:
        explanation = exp_match.group(1).strip()
    if sum_match:
        summary = sum_match.group(1).strip()
    if pts_match:
        points = [
            re.sub(r"^[-*\d.\)\s]+", "", line).strip()
            for line in pts_match.group(1).strip().splitlines()
            if line.strip()
        ]

    if not (explanation and summary and points):
        raise AIExplanationError("Could not parse AI response into the expected format.")

    return {"explanation": explanation, "summary": summary, "points": points}


def _llm_summary(text):
    client = _get_client()
    if client is None:
        raise AIExplanationError("No AI API client configured.")

    prompt = _PROMPT_TEMPLATE.format(text=text[:12000])  # keep prompt to a safe size

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    raw_text = "".join(
        block.text for block in response.content if getattr(block, "type", "") == "text"
    )
    return _parse_llm_response(raw_text)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def generate_explanation(text):
    """
    Generate {explanation, summary, points} from educational text.

    Tries the Claude API first (if ANTHROPIC_API_KEY is set); falls back to
    a lightweight offline extractive summarizer if no key is configured or
    the API call fails, so the app keeps working without internet/keys.
    """
    if not text or not text.strip():
        raise AIExplanationError("No text available to explain or summarize.")

    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return _llm_summary(text)
        except Exception:
            # Fall through to offline mode rather than crashing the app
            pass

    return _offline_summary(text)

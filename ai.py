"""AI question generator (Anthropic Messages API). Falls back silently to the local bank on any failure."""
import json
import os
import random
import urllib.request

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")

LEVELS = {
    "easy": "one-step, direct application of a single formula or definition",
    "medium": "two or three steps, needs a small amount of reasoning",
    "hard": "multi-step, combines two ideas, includes plausible trap distractors",
}


class AIError(Exception):
    pass


def available():
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def _prompt(grade, topic, difficulty, n, mistakes):
    weak = ("\nThe student recently got these wrong; target the same skills with NEW numbers:\n- " + "\n- ".join(mistakes)) if mistakes else ""
    return (
        f"Write {n} multiple-choice questions for NCERT Class {grade} {topic.key}.\n"
        f"Chapter: {topic.title}. Key ideas: {topic.context}\n"
        f"Difficulty: {difficulty} ({LEVELS[difficulty]}).{weak}\n\n"
        "Rules: exactly 4 distinct options; exactly one correct; distractors must come from realistic mistakes; "
        "plain text maths (use unicode like x², √, ° or ^); hint must NOT reveal the answer; explanation is 1-2 sentences.\n"
        'Reply with ONLY a JSON array: [{"prompt":"...","options":["..","..","..",".."],"answer":0,"hint":"...","explanation":"..."}]'
    )


def generate(grade, topic, difficulty, n=5, mistakes=None, timeout=45):
    if not available():
        raise AIError("ANTHROPIC_API_KEY not set")
    body = json.dumps({"model": MODEL, "max_tokens": 2500, "messages": [
        {"role": "user", "content": _prompt(grade, topic, difficulty, n, mistakes or [])}]}).encode()
    req = urllib.request.Request(API_URL, body, {
        "content-type": "application/json", "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            text = "".join(b.get("text", "") for b in json.load(r)["content"])
        items = json.loads(text[text.index("["): text.rindex("]") + 1])
    except Exception as e:  # network, auth, parse...
        raise AIError(str(e))
    good = []
    for it in items:
        try:
            opts = [str(o) for o in it["options"]]
            ans = int(it["answer"])
            if len(opts) == 4 and len(set(opts)) == 4 and 0 <= ans < 4 and it["prompt"]:
                correct = opts[ans]
                random.shuffle(opts)
                good.append({"prompt": str(it["prompt"]), "options": opts, "answer": opts.index(correct),
                             "hint": str(it.get("hint", "Re-read the question carefully.")),
                             "explanation": str(it.get("explanation", "")), "source": "AI-generated"})
        except (KeyError, ValueError, TypeError):
            continue
    if not good:
        raise AIError("AI returned no valid questions")
    return good[:n]

"""Grounded project help with optional server-configured language providers."""
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def retrieve(question, context):
    keys = set(re.findall(r"[a-z]{3,}", question.lower()))
    topics = []
    for name in ("METHODOLOGY.md", "ENGINEERING.md", "DATA_DICTIONARY.md"):
        path = ROOT / "docs" / name
        if not path.is_file():
            continue
        for section in re.split(r"(?m)^## ", path.read_text(encoding="utf-8-sig")):
            if not section.strip():
                continue
            words = set(re.findall(r"[a-z]{3,}", section.lower()))
            headline = set(re.findall(r"[a-z]{3,}", section.splitlines()[0].lower()))
            score = len(keys & words) + 2 * len(keys & headline)
            if score:
                topics.append((score, name, section.strip()))
    selected = sorted(topics, reverse=True)[:2]
    return context + "".join(f"\n\nFrom {name}\n{section[:1300]}" for _, name, section in selected)


def answer(question, context, provider):
    evidence = retrieve(question, context)
    if provider == "Project help":
        return evidence, provider
    endpoint = os.getenv("KWALE_OLLAMA_BASE", "http://127.0.0.1:11434/v1")
    model = os.getenv("KWALE_OLLAMA_MODEL", "llama3.2")
    token = None
    if provider == "Cloud model":
        endpoint = os.getenv("KWALE_CLOUD_BASE", "")
        model = os.getenv("KWALE_CLOUD_MODEL", "")
        token = os.getenv("KWALE_CLOUD_KEY")
        if not (endpoint.startswith("https://") and model and token):
            return evidence, "Project help · cloud provider is unavailable"
    messages = [
        {"role": "system", "content": "You are the Kwale engineering project assistant. "
         "Use the supplied evidence, cite its project document names, and state uncertainty. "
         "Distinguish source measurements from hypothetical simulations.\n" + evidence},
        {"role": "user", "content": question[:2000]},
    ]
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(endpoint.rstrip("/") + "/chat/completions",
                      data=json.dumps({"model": model, "messages": messages,
                                       "stream": False}).encode(), headers=headers)
    try:
        with urlopen(request, timeout=20) as response:
            message = json.load(response)["choices"][0]["message"]["content"]
        if isinstance(message, str) and message.strip():
            return message, provider
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        pass
    return evidence, f"Project help · {provider} unavailable"


def providers():
    choices = ["Project help"]
    if os.getenv("KWALE_ENABLE_OLLAMA") == "1":
        choices.append("Ollama")
    if all(os.getenv(key) for key in ("KWALE_CLOUD_BASE", "KWALE_CLOUD_MODEL", "KWALE_CLOUD_KEY")):
        choices.append("Cloud model")
    return choices

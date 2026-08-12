import os
import json
import time
import urllib.request
import urllib.error

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "nvidia/nemotron-3-super-120b-a12b:free"
VISION_MODEL = "nvidia/nemotron-nano-12b-v2-vl:free"
RETRIES = 3


def _post(messages, model, temperature):
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    body = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }).encode("utf-8")

    last_error = None
    for attempt in range(RETRIES):
        try:
            req = urllib.request.Request(
                OPENROUTER_URL,
                data=body,
                headers={
                    "Authorization": "Bearer " + key,
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = resp.read().decode("utf-8")
            data = json.loads(raw)
            if "choices" not in data:
                raise RuntimeError("API error: " + raw[:300])
            return data["choices"][0]["message"]["content"].strip()
        except (urllib.error.HTTPError, urllib.error.URLError,
                json.JSONDecodeError, RuntimeError) as e:
            last_error = e
            if attempt < RETRIES - 1:
                time.sleep(2 * (attempt + 1))

    raise RuntimeError(f"LLM call failed after {RETRIES} tries: {last_error}")


def ask(prompt, system=None, temperature=0.2):
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return _post(messages, MODEL, temperature)


def ask_vision(prompt, image_urls, system=None, temperature=0.0):
    content = [{"type": "text", "text": prompt}]
    for url in image_urls:
        content.append({"type": "image_url", "image_url": {"url": url}})

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": content})
    return _post(messages, VISION_MODEL, temperature)

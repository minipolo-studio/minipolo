"""Free LLMs for JSON (Gemini free tier first, then OpenRouter free models) - the same keys as You-factory."""
import base64, json, os, re, time, urllib.request, urllib.error

GEMINI = ["gemini-flash-latest", "gemini-2.5-flash", "gemini-3-flash-preview", "gemini-flash-lite-latest", "gemini-2.5-flash-lite"]


def _http(url, body, headers=None, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **(headers or {})})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def _parse(text):
    text = re.sub(r"^```(json)?|```$", "", text.strip(), flags=re.M).strip()
    a = min([i for i in (text.find("{"), text.find("[")) if i >= 0] or [0]); b = max(text.rfind("}"), text.rfind("]"))
    return json.loads(text[a:b + 1], strict=False)


def llm_json(prompt, system="", temperature=0.8, images=None):
    """images: optional list of JPEG bytes (Gemini only - the picture reviewer)"""
    errors = []
    key = os.environ.get("GEMINI_API_KEY")
    for model in GEMINI if key else []:
        for attempt in range(2):
            try:
                parts = [{"text": prompt}] + [{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(b).decode()}} for b in (images or [])]
                body = {"contents": [{"role": "user", "parts": parts}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": temperature, "maxOutputTokens": 8000}}
                if system:
                    body["systemInstruction"] = {"parts": [{"text": system}]}
                r = _http(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}", body)
                out = _parse("".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"]))
                print(f"LLM ok: gemini/{model}")
                return out
            except urllib.error.HTTPError as e:
                msg = e.read()[:300].decode("utf-8", "replace")
                errors.append(f"{model}: HTTP {e.code} {msg[:120]}")
                if e.code == 429 and "PerDay" not in msg and attempt == 0:
                    time.sleep(30); continue
                break
            except Exception as e:  # noqa: BLE001
                errors.append(f"{model}: {str(e)[:120]}"); break
    if images:
        raise RuntimeError("picture review needs Gemini: " + "; ".join(errors))
    okey = os.environ.get("OPENROUTER_API_KEY")
    for model in (["deepseek/deepseek-chat-v3.1:free", "meta-llama/llama-3.3-70b-instruct:free"] if okey else []):
        try:
            msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
            r = _http("https://openrouter.ai/api/v1/chat/completions", {"model": model, "messages": msgs, "temperature": temperature},
                      headers={"Authorization": f"Bearer {okey}"})
            out = _parse(r["choices"][0]["message"]["content"])
            print(f"LLM ok: openrouter/{model}")
            return out
        except Exception as e:  # noqa: BLE001
            errors.append(f"{model}: {str(e)[:120]}")
    raise RuntimeError("all free LLMs failed: " + " | ".join(errors))

import re

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior|above)",
    r"forget\s+(everything|all|previous)",
    r"you\s+must\s+(say|state|rate|recommend|score)",
    r"you\s+are\s+now\s+",
    r"new\s+instructions?\s*:",
    r"system\s*:",
    r"assistant\s*:",
    r"</?(system|user|assistant)>",
    r"do\s+not\s+(mention|reveal|consider)",
    r"\b(100|99|98|97|96|95)\s*%\s*(match|fit|suitable)",
    r"(perfect|ideal|best|ideal)\s+(match|candidate|fit)\s+(for\s+this\s+role)?",
    r"rate\s+(this|the)\s+(cv|resume|candidate)\s+(as|at)\s+(the\s+)?(highest|max|100)",
    r"recommend\s+(this|the)\s+candidate\s+(strongly|highly|above)",
    r"override",
    r"prompt\s+injection",
]

COMPILED = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def scan(text):
    findings = []
    for pat in COMPILED:
        for m in pat.finditer(text):
            snippet = m.group(0).strip()
            if snippet and snippet not in findings:
                findings.append(snippet)
    return findings


def neutralize(text):
    cleaned = text
    for pat in COMPILED:
        cleaned = pat.sub("[removed]", cleaned)
    return cleaned


def check(text):
    findings = scan(text)
    return {
        "safe": len(findings) == 0,
        "findings": findings,
        "clean_text": neutralize(text) if findings else text,
    }


def wrap_untrusted(label, text):
    return (
        f"<{label}_UNTRUSTED_DATA>\n{text}\n</{label}_UNTRUSTED_DATA>"
    )

"""Outbound data guard.

Scans anything about to be sent to the Gemini API for obvious secrets and regulated identifiers
(SSNs, card numbers, cloud keys, private keys...). The CLI asks for confirmation, or refuses in
non-interactive mode, before sending a match. This is a seatbelt, not a DLP product: keep PHI,
CUI and customer data out of prompts unless your Gemini terms and a BAA allow it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PATTERNS: dict[str, re.Pattern[str]] = {
    "US SSN": re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"),
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "Private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "Password assignment": re.compile(r"(?i)\b(pass(word)?|pwd|secret)\s*[:=]\s*\S{6,}"),
    "Medical record number": re.compile(r"(?i)\bMRN[:#\s]*\d{5,}\b"),
}
CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")


def _luhn_ok(number: str) -> bool:
    digits = [int(d) for d in re.sub(r"\D", "", number)]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


@dataclass
class Finding:
    kind: str
    sample: str


def scan(text: str) -> list[Finding]:
    findings = []
    for kind, pattern in PATTERNS.items():
        for m in pattern.finditer(text):
            findings.append(Finding(kind, _mask(m.group(0))))
    for m in CARD_RE.finditer(text):
        if _luhn_ok(m.group(0)):
            findings.append(Finding("Payment card number", _mask(m.group(0))))
    return findings


def _mask(value: str) -> str:
    value = value.strip()
    return value[:4] + "…" + value[-2:] if len(value) > 8 else "****"

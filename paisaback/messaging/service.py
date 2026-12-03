from __future__ import annotations

from dataclasses import dataclass

from paisaback.diagnose.classifier import LLMClient, NullLLMClient

TONES = ["polite", "firm", "final"]
LANGS = ["en", "hi", "hinglish"]

TEMPLATES: dict[str, dict[str, str]] = {
    "en": {
        "polite": "Hi from {merchant}. Please complete payment here: {link}. Reply STOP to opt out.",
        "firm": "Reminder from {merchant}: your payment is pending. Pay here: {link}. Reply STOP to opt out.",
        "final": "Final reminder from {merchant}: clear your pending payment at {link}. Reply STOP to opt out.",
    },
    "hi": {
        "polite": "{merchant} की ओर से नमस्ते। कृपया यहाँ भुगतान पूरा करें: {link}। बाहर निकलने के लिए STOP भेजें।",
        "firm": "{merchant} से स्मरण: आपका भुगतान लंबित है। यहाँ भुगतान करें: {link}। बाहर निकलने के लिए STOP भेजें।",
        "final": "{merchant} से अंतिम स्मरण: कृपया लंबित भुगतान पूरा करें: {link}। बाहर निकलने के लिए STOP भेजें।",
    },
    "hinglish": {
        "polite": "Hi from {merchant}. Payment yahan complete karein: {link}. Opt out ke liye STOP bhejein.",
        "firm": "Reminder from {merchant}: aapka payment pending hai. Yahan pay karein: {link}. STOP to opt out.",
        "final": "Final reminder from {merchant}: pending payment clear karein: {link}. STOP to opt out.",
    },
}


@dataclass(frozen=True)
class MessageDraft:
    text: str
    used_llm: bool


def safety_check(text: str, forbidden_phrases: list[str]) -> bool:
    lower = text.lower()
    if "merchant" not in lower and "paisaback" not in lower:
        return False
    if "opt out" not in lower and "stop" not in lower:
        return False
    for phrase in forbidden_phrases:
        if phrase.lower() in lower:
            return False
    return True


def render_template(language: str, tone: str, merchant: str, link: str) -> str:
    lang = language if language in LANGS else "en"
    tone_name = tone if tone in TONES else "polite"
    return TEMPLATES[lang][tone_name].format(merchant=merchant, link=link)


def draft_message(
    language: str,
    tone: str,
    merchant: str,
    link: str,
    forbidden_phrases: list[str],
    llm_client: LLMClient | None = None,
) -> MessageDraft:
    template = render_template(language, tone, merchant, link)
    client = llm_client or NullLLMClient()
    _ = client  # TODO(verify): plug real text drafting contract with provider selection.
    if safety_check(template, forbidden_phrases):
        return MessageDraft(text=template, used_llm=False)
    fallback = render_template("en", "polite", merchant, link)
    return MessageDraft(text=fallback, used_llm=False)

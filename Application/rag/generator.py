"""
generator.py
-------------
LLM-based response generation for GrievAI RAG pipeline.

Provider priority (automatic, no code changes needed):
    1. Gemini 1.5 Flash  — if GEMINI_API_KEY is set in .env  (FREE, 1500 req/day)
    2. OpenAI GPT-3.5    — if OPENAI_API_KEY is set in .env  (paid)
    3. Template fallback — always works, no API key needed

Gemini is called via Google's OpenAI-compatible REST endpoint, so the
already-installed `openai` library handles it with just a base_url change.
No new pip installs required.

.env file location: Application/.env
    GEMINI_API_KEY=AIza...
    OPENAI_API_KEY=sk-...   (optional)
"""

import os
import sys
import re
from typing import Optional
from dataclasses import dataclass

# ── Offline mode for HuggingFace (retriever dependency) ──────────────────────
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"]  = "1"

_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _APP_DIR)

from rag.retriever import retrieve_combined


# ─────────────────────────────────────────────────────────────────────────────
#  .env loader  (no python-dotenv needed — pure stdlib)
# ─────────────────────────────────────────────────────────────────────────────

def _load_env():
    """Load .env from Application/ into os.environ (only for missing keys)."""
    env_path = os.path.join(_APP_DIR, ".env")
    if not os.path.isfile(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key   = key.strip()
            value = value.strip()
            # Only set if not already in environment and not a placeholder
            if key and value and value != "your_gemini_api_key_here":
                os.environ.setdefault(key, value)

_load_env()


# ─────────────────────────────────────────────────────────────────────────────
#  Return type
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class GenerationResult:
    draft_response   : str    # the generated response text
    provider         : str    # 'gemini' | 'openai' | 'template'
    model_used       : str    # exact model name used
    sources_used     : list   # list of source filenames
    policy_chunks    : list   # raw retrieved policy chunks
    similar_cases    : list   # raw retrieved similar complaints
    faithfulness_ok  : bool   # True if response stays within context
    faithfulness_note: str    # human-readable faithfulness note
    context_used     : str    # full context block sent to LLM
    dept_display     : str    # human-readable department name


# ─────────────────────────────────────────────────────────────────────────────
#  Constants
# ─────────────────────────────────────────────────────────────────────────────

DEPT_DISPLAY = {
    "RailMinIndia"  : "Indian Railways",
    "MoHFW_INDIA"   : "Ministry of Health and Family Welfare",
    "RBI"           : "Reserve Bank of India",
    "DelhiPolice"   : "Delhi Police",
    "dtptraffic"    : "Delhi Traffic Police",
    "TRAI_Ind"      : "Telecom Regulatory Authority of India",
    "IncomeTaxIndia": "Income Tax Department",
    "MoHUA_India"   : "Ministry of Housing and Urban Affairs",
}

# Gemini via OpenAI-compatible endpoint (no new library needed)
# Model names must include the "models/" prefix for this endpoint
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL    = "gemini-3.8-flash"

# Groq via OpenAI-compatible endpoint (no new library needed)
GROQ_BASE_URL   = "https://api.groq.com/openai/v1"
GROQ_MODEL      = "openai/gpt-oss-120b"   # best free model on Groq

OPENAI_MODEL    = "gpt-3.5-turbo"

SYSTEM_PROMPT = """You are a senior grievance redressal officer for the Indian government.
Your task is to draft a professional, empathetic, and actionable response to a citizen complaint.

STRICT RULES:
1. Use ONLY the facts from the provided policy context. Do not invent any figures, timelines, or portal names not present in the context.
2. Be specific — quote actual helpline numbers, portal URLs, and timelines directly from the context.
3. Structure your response: (a) Acknowledge the complaint warmly, (b) Cite the relevant policy or citizen right, (c) State the exact next steps the citizen should take.
4. Tone: empathetic but formal. No corporate jargon.
5. Length: 150–200 words maximum.
6. Sign off with the department name followed by "Grievance Cell".
7. Write in plain English — no bullet points in the final response, use flowing paragraphs."""


# ─────────────────────────────────────────────────────────────────────────────
#  Prompt builder
# ─────────────────────────────────────────────────────────────────────────────

def _build_messages(
    complaint_text : str,
    department     : str,
    context_text   : str,
    priority       : str,
    citizen_name   : str,
) -> list:
    dept_display  = DEPT_DISPLAY.get(department, department)
    priority_note = {
        "High"  : "⚠ HIGH PRIORITY — this requires urgent action. Mention immediate steps clearly.",
        "Medium": "Standard priority complaint.",
        "Low"   : "Low priority complaint — standard acknowledgement and guidance.",
    }.get(priority, "Standard priority.")

    user_content = f"""CITIZEN NAME  : {citizen_name}
DEPARTMENT    : {dept_display}
PRIORITY      : {priority}  {priority_note}

COMPLAINT TEXT:
{complaint_text}

RETRIEVED POLICY CONTEXT & PAST CASES:
{context_text if context_text else "No relevant context found — draft a general acknowledgement only."}

Now draft a professional grievance response following all rules in the system prompt.
Sign off as: {dept_display} — Grievance Cell"""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": user_content},
    ]


# ─────────────────────────────────────────────────────────────────────────────
#  LLM callers
# ─────────────────────────────────────────────────────────────────────────────

def _call_llm(
    messages : list,
    api_key  : str,
    base_url : Optional[str],
    model    : str,
    retries  : int = 3,
) -> Optional[str]:
    """
    Generic OpenAI-compatible chat call with retry on rate-limit / overload.
    Works for both Gemini (base_url set) and OpenAI (base_url=None).
    """
    import time, re as _re

    try:
        from openai import OpenAI
        kwargs = {"api_key": api_key, "timeout": 30.0}  # 30s hard timeout
        if base_url:
            kwargs["base_url"] = base_url
        client = OpenAI(**kwargs)
    except Exception as e:
        print(f"[Generator] Client init failed: {e}")
        return None

    for attempt in range(1, retries + 1):
        try:
            response = client.chat.completions.create(
                model       = model,
                messages    = messages,
                max_tokens  = 400,
                temperature = 0.25,
            )
            text = response.choices[0].message.content
            return text.strip() if text else None

        except Exception as e:
            err = str(e)
            # Parse retry-after from Gemini's error message if present
            wait = 15
            match = _re.search(r'retry[^\d]*(\d+)', err, _re.IGNORECASE)
            if match:
                wait = int(match.group(1)) + 2

            if "429" in err or "503" in err or "RESOURCE_EXHAUSTED" in err or "UNAVAILABLE" in err:
                if attempt < retries:
                    print(f"[Generator] Rate limit / overload on attempt {attempt}. Waiting {wait}s...")
                    time.sleep(wait)
                    continue
            print(f"[Generator] LLM call failed ({model}): {err[:120]}")
            return None

    return None


# ─────────────────────────────────────────────────────────────────────────────
#  Template fallback  (no LLM — always works)
# ─────────────────────────────────────────────────────────────────────────────

def _clean_chunk(text: str) -> str:
    """Remove document headers, separator lines, template placeholders from a chunk."""
    lines = []
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        if re.match(r'^[=\-]{3,}$', s):                      # ===, ---
            continue
        if re.match(r'^[A-Z][A-Z0-9\s\(\)\/\-—:.]{12,}$', s): # ALL-CAPS headers
            continue
        if re.search(r'\[Citizen Name\]|\[ID\]|\[Amount\]|\[Operator\]', s):
            continue
        lines.append(s)
    return " ".join(lines)


def _first_n_sentences(text: str, n: int = 4) -> str:
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return " ".join(sentences[:n]).strip()


def _template_response(
    department   : str,
    context      : dict,
    priority     : str,
    citizen_name : str,
) -> str:
    dept_display  = DEPT_DISPLAY.get(department, department)
    policy_chunks = context.get("policy_chunks", [])
    similar_cases = context.get("similar_cases", [])

    # Greeting + acknowledgement
    lines = [f"Dear {citizen_name},"]

    ack = f"Thank you for reaching out to {dept_display}. We have received your complaint and are taking it seriously."
    if priority == "High":
        ack += " Given the urgent nature of your concern, this has been marked as HIGH PRIORITY."
    lines.append(ack)

    # Policy guidance — best chunk, cleaned
    if policy_chunks:
        cleaned = _clean_chunk(policy_chunks[0]["text"])
        guidance = _first_n_sentences(cleaned, n=4)
        if guidance:
            lines.append(guidance)

    # Second chunk if available and different source
    if len(policy_chunks) > 1:
        src2 = policy_chunks[1].get("source", "")
        src1 = policy_chunks[0].get("source", "")
        if src2 != src1:
            cleaned2  = _clean_chunk(policy_chunks[1]["text"])
            guidance2 = _first_n_sentences(cleaned2, n=2)
            if guidance2:
                lines.append(guidance2)

    # Next steps
    if similar_cases:
        lines.append(
            "Based on similar cases resolved by our department, "
            "your complaint has been escalated to the concerned team. "
            "You will receive a status update within the standard resolution timeframe."
        )
    else:
        lines.append(
            "Your complaint has been registered and assigned to the relevant team for action. "
            "Please retain your complaint ID for tracking and follow-up."
        )

    lines.append(f"\n{dept_display} — Grievance Cell")

    return "\n\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
#  Faithfulness checker
# ─────────────────────────────────────────────────────────────────────────────

_HALLUCINATION_PATTERNS = [
    (r"\$\d+",                              "Dollar amounts (should be ₹)"),
    (r"\b(FEMA|SEC|FTC|CFPB|BBB|FDIC)\b",  "US regulatory body mentioned"),
    (r"\b(call 911|call 999|dial 911)\b",   "Wrong emergency number (India uses 112)"),
    (r"according to our records",           "LLM filler phrase"),
    (r"as per our database",                "LLM filler phrase"),
]


def _check_faithfulness(response: str, context_text: str) -> tuple:
    """
    Returns (is_faithful: bool, note: str).
    Checks for hallucination signals and ungrounded numeric figures.
    """
    for pattern, label in _HALLUCINATION_PATTERNS:
        if re.search(pattern, response, re.IGNORECASE):
            return False, f"Possible hallucination: {label}. Please review before sending."

    # Check numbers/timelines in response are present in context
    figures     = re.findall(r"₹[\d,]+|\d+\s*(?:days?|hours?|minutes?|years?|months?)", response)
    ctx_lower   = context_text.lower()
    ungrounded  = []

    for fig in figures:
        clean = re.sub(r"[₹,\s]", "", fig).lower()
        if len(clean) > 2 and clean not in ctx_lower:
            ungrounded.append(fig)

    if ungrounded:
        return False, (
            f"Figures not found in retrieved context: {', '.join(ungrounded[:3])}. "
            "Verify before sending."
        )

    return True, "Response is grounded in retrieved context."


# ─────────────────────────────────────────────────────────────────────────────
#  Main public function
# ─────────────────────────────────────────────────────────────────────────────

def draft_response(
    complaint_text : str,
    department     : str,
    priority       : str = "Medium",
    citizen_name   : str = "Citizen",
    fast_mode      : bool = False,
) -> GenerationResult:
    """
    Generate a RAG-grounded draft response for a complaint.

    Provider selection (automatic):
        GEMINI_API_KEY set  → Gemini 3.8 Flash  (free)
        GROQ_API_KEY set    → Llama 3.3 70B      (fast, free)
        OPENAI_API_KEY set  → GPT-3.5-turbo      (paid fallback)
        Neither set         → Template generator  (always works)

    fast_mode=True : 1 attempt per provider, no wait (for web requests)
    fast_mode=False: up to 3 retries with backoff (for CLI/batch)
    """
    retries = 1 if fast_mode else 3
    # ── 1. Retrieve context ──────────────────────────────────────────────────
    context      = retrieve_combined(
        query       = complaint_text,
        department  = department,
        policy_k    = 3,
        complaint_k = 2,
    )
    context_text = context["context_text"]

    # ── 2. Build messages ────────────────────────────────────────────────────
    messages = _build_messages(
        complaint_text = complaint_text,
        department     = department,
        context_text   = context_text,
        priority       = priority,
        citizen_name   = citizen_name,
    )

    # ── 3. Try providers in priority order ───────────────────────────────────

    # ==========================================
    # PROVIDER SELECTION WITH DEBUG LOGGING
    # ==========================================

    draft = None
    provider = "template"
    model_used = "rule-based-template"

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    provider_mode = os.environ.get("LLM_PROVIDER", "auto").strip().lower()

    if provider_mode not in ("auto", "gemini", "groq"):
        provider_mode = "auto"

    print("\n========== LLM PROVIDER DEBUG ==========")
    print("Provider mode:", provider_mode)
    print("Gemini key available:", bool(gemini_key))
    print("Groq key available:", bool(groq_key))
    print("OpenAI key available:", bool(openai_key))


    # ------------------------------------------
    # 1. GEMINI
    # ------------------------------------------

    if provider_mode in ("auto", "gemini") and gemini_key:

        print(f"\n[Generator] Attempting Gemini: {GEMINI_MODEL}")

        draft = _call_llm(
            messages=messages,
            api_key=gemini_key,
            base_url=GEMINI_BASE_URL,
            model=GEMINI_MODEL,
            retries=retries,
        )

        if draft:
            provider = "gemini"
            model_used = GEMINI_MODEL
            print("[Generator] GEMINI SUCCESS")
        else:
            print("[Generator] GEMINI FAILED - No response received")


    # ------------------------------------------
    # 2. GROQ
    # ------------------------------------------

    if (
        not draft
        and provider_mode in ("auto", "groq")
        and groq_key
    ):

        print(f"\n[Generator] Attempting Groq: {GROQ_MODEL}")

        draft = _call_llm(
            messages=messages,
            api_key=groq_key,
            base_url=GROQ_BASE_URL,
            model=GROQ_MODEL,
            retries=retries,
        )

        if draft:
            provider = "groq"
            model_used = GROQ_MODEL
            print("[Generator] GROQ SUCCESS")
        else:
            print("[Generator] GROQ FAILED - No response received")


    # ------------------------------------------
    # 3. OPENAI FALLBACK (AUTO MODE ONLY)
    # ------------------------------------------

    if not draft and provider_mode == "auto" and openai_key:

        print(f"\n[Generator] Attempting OpenAI: {OPENAI_MODEL}")

        draft = _call_llm(
            messages=messages,
            api_key=openai_key,
            base_url=None,
            model=OPENAI_MODEL,
            retries=retries,
        )

        if draft:
            provider = "openai"
            model_used = OPENAI_MODEL
            print("[Generator] OPENAI SUCCESS")


    # ------------------------------------------
    # 4. TEMPLATE FALLBACK
    # ------------------------------------------

    if not draft:

        print("\n[Generator] All selected LLM providers failed.")
        print("[Generator] Using template fallback.")

        draft = _template_response(
            department=department,
            context=context,
            priority=priority,
            citizen_name=citizen_name,
        )

    print("\n========== FINAL PROVIDER ==========")
    print("Provider used:", provider)
    print("Model used:", model_used)
    print("====================================\n")

    # ── 4. Faithfulness check ────────────────────────────────────────────────
    faithful, faith_note = _check_faithfulness(draft, context_text)

    return GenerationResult(
        draft_response   = draft,
        provider         = provider,
        model_used       = model_used,
        sources_used     = context["sources_used"],
        policy_chunks    = context["policy_chunks"],
        similar_cases    = context["similar_cases"],
        faithfulness_ok  = faithful,
        faithfulness_note= faith_note,
        context_used     = context_text,
        dept_display     = DEPT_DISPLAY.get(department, department),
    )

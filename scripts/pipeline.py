"""
DOMA Research — Full Fixed Real Pipeline
scripts/real_pipeline.py

Features in this version:
  1. Per-model cost calculation (input + output priced separately)
  2. Per-tier cost breakdown in final summary
  3. Total cost across all tiers at the end
  4. Visual tier differentiation (T1→T5 each has unique panel style)
  5. All 3 previous bug fixes retained
  6. Claude Sonnet 4.5 at T5

Usage:
    cd "E:\\DOMA RESEARCH"
    venv\\Scripts\\activate
    python scripts/real_pipeline.py
    python scripts/real_pipeline.py --task "Go to touhidul.dev and extract all contact info"
"""

import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path
from dataclasses import dataclass, field

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.rule import Rule
from rich.table import Table
from rich import box

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src" / "logging"))
from token_logger import TokenLogger

# ╔══════════════════════════════════════════════════════════════╗
# ║              PUT YOUR API KEYS HERE DIRECTLY                 ║
# ╚══════════════════════════════════════════════════════════════╝


from dotenv import load_dotenv
import os

# Load .env file
# Force exact path — no ambiguity
env_path = Path(r"E:\DOMA RESEARCH\.env")
load_dotenv(dotenv_path=env_path, override=True)  # override=True forces it

# Read variables
OLLAMA_BASE_URL   = os.getenv("OLLAMA_BASE_URL")
OPENAI_API_KEY    = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

print(OLLAMA_BASE_URL)
print(OPENAI_API_KEY)
print(ANTHROPIC_API_KEY)
console = Console()

# ╔══════════════════════════════════════════════════════════════╗
# ║   PER-MODEL PRICING  (USD per 1M tokens, input / output)    ║
# ║   Each model priced independently — input ≠ output cost     ║
# ╚══════════════════════════════════════════════════════════════╝
#
# Pricing source (approximate, verify at provider dashboards):
#   OpenAI  → https://openai.com/pricing
#   Anthropic → https://www.anthropic.com/pricing
#   Ollama  → always $0.00 (local)
#   Rule-based → always $0.00 (no model)

MODEL_PRICING = {
    # model_key          : (input $/1M,  output $/1M)
    "rule-based"         : (0.00,        0.00),
    "ollama/llama3.1:8b" : (0.00,        0.00),
    "gpt-4o-mini"        : (0.15,        0.60),   # OpenAI GPT-4o-mini
    "gpt-4o"             : (2.50,       10.00),   # OpenAI GPT-4o
    "claude-sonnet-4-5"  : (3.00,       15.00),   # Anthropic Claude Sonnet 4.5
    # If you ever switch back to Opus, add:
    # "claude-opus-4-6"  : (15.00,      75.00),
}

def calc_cost(model_key: str, input_tokens: int, output_tokens: int) -> float:
    """
    Calculate exact USD cost for one LLM call.
    Input and output tokens are priced differently for every model.
    Returns cost in USD (float).
    """
    price_in, price_out = MODEL_PRICING.get(model_key, (0.0, 0.0))
    cost = (input_tokens / 1_000_000) * price_in \
         + (output_tokens / 1_000_000) * price_out
    return cost


# ── Tier definitions ──────────────────────────────────────────────────────────
#
# Each tier has:
#   label       — human-readable name
#   model       — model key (matches MODEL_PRICING keys)
#   color       — Rich color for terminal output
#   border      — Rich panel border style (unique per tier)
#   icon        — emoji prefix so tiers are instantly recognisable
#   description — one-line purpose summary shown in final breakdown

TIERS = {
    "T1": {
        "label":       "Rule-based",
        "model":       "rule-based",
        "color":       "white",
        "border":      "white",
        "icon":        "⚙️ ",
        "description": "Deterministic browser actions — zero LLM cost",
    },
    "T2": {
        "label":       "Ollama llama3.1:8b",
        "model":       "ollama/llama3.1:8b",
        "color":       "bright_green",
        "border":      "green",
        "icon":        "🟢",
        "description": "Local LLM on your machine — free, offline",
    },
    "T3": {
        "label":       "GPT-4o-mini",
        "model":       "gpt-4o-mini",
        "color":       "yellow",
        "border":      "yellow",
        "icon":        "🟡",
        "description": "OpenAI cloud — cheap, fast, structured tasks",
    },
    "T4": {
        "label":       "GPT-4o",
        "model":       "gpt-4o",
        "color":       "magenta",
        "border":      "magenta",
        "icon":        "🟣",
        "description": "OpenAI cloud — deep analysis, summarisation",
    },
    "T5": {
        "label":       "Claude Sonnet 4.5",
        "model":       "claude-sonnet-4-5",
        "color":       "red",
        "border":      "red",
        "icon":        "🔴",
        "description": "Anthropic cloud — expert reasoning, planning",
    },
}

ACTION_TYPES = {
    "navigate":    {"tier": "T1", "desc": "Open URL / navigate browser"},
    "click":       {"tier": "T1", "desc": "Click a UI element"},
    "scroll":      {"tier": "T1", "desc": "Scroll the page"},
    "type":        {"tier": "T1", "desc": "Type text into a field"},
    "wait":        {"tier": "T1", "desc": "Wait for element / condition"},
    "screenshot":  {"tier": "T1", "desc": "Take a screenshot"},
    "read_screen": {"tier": "T2", "desc": "Read/parse visible text from screen"},
    "locate_ui":   {"tier": "T2", "desc": "Locate UI element on screen"},
    "extract":     {"tier": "T2", "desc": "Extract structured data from text"},
    "fill_form":   {"tier": "T3", "desc": "Fill a multi-field form"},
    "command":     {"tier": "T3", "desc": "Execute a structured command"},
    "summarise":   {"tier": "T4", "desc": "Summarise content"},
    "debug":       {"tier": "T4", "desc": "Debug or fix code"},
    "plan":        {"tier": "T5", "desc": "High-level planning / novel reasoning"},
}


# ── Cost tracker (replaces TokenLogger summary for cost) ─────────────────────
#
# Tracks tokens and cost per-tier AND per-model independently.
# At the end we can print a full breakdown table.

@dataclass
class CostTracker:
    records: list = field(default_factory=list)

    def record(self, tier: str, model: str, action_type: str,
               input_tokens: int, output_tokens: int, latency_ms: int,
               success: bool, error: str = ""):
        cost = calc_cost(model, input_tokens, output_tokens)
        self.records.append({
            "tier":         tier,
            "model":        model,
            "action_type":  action_type,
            "input_tokens": input_tokens,
            "output_tokens":output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "cost_usd":     cost,
            "latency_ms":   latency_ms,
            "success":      success,
            "error":        error,
        })

    def total_cost(self) -> float:
        return sum(r["cost_usd"] for r in self.records)

    def by_tier(self) -> dict:
        """Returns per-tier aggregated stats."""
        result = {}
        for r in self.records:
            t = r["tier"]
            if t not in result:
                result[t] = {"input_tokens": 0, "output_tokens": 0,
                              "total_tokens": 0, "cost_usd": 0.0, "calls": 0}
            result[t]["input_tokens"]  += r["input_tokens"]
            result[t]["output_tokens"] += r["output_tokens"]
            result[t]["total_tokens"]  += r["total_tokens"]
            result[t]["cost_usd"]      += r["cost_usd"]
            result[t]["calls"]         += 1
        return result

    def by_model(self) -> dict:
        """Returns per-model aggregated stats."""
        result = {}
        for r in self.records:
            m = r["model"]
            if m not in result:
                result[m] = {"input_tokens": 0, "output_tokens": 0,
                              "total_tokens": 0, "cost_usd": 0.0, "calls": 0}
            result[m]["input_tokens"]  += r["input_tokens"]
            result[m]["output_tokens"] += r["output_tokens"]
            result[m]["total_tokens"]  += r["total_tokens"]
            result[m]["cost_usd"]      += r["cost_usd"]
            result[m]["calls"]         += 1
        return result


# ── Classifier (T5 → T1 priority, all bug fixes applied) ─────────────────────

def classify_step(step_text: str) -> str:
    t = step_text.lower()

    # T5 — most specific first
    if any(k in t for k in ("plan", "decide", "strategy", "how to", "figure out",
                             "analyse", "analyze", "design", "architect")):
        return "plan"
    # T4
    if any(k in t for k in ("summarise", "summarize", "summary", "condense",
                             "compile", "overview", "report")):
        return "summarise"
    if any(k in t for k in ("debug", "fix", "error", "bug", "broken", "issue")):
        return "debug"
    # T3 — FIX: \bform\b whole-word so "information" doesn't match
    if any(k in t for k in ("fill", "submit")) or re.search(r'\bform\b', t):
        return "fill_form"
    # T2
    if any(k in t for k in ("extract", "collect", "scrape", "retrieve", "gather")):
        return "extract"
    if any(k in t for k in ("read", "parse", "look at", "check", "see what",
                             "verify", "confirm", "validate")):
        return "read_screen"
    if any(k in t for k in ("find", "locate", "identify", "spot", "search for")):
        return "locate_ui"
    # T1 — FIX: "load" removed from navigate, moved to wait
    if any(k in t for k in ("go to", "open", "navigate", "visit", "url", "http", "browse")):
        return "navigate"
    if any(k in t for k in ("click", "press", "tap", "button", "link", "select")):
        return "click"
    if any(k in t for k in ("scroll", "swipe", "slide down", "slide up")):
        return "scroll"
    if any(k in t for k in ("type", "enter text", "input", "write in", "fill in")):
        return "type"
    if any(k in t for k in ("wait", "pause", "sleep", "hold", "delay", "load")):
        return "wait"
    if any(k in t for k in ("screenshot", "capture screen", "snapshot")):
        return "screenshot"
    return "command"


# ── URL extractor (hybrid regex + Ollama fallback) ────────────────────────────

def extract_url_regex(step: str) -> str | None:
    match = re.search(r'https?://[^\s,;\"\']+', step)
    if match:
        return match.group().rstrip(".,;)")
    match = re.search(
        r'\b([a-zA-Z0-9][a-zA-Z0-9\-]*\.'
        r'(?:com|dev|org|net|io|gov|co|uk|bd|ai|app|tech|edu|info|me|tv|gg))'
        r'(?:/[^\s]*)?', step
    )
    if match:
        return match.group()
    return None

def extract_url_ollama(step: str) -> str | None:
    prompt = (
        "Extract only the URL or website domain from this instruction.\n"
        "Return ONLY the URL or domain — no explanation, no punctuation.\n"
        "If there is no URL or domain, return: NONE\n\n"
        f"Instruction: {step}"
    )
    try:
        text, *_ = call_ollama(prompt, max_tokens=40)
        text = text.strip().strip("\"'.,;")
        if text and text.upper() != "NONE" and "." in text:
            return text
    except Exception:
        pass
    return None

def resolve_url(raw: str) -> str:
    raw = raw.strip()
    if not raw.startswith("http"):
        return "https://" + raw
    return raw


# ── Browser controller ────────────────────────────────────────────────────────

class BrowserController:
    def __init__(self):
        self.browser = self.page = self.playwright = None

    async def start(self):
        from playwright.async_api import async_playwright
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=False, slow_mo=600, args=["--window-size=1280,800"],
        )
        self.page = await self.browser.new_page()
        await self.page.set_viewport_size({"width": 1280, "height": 800})
        console.print("[bold green]✓ Browser launched — watch it work![/bold green]")

    async def navigate(self, url: str) -> str:
        await self.page.goto(url, wait_until="domcontentloaded", timeout=20000)
        return f"Navigated to {url} — title: '{await self.page.title()}'"

    async def get_page_text(self, max_chars: int = 8000) -> str:
        text = await self.page.evaluate("""() => {
            const c = document.body.cloneNode(true);
            c.querySelectorAll('script,style,noscript').forEach(e => e.remove());
            return c.innerText.replace(/\\s+/g,' ').trim();
        }""")
        return text[:max_chars]

    async def screenshot(self, path: str = None) -> str:
        path = path or f"doma_screenshot_{int(time.time())}.png"
        await self.page.screenshot(path=path, full_page=False)
        return f"Screenshot saved: {path}"

    async def click(self, selector: str) -> str:
        try:
            await self.page.click(selector, timeout=5000)
            return f"Clicked: {selector}"
        except Exception:
            try:
                await self.page.get_by_text(selector).first.click(timeout=5000)
                return f"Clicked text: {selector}"
            except Exception as e:
                return f"Could not click '{selector}': {e}"

    async def scroll_down(self) -> str:
        await self.page.evaluate("window.scrollBy(0, window.innerHeight)")
        return "Scrolled down one viewport"

    async def scroll_to_bottom(self) -> str:
        # FIX: incremental scroll so lazy-loaded content triggers
        await self.page.evaluate("""async () => {
            await new Promise(resolve => {
                let h = 0;
                const timer = setInterval(() => {
                    window.scrollBy(0, 400);
                    h += 400;
                    if (h >= document.body.scrollHeight) { clearInterval(timer); resolve(); }
                }, 200);
            });
        }""")
        await asyncio.sleep(1.0)
        return "Scrolled to bottom of page"

    async def close(self):
        if self.browser:    await self.browser.close()
        if self.playwright: await self.playwright.stop()


# ── LLM callers ───────────────────────────────────────────────────────────────

def call_ollama(prompt: str, max_tokens: int = 512) -> tuple:
    from openai import OpenAI
    client = OpenAI(base_url=f"{OLLAMA_BASE_URL}/v1", api_key="ollama")
    t0   = time.time()
    resp = client.chat.completions.create(
        model="llama3.1:8b",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens, temperature=0.0,
    )
    lat  = (time.time() - t0) * 1000
    text = resp.choices[0].message.content.strip()
    tin  = resp.usage.prompt_tokens     if resp.usage else 0
    tout = resp.usage.completion_tokens if resp.usage else 0
    return text, tin, tout, round(lat)

def call_openai(prompt: str, model: str, max_tokens: int = 512) -> tuple:
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)
    t0   = time.time()
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens, temperature=0.0,
    )
    lat  = (time.time() - t0) * 1000
    text = resp.choices[0].message.content.strip()
    tin  = resp.usage.prompt_tokens     if resp.usage else 0
    tout = resp.usage.completion_tokens if resp.usage else 0
    return text, tin, tout, round(lat)

def call_anthropic(prompt: str, max_tokens: int = 1024) -> tuple:
    import anthropic
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    t0   = time.time()
    resp = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    lat  = (time.time() - t0) * 1000
    text = resp.content[0].text.strip()
    return text, resp.usage.input_tokens, resp.usage.output_tokens, round(lat)


# ── Task decomposer ───────────────────────────────────────────────────────────

def decompose_task(task: str, tracker: CostTracker) -> list:
    prompt = f"""You are a task decomposition assistant for a web automation agent.

Break the following task into 5-8 clear, ordered sub-steps.
Each step must be ONE concrete action with a clear verb:
Navigate, Click, Read, Extract, Summarise, Scroll, Wait, Plan, Verify, Fill, Screenshot.

Rules:
- Each step starts with "Step N: <Verb> ..."
- Navigation steps must include the full domain (e.g. "Navigate to touhidul.dev")
- Keep steps atomic — one action per step
- For waiting, say "Wait for the page to fully render" — do NOT use the word "load"
- Return ONLY a JSON array of strings, no markdown, no explanation

Example:
["Step 1: Navigate to https://example.com", "Step 2: Wait for the page to fully render", "Step 3: Extract all contact information"]

Task: {task}"""

    console.print("\n[bold cyan][DECOMPOSER][/bold cyan] Breaking task into sub-steps via GPT-4o-mini...")
    try:
        raw, tin, tout, lat = call_openai(prompt, model="gpt-4o-mini", max_tokens=600)
        tracker.record("T3", "gpt-4o-mini", "plan", tin, tout, lat, True)
        s = raw.find("["); e = raw.rfind("]") + 1
        if s != -1 and e > s:
            return [str(x) for x in json.loads(raw[s:e])]
        return [l.strip() for l in raw.splitlines() if l.strip()]
    except Exception as ex:
        console.print(f"[red]Decompose error: {ex} — using fallback[/red]")
        return [
            "Step 1: Navigate to the target URL",
            "Step 2: Wait for the page to fully render",
            "Step 3: Read the page title and verify navigation succeeded",
            "Step 4: Scroll to the bottom of the page",
            "Step 5: Extract all relevant contact information from the page",
            "Step 6: Summarise the extracted data into a structured report",
        ]


# ── Step executor ─────────────────────────────────────────────────────────────

async def execute_step(
    step: str, action_type: str, tier_key: str,
    browser: BrowserController, tracker: CostTracker, page_context: dict,
) -> str:

    # ── T1 ────────────────────────────────────────────────────────────────────
    if tier_key == "T1":
        result = ""
        try:
            if action_type == "navigate":
                raw_url = extract_url_regex(step)
                if raw_url:
                    console.print(f"    [dim]URL via regex: {raw_url}[/dim]")
                else:
                    console.print("    [yellow]Regex found no URL — asking Ollama...[/yellow]")
                    raw_url = extract_url_ollama(step)
                    if raw_url:
                        console.print(f"    [green]Ollama extracted: {raw_url}[/green]")
                if raw_url:
                    url    = resolve_url(raw_url)
                    result = await browser.navigate(url)
                    page_context["text"] = await browser.get_page_text()
                    page_context["url"]  = url
                else:
                    result = f"[T1] Could not extract URL from: {step}"

            elif action_type == "click":
                words  = re.sub(r'\bclick\b|\bpress\b|\btap\b|\bselect\b', '', step.lower()).strip()
                result = await browser.click(words[:50])

            elif action_type == "scroll":
                t = step.lower()
                if any(k in t for k in ("footer", "bottom", "end", "all the way")):
                    result = await browser.scroll_to_bottom()
                else:
                    result = await browser.scroll_down()
                try:
                    page_context["text"] = await browser.get_page_text()
                except Exception:
                    pass

            elif action_type == "wait":
                await asyncio.sleep(2.0)
                result = "Waited 2 seconds for page to fully render"

            elif action_type == "screenshot":
                result = await browser.screenshot()

            elif action_type == "type":
                result = f"[T1] Type action noted — no input targeted: {step}"

            else:
                result = f"[T1] Deterministic: {step}"

        except Exception as e:
            result = f"[T1 error] {e}"

        tracker.record("T1", "rule-based", action_type, 0, 0, 1, True)
        return result

    # Refresh page text before any LLM call
    try:
        page_context["text"] = await browser.get_page_text()
    except Exception:
        pass
    page_text   = page_context.get("text", "No page loaded yet.")
    current_url = page_context.get("url", "unknown")

    # ── T2 ────────────────────────────────────────────────────────────────────
    if tier_key == "T2":
        prompt = (
            f"You are a web automation assistant analyzing a real web page.\n"
            f"Current URL: {current_url}\n"
            f"Page content (first 4000 chars):\n---\n{page_text[:4000]}\n---\n"
            f"Execute this step. Use actual text/names/emails from the page (2-4 sentences).\n"
            f"Step: {step}"
        )
        try:
            text, tin, tout, lat = call_ollama(prompt, max_tokens=300)
            tracker.record("T2", "ollama/llama3.1:8b", action_type, tin, tout, lat, True)
            return text
        except Exception as e:
            tracker.record("T2", "ollama/llama3.1:8b", action_type, 0, 0, 0, False, str(e))
            return f"[Ollama error — is Ollama running?] {e}"

    # ── T3 ────────────────────────────────────────────────────────────────────
    if tier_key == "T3":
        prompt = (
            f"You are an intelligent web automation assistant.\n"
            f"Current URL: {current_url}\n"
            f"Page content:\n---\n{page_text[:5000]}\n---\n"
            f"Task step: {step}\n"
            f"Execute precisely. Return a clear structured result with specific data from the page."
        )
        try:
            text, tin, tout, lat = call_openai(prompt, model="gpt-4o-mini", max_tokens=500)
            tracker.record("T3", "gpt-4o-mini", action_type, tin, tout, lat, True)
            return text
        except Exception as e:
            tracker.record("T3", "gpt-4o-mini", action_type, 0, 0, 0, False, str(e))
            return f"[GPT-4o-mini error] {e}"

    # ── T4 ────────────────────────────────────────────────────────────────────
    if tier_key == "T4":
        prompt = (
            f"You are an expert web automation and data analysis assistant.\n"
            f"Current URL: {current_url}\n"
            f"Full page content:\n---\n{page_text[:7000]}\n---\n"
            f"Task step requiring deep analysis: {step}\n"
            f"Provide a thorough, well-structured response with all relevant details."
        )
        try:
            text, tin, tout, lat = call_openai(prompt, model="gpt-4o", max_tokens=700)
            tracker.record("T4", "gpt-4o", action_type, tin, tout, lat, True)
            return text
        except Exception as e:
            tracker.record("T4", "gpt-4o", action_type, 0, 0, 0, False, str(e))
            return f"[GPT-4o error] {e}"

    # ── T5 ────────────────────────────────────────────────────────────────────
    if tier_key == "T5":
        prompt = (
            f"You are an expert automation agent handling a complex reasoning task.\n"
            f"Current URL: {current_url}\n"
            f"Page content:\n---\n{page_text[:8000]}\n---\n"
            f"Complex step requiring expert reasoning: {step}\n"
            f"Think carefully. Provide a comprehensive, expert-level response.\n"
            f"Reference actual content from the page where relevant."
        )
        try:
            text, tin, tout, lat = call_anthropic(prompt, max_tokens=1024)
            tracker.record("T5", "claude-sonnet-4-5", action_type, tin, tout, lat, True)
            return text
        except Exception as e:
            tracker.record("T5", "claude-sonnet-4-5", action_type, 0, 0, 0, False, str(e))
            return f"[Claude Sonnet error] {e}"

    return "[Unknown tier]"


# ── Rich output helpers ───────────────────────────────────────────────────────

def make_routing_table(steps_info: list) -> Table:
    table = Table(title="DOMA Step Routing Plan", header_style="bold cyan",
                  box=box.ROUNDED, show_lines=True)
    table.add_column("#",           width=3)
    table.add_column("Tier",        width=6)
    table.add_column("Icon",        width=4)
    table.add_column("Action Type", width=14)
    table.add_column("Model",       width=22)
    table.add_column("Step",        width=52)
    for info in steps_info:
        t     = info["tier"]
        c     = TIERS[t]["color"]
        icon  = TIERS[t]["icon"]
        model = TIERS[t]["model"]
        table.add_row(
            str(info["i"]),
            f"[{c}][bold]{t}[/bold][/{c}]",
            icon,
            f"[{c}]{info['action_type']}[/{c}]",
            f"[{c}]{model}[/{c}]",
            info["step"][:52],
        )
    return table


def print_step_result(result: dict):
    """
    Print each step result in a uniquely styled panel per tier.
    T1 = plain white box
    T2 = green box  (local, free)
    T3 = yellow box (cheap cloud)
    T4 = magenta box (strong cloud)
    T5 = red box    (expert cloud)
    """
    t          = result["tier"]
    color      = TIERS[t]["color"]
    border     = TIERS[t]["border"]
    icon       = TIERS[t]["icon"]
    tier_label = TIERS[t]["label"]
    model      = TIERS[t]["model"]
    desc       = TIERS[t]["description"]

    header = (
        f"[bold]Step:[/bold]    {result['text']}\n"
        f"[bold]Action:[/bold]  [{color}]{result['action_type']}[/{color}]  │  "
        f"[bold {color}]{icon} {t} — {tier_label}[/bold {color}]  │  "
        f"[dim]{desc}[/dim]\n"
        f"[dim]model: {model or 'rule-based'}[/dim]\n\n"
        f"[italic]{result['response']}[/italic]"
    )
    console.print(Panel(
        header,
        title=f"[bold {color}]{icon} Step {result['step']}  [{t}][/bold {color}]",
        border_style=border,
        padding=(0, 1),
    ))


def make_cost_breakdown(tracker: CostTracker, task_id: str) -> None:
    """
    Print three tables:
      1. Per-model cost (input tokens × input price + output tokens × output price)
      2. Per-tier cost summary
      3. Grand total
    """
    # ── Table 1: Per-model detail ─────────────────────────────────────────────
    console.print(Rule("[bold cyan]Cost Breakdown[/bold cyan]"))

    model_table = Table(
        title="Per-Model Cost  (input & output priced separately)",
        header_style="bold cyan", box=box.ROUNDED, show_lines=True,
    )
    model_table.add_column("Model",          width=24)
    model_table.add_column("Calls",          width=6,  justify="right")
    model_table.add_column("Input tok",      width=12, justify="right")
    model_table.add_column("$/1M in",        width=10, justify="right")
    model_table.add_column("Output tok",     width=12, justify="right")
    model_table.add_column("$/1M out",       width=10, justify="right")
    model_table.add_column("Cost (USD)",     width=14, justify="right")

    for model, stats in tracker.by_model().items():
        price_in, price_out = MODEL_PRICING.get(model, (0.0, 0.0))
        cost_in  = (stats["input_tokens"]  / 1_000_000) * price_in
        cost_out = (stats["output_tokens"] / 1_000_000) * price_out
        total    = cost_in + cost_out
        free     = (total == 0.0)
        color    = "dim" if free else "white"
        cost_str = "[dim]$0.0000 (free)[/dim]" if free else f"[bold]${total:.6f}[/bold]"
        model_table.add_row(
            f"[{color}]{model}[/{color}]",
            str(stats["calls"]),
            f"{stats['input_tokens']:,}",
            f"${price_in:.2f}" if price_in > 0 else "[dim]free[/dim]",
            f"{stats['output_tokens']:,}",
            f"${price_out:.2f}" if price_out > 0 else "[dim]free[/dim]",
            cost_str,
        )
    console.print(model_table)

    # ── Table 2: Per-tier summary ─────────────────────────────────────────────
    tier_table = Table(
        title="Per-Tier Summary",
        header_style="bold cyan", box=box.ROUNDED, show_lines=True,
    )
    tier_table.add_column("Tier",        width=6)
    tier_table.add_column("Icon",        width=4)
    tier_table.add_column("Label",       width=22)
    tier_table.add_column("Purpose",     width=36)
    tier_table.add_column("Calls",       width=6,  justify="right")
    tier_table.add_column("Tokens",      width=10, justify="right")
    tier_table.add_column("Cost (USD)",  width=14, justify="right")

    by_tier = tracker.by_tier()
    for tk in ["T1", "T2", "T3", "T4", "T5"]:
        stats = by_tier.get(tk, {"calls": 0, "total_tokens": 0, "cost_usd": 0.0})
        info  = TIERS[tk]
        c     = info["color"]
        free  = (stats["cost_usd"] == 0.0)
        cost_str = "[dim]$0.0000[/dim]" if free else f"[bold]${stats['cost_usd']:.6f}[/bold]"
        tier_table.add_row(
            f"[{c}][bold]{tk}[/bold][/{c}]",
            info["icon"],
            f"[{c}]{info['label']}[/{c}]",
            f"[dim]{info['description']}[/dim]",
            str(stats["calls"]),
            f"{stats['total_tokens']:,}",
            cost_str,
        )
    console.print(tier_table)

    # ── Table 3: Grand total ──────────────────────────────────────────────────
    total = tracker.total_cost()
    total_tokens = sum(r["total_tokens"] for r in tracker.records)
    free_tokens  = sum(
        r["total_tokens"] for r in tracker.records
        if MODEL_PRICING.get(r["model"], (0,0))[0] == 0
    )
    paid_tokens  = total_tokens - free_tokens

    total_table = Table(
        title="Grand Total", header_style="bold white",
        box=box.DOUBLE_EDGE, show_lines=False,
    )
    total_table.add_column("Metric",    style="bold", width=28)
    total_table.add_column("Value",     width=30)

    total_table.add_row("Total steps executed",    str(len(tracker.records)))
    total_table.add_row("Total tokens used",        f"{total_tokens:,}")
    total_table.add_row("  Free tokens (T1+T2)",   f"[green]{free_tokens:,}[/green]")
    total_table.add_row("  Paid tokens (T3+T4+T5)",f"[yellow]{paid_tokens:,}[/yellow]")
    total_table.add_row("─" * 28,                  "─" * 30)
    total_table.add_row(
        "[bold]TOTAL COST (USD)[/bold]",
        f"[bold bright_white]${total:.6f}[/bold bright_white]"
        + ("  [dim](all free!)[/dim]" if total == 0.0 else ""),
    )
    total_table.add_row("Trace file", f"data/raw-traces/{task_id}.jsonl")

    console.print(total_table)


# ── Main pipeline ─────────────────────────────────────────────────────────────

async def run_pipeline(task: str):
    task_id = f"doma_{int(time.time())}"
    log_dir = Path(__file__).resolve().parent.parent / "data" / "raw-traces"
    log_dir.mkdir(parents=True, exist_ok=True)

    # Keep TokenLogger for .jsonl trace file
    logger  = TokenLogger(log_dir=str(log_dir), task_id=task_id)
    # New CostTracker for accurate per-model/per-tier cost
    tracker = CostTracker()

    console.print(Panel(
        f"[bold]DOMA Full Pipeline[/bold]\n\n"
        f"[cyan]Task:[/cyan]    {task}\n"
        f"[cyan]Log:[/cyan]     data/raw-traces/{task_id}.jsonl\n"
        f"[cyan]Keys:[/cyan]    OpenAI ✓  Anthropic ✓  Ollama ✓\n"
        f"[cyan]T5 model:[/cyan] Claude Sonnet 4.5  (~$3/1M in, ~$15/1M out)",
        title="[bold magenta]🤖 DOMA Research[/bold magenta]",
        border_style="magenta",
    ))

    # ── Tier legend ───────────────────────────────────────────────────────────
    legend = Table(title="Tier Legend", box=box.SIMPLE, header_style="bold")
    legend.add_column("Tier", width=5)
    legend.add_column("Icon", width=4)
    legend.add_column("Model",   width=22)
    legend.add_column("Cost",    width=24)
    legend.add_column("Purpose", width=38)
    rows = [
        ("T1","⚙️ ","rule-based",          "$0.00 / always free",       "Browser actions"),
        ("T2","🟢","Ollama llama3.1:8b",   "$0.00 / local",             "Read, locate, extract"),
        ("T3","🟡","gpt-4o-mini",          "$0.15 in / $0.60 out /1M",  "Forms, commands"),
        ("T4","🟣","gpt-4o",              "$2.50 in / $10.00 out /1M", "Summarise, debug"),
        ("T5","🔴","claude-sonnet-4-5",    "$3.00 in / $15.00 out /1M", "Planning, reasoning"),
    ]
    colors = {"T1":"white","T2":"bright_green","T3":"yellow","T4":"magenta","T5":"red"}
    for tk, icon, model, cost, purpose in rows:
        c = colors[tk]
        legend.add_row(
            f"[{c}][bold]{tk}[/bold][/{c}]", icon,
            f"[{c}]{model}[/{c}]",
            f"[dim]{cost}[/dim]",
            purpose,
        )
    console.print(legend)

    # 1. Decompose
    steps = decompose_task(task, tracker)
    console.print(f"\n[bold cyan][DECOMPOSITION][/bold cyan] {len(steps)} sub-steps:\n")
    for i, s in enumerate(steps, 1):
        console.print(f"  [dim]{i}.[/dim] {s}")

    # 2. Classify + Route
    steps_info = []
    for i, step in enumerate(steps, 1):
        action_type = classify_step(step)
        tier_key    = ACTION_TYPES.get(action_type, ACTION_TYPES["command"])["tier"]
        steps_info.append({"i": i, "step": step, "action_type": action_type, "tier": tier_key})

    console.print("\n")
    console.print(make_routing_table(steps_info))

    # 3. Launch browser
    browser = BrowserController()
    await browser.start()
    page_context = {"text": "", "url": ""}
    results      = []

    # 4. Execute
    console.print("\n[bold cyan][EXECUTING][/bold cyan] Running each step...\n")

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                  console=console) as prog:
        pt = prog.add_task("Starting...", total=len(steps))
        for info in steps_info:
            i, step = info["i"], info["step"]
            action_type, tier_key = info["action_type"], info["tier"]
            color = TIERS[tier_key]["color"]
            icon  = TIERS[tier_key]["icon"]
            label = TIERS[tier_key]["label"]

            prog.update(pt, description=f"{icon} [{color}]{label}[/{color}] → {step[:50]}")
            try:
                response = await execute_step(
                    step, action_type, tier_key, browser, tracker, page_context
                )
            except Exception as e:
                response = f"[PIPELINE ERROR] {e}"

            results.append({
                "step": i, "text": step,
                "action_type": action_type, "tier": tier_key,
                "response": response,
            })

            console.print(
                f"\n  [bold]Step {i}[/bold] "
                f"[{color}]{icon} {tier_key} — {label}[/{color}]  "
                f"[dim]{step[:45]}[/dim]\n"
                f"    [italic]{response[:200]}[/italic]"
            )
            prog.advance(pt)
            await asyncio.sleep(0.3)

    # 5. Close browser
    console.print("\n[yellow]Closing browser in 3 seconds...[/yellow]")
    await asyncio.sleep(3)
    await browser.close()

    # 6. Detailed results (one panel per step, unique style per tier)
    console.print(f"\n[bold cyan]━━━ Detailed Step Results ━━━[/bold cyan]\n")
    for r in results:
        print_step_result(r)

    # 7. Cost breakdown (per-model + per-tier + grand total)
    make_cost_breakdown(tracker, task_id)
    console.print("\n[bold green]✓ Pipeline complete![/bold green]\n")

    # 8. Save results JSON
    out_path = log_dir / f"{task_id}_results.json"
    cost_export = {
        "by_model": tracker.by_model(),
        "by_tier":  tracker.by_tier(),
        "total_cost_usd": tracker.total_cost(),
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "task": task, "task_id": task_id,
            "steps": results, "costs": cost_export,
        }, f, indent=2, ensure_ascii=False)
    console.print(f"[dim]Results saved → {out_path}[/dim]\n")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DOMA Full Fixed Real Pipeline")
    parser.add_argument(
        "--task",
        default="Go to touhidul.dev and extract all contact information",
        help="The natural language task to execute",
    )
    args = parser.parse_args()
    asyncio.run(run_pipeline(args.task))
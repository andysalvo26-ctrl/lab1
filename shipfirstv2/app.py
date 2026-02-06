#!/usr/bin/env python3
import argparse
import html
import ipaddress
import json
import os
import re
import socket
import subprocess
import time
import uuid
from html.parser import HTMLParser
from pathlib import Path
from shutil import which
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
OUTPUT_DIR = BASE_DIR / "output"
RUNTIME_DIR = BASE_DIR / "runtime"
LOG_PATH = RUNTIME_DIR / "log.ndjson"

MAX_PAGES = 6
TIMEOUT = 10
OPENAI_API_URL = "https://api.openai.com/v1/responses"
DEFAULT_MODEL = "gpt-4o"
APP_VERSION = "v2.5"

LLM_MODES = {
    "fundraise": {
        "label": "Company Brain Brief (Investor-ready)",
        "focus": "evidence-grounded clarity, fundraising narrative, and gaps",
    },
    "founder": {
        "label": "Company Brain Brief (Strategy)",
        "focus": "strategy clarity, positioning, and execution plan",
    },
    "growth": {
        "label": "Company Brain Brief (Growth Plan)",
        "focus": "go-to-market, distribution, and measurable milestones",
    },
}

EXTERNAL_SOURCE_ALLOWLIST = [
    "linkedin.com/company",
    "crunchbase.com/organization",
    "x.com",
    "twitter.com",
    "github.com",
    "medium.com",
    "substack.com",
]

LLM_SCHEMA = {
    "name": "company_brain_brief",
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "executive_summary": {"type": "array", "items": {"type": "string"}},
            "positioning": {"type": "string"},
            "offer_services": {"type": "array", "items": {"type": "string"}},
            "target_audience": {"type": "string"},
            "proof": {"type": "array", "items": {"type": "string"}},
            "narrative": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "Problem": {"type": "string"},
                    "Solution": {"type": "string"},
                    "Why Now": {"type": "string"},
                    "Market Size": {"type": "string"},
                    "Business Model": {"type": "string"},
                    "Go-to-Market": {"type": "string"},
                    "Moat": {"type": "string"},
                    "Traction": {"type": "string"},
                    "Ask": {"type": "string"},
                },
                "required": [
                    "Problem",
                    "Solution",
                    "Why Now",
                    "Market Size",
                    "Business Model",
                    "Go-to-Market",
                    "Moat",
                    "Traction",
                    "Ask",
                ],
            },
            "use_of_funds": {"type": "array", "items": {"type": "string"}},
            "metrics": {"type": "array", "items": {"type": "string"}},
            "gaps": {"type": "array", "items": {"type": "string"}},
            "deck_outline": {"type": "array", "items": {"type": "string"}},
            "brain_pick_prompts": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "executive_summary",
            "positioning",
            "offer_services",
            "target_audience",
            "proof",
            "narrative",
            "use_of_funds",
            "metrics",
            "gaps",
            "deck_outline",
            "brain_pick_prompts",
        ],
    },
}

ARTIFACTS = [
    {
        "key": "brain",
        "title": "Company Brain Brief",
        "filename": "Company_Brain_Brief",
        "mode": "founder",
    },
    {
        "key": "fundraise",
        "title": "Fundraise Memo",
        "filename": "Fundraise_Memo",
        "mode": "fundraise",
    },
    {
        "key": "growth",
        "title": "90-Day Growth Plan",
        "filename": "Growth_Plan_90_Days",
        "mode": "growth",
    },
]


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def ensure_dirs():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    if not LOG_PATH.exists():
        LOG_PATH.write_text("", encoding="utf-8")


def log_event(obj):
    obj = dict(obj)
    obj["id"] = obj.get("id") or str(uuid.uuid4())
    obj["ts"] = obj.get("ts") or now_iso()
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    return obj


def load_api_key():
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        return key.strip()
    for path in [RUNTIME_DIR / "secret.env", BASE_DIR / ".env"]:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "OPENAI_API_KEY":
                return v.strip().strip('"').strip("'")
    return None


def is_public_host(host):
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip = info[4][0]
            ip_obj = ipaddress.ip_address(ip)
            if not (ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local):
                return True
        return False
    except Exception:
        return False


def fetch_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only http/https URLs are allowed.")
    if not parsed.netloc:
        raise ValueError("Invalid URL.")
    if not is_public_host(parsed.netloc):
        raise ValueError("Blocked URL.")
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def normalize_input_url(raw):
    raw = (raw or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    if parsed.scheme:
        return raw
    return f"https://{raw}"


class SimpleHTMLExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_script = False
        self.in_style = False
        self.in_a = False
        self.current_tag = None
        self.current_text = []
        self.current_link_chars = 0
        self.text_blocks = []
        self.links = []
        self.title = ""
        self.in_title = False
        self.meta_description = ""

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.in_script = True
        if tag == "style":
            self.in_style = True
        if tag == "a":
            self.in_a = True
        if tag in {"h1", "h2", "h3", "p", "li"}:
            self.current_tag = tag
            self.current_text = []
            self.current_link_chars = 0
        if tag == "title":
            self.in_title = True
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
        if tag == "meta":
            attrs_dict = dict(attrs)
            if attrs_dict.get("name", "").lower() == "description" and attrs_dict.get("content"):
                self.meta_description = attrs_dict["content"]

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_script = False
        if tag == "style":
            self.in_style = False
        if tag == "a":
            self.in_a = False
        if tag == "title":
            self.in_title = False
        if tag == self.current_tag:
            text = " ".join(self.current_text).strip()
            if text:
                link_density = 0.0
                if len(text) > 0:
                    link_density = self.current_link_chars / max(len(text), 1)
                self.text_blocks.append(
                    {
                        "tag": self.current_tag,
                        "text": text,
                        "link_density": link_density,
                    }
                )
            self.current_tag = None

    def handle_data(self, data):
        if self.in_script or self.in_style:
            return
        text = data.strip()
        if not text:
            return
        if self.in_title:
            self.title += (" " + text).strip()
            return
        if self.current_tag in {"h1", "h2", "h3", "p", "li"}:
            self.current_text.append(text)
            if self.in_a:
                self.current_link_chars += len(text)


def normalize_url(base, href):
    if href.startswith("mailto:") or href.startswith("tel:"):
        return None
    return urljoin(base, href)


def pick_candidate_urls(base_url, links):
    parsed = urlparse(base_url)
    domain = parsed.netloc
    keywords = ["about", "pricing", "services", "product", "company", "team", "contact", "faq"]
    candidates = []
    for href in links:
        url = normalize_url(base_url, href)
        if not url:
            continue
        p = urlparse(url)
        if p.netloc != domain:
            continue
        if any(k in (p.path or "").lower() for k in keywords):
            candidates.append(url)
    unique = []
    seen = set()
    for u in [base_url] + candidates:
        if u not in seen:
            unique.append(u)
            seen.add(u)
        if len(unique) >= MAX_PAGES:
            break
    return unique


def parse_extra_sources(raw):
    if not raw:
        return []
    parts = re.split(r"[\n,]+", raw)
    urls = []
    for p in parts:
        u = normalize_input_url(p.strip())
        if u:
            urls.append(u)
    return urls


def pick_external_sources(links, base_domain):
    picks = []
    for href in links:
        url = normalize_url(f"https://{base_domain}", href)
        if not url:
            continue
        p = urlparse(url)
        if p.netloc == base_domain:
            continue
        path = f"{p.netloc}{p.path}".lower()
        if any(k in path for k in EXTERNAL_SOURCE_ALLOWLIST):
            picks.append(url)
    unique = []
    seen = set()
    for u in picks:
        if u not in seen:
            unique.append(u)
            seen.add(u)
        if len(unique) >= 3:
            break
    return unique


def extract_site_text(url, extra_sources=None, include_external=False):
    html_doc = fetch_url(url)
    parser = SimpleHTMLExtractor()
    parser.feed(html_doc)
    urls = pick_candidate_urls(url, parser.links)
    base_domain = urlparse(url).netloc
    if include_external:
        urls += pick_external_sources(parser.links, base_domain)
    if extra_sources:
        urls += extra_sources
    urls = dedupe_urls(urls)
    blocks = []
    meta = {"title": parser.title.strip(), "description": parser.meta_description.strip()}
    for u in urls:
        try:
            doc = fetch_url(u)
            p = SimpleHTMLExtractor()
            p.feed(doc)
            if not meta["title"] and p.title:
                meta["title"] = p.title.strip()
            if not meta["description"] and p.meta_description:
                meta["description"] = p.meta_description.strip()
            for b in p.text_blocks:
                blocks.append({"text": b["text"], "tag": b["tag"], "link_density": b["link_density"], "source": u})
        except Exception:
            continue
    return blocks, meta


def dedupe_urls(urls):
    unique = []
    seen = set()
    for u in urls:
        if u not in seen:
            unique.append(u)
            seen.add(u)
    return unique


NAV_KEYWORDS = {
    "home",
    "about",
    "services",
    "pricing",
    "contact",
    "careers",
    "blog",
    "login",
    "signup",
    "sign up",
    "sign in",
    "privacy",
    "terms",
}


def is_noise(text, tag, link_density):
    t = text.strip()
    lower = t.lower()
    if len(t) < 35 and tag not in {"h1", "h2"}:
        return True
    if link_density > 0.4:
        return True
    letters = [c for c in t if c.isalpha()]
    if letters:
        upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
        if upper_ratio > 0.7 and len(t) < 200:
            return True
    if sum(1 for k in NAV_KEYWORDS if k in lower) >= 3:
        return True
    if "|" in t or "•" in t:
        if len(t) < 80:
            return True
    if lower.startswith("©") or "all rights reserved" in lower:
        return True
    return False


def clean_blocks(blocks):
    cleaned = []
    seen = set()
    for b in blocks:
        text = re.sub(r"\s+", " ", b["text"]).strip()
        key = re.sub(r"[^a-z0-9]+", "", text.lower())
        if not text or key in seen:
            continue
        if is_noise(text, b.get("tag"), b.get("link_density", 0)):
            continue
        seen.add(key)
        cleaned.append({**b, "text": text})
    return cleaned


def sentence_split(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def build_snapshot(blocks, limit=5):
    scored = []
    for b in blocks:
        weight = 3 if b.get("tag") in {"h1", "h2"} else 2 if b.get("tag") == "h3" else 1
        score = weight * min(len(b["text"]), 200)
        scored.append((score, b["text"]))
    scored.sort(reverse=True, key=lambda x: x[0])
    out = []
    seen = set()
    for _, text in scored:
        for s in sentence_split(text):
            if len(s) < 30:
                continue
            key = s.lower()
            if key in seen:
                continue
            out.append(s)
            seen.add(key)
            if len(out) >= limit:
                return out
    return out or ["No clear summary found from the site."]


def pick_sentence(blocks, keywords):
    for b in blocks:
        for s in sentence_split(b["text"]):
            lower = s.lower()
            if any(k in lower for k in keywords):
                return s
    return None


def compact_site_text(blocks, limit_chars=6000):
    scored = []
    for b in blocks:
        weight = 3 if b.get("tag") in {"h1", "h2"} else 2 if b.get("tag") == "h3" else 1
        score = weight * min(len(b["text"]), 200)
        scored.append((score, b["text"]))
    scored.sort(reverse=True, key=lambda x: x[0])
    out = []
    total = 0
    for _, text in scored:
        if total + len(text) > limit_chars:
            continue
        out.append(text)
        total += len(text)
        if total >= limit_chars:
            break
    return "\n".join(out[:40])


def build_evidence(blocks, limit=12):
    scored = []
    seen = set()
    for b in blocks:
        weight = 3 if b.get("tag") in {"h1", "h2"} else 2 if b.get("tag") == "h3" else 1
        for s in sentence_split(b["text"]):
            if len(s) < 40 or len(s) > 260:
                continue
            key = re.sub(r"[^a-z0-9]+", "", s.lower())
            if key in seen:
                continue
            seen.add(key)
            score = weight * min(len(s), 200)
            scored.append((score, s, b.get("source")))
    scored.sort(reverse=True, key=lambda x: x[0])
    evidence = []
    for idx, (_, text, source) in enumerate(scored[:limit], start=1):
        evidence.append({"id": f"E{idx}", "text": text, "url": source or ""})
    return evidence


def yaml_quote(value):
    return '"' + str(value).replace('"', '\\"') + '"'


def render_markdown_brief(
    company_name,
    website,
    stage,
    generated_on,
    sources,
    readiness,
    summary,
    positioning,
    services,
    audience,
    proof,
    narrative,
    use_of_funds,
    metrics,
    gaps,
    deck_outline,
    prompts,
    evidence,
):
    readiness_label = f"{readiness['level']} ({readiness['signals']})"
    lines = [
        "---",
        f"company_name: {yaml_quote(company_name)}",
        f"website: {yaml_quote(website)}",
        f"stage: {yaml_quote(stage or 'Not specified')}",
        f"generated_on: {yaml_quote(generated_on)}",
        f"readiness: {yaml_quote(readiness_label)}",
        "sources:",
    ]
    for src in sources:
        lines.append(f"  - {yaml_quote(src)}")
    lines.append("---")
    lines.append("")
    lines.append("# Executive Summary (evidence-grounded)")
    for item in summary or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("# Business DNA (from evidence)")
    lines.append("## Positioning")
    lines.append(positioning[0] if positioning else "Unknown — add details.")
    lines.append("")
    lines.append("## Offer / Services")
    for item in services or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Target Audience")
    lines.append(audience[0] if audience else "Unknown — add details.")
    lines.append("")
    lines.append("## Proof / Traction")
    for item in proof or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("# Founder Narrative Spine (fill‑in)")
    for key in [
        "Problem",
        "Solution",
        "Why Now",
        "Market Size",
        "Business Model",
        "Go-to-Market",
        "Moat",
        "Traction",
        "Ask",
    ]:
        value = narrative.get(key) if isinstance(narrative, dict) else None
        if isinstance(value, list):
            value = value[0] if value else ""
        lines.append(f"- **{key}:** {value or 'Unknown — add details.'}")
    lines.append("")
    lines.append("# Milestones + Use of Funds")
    for item in use_of_funds or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("# Investor‑Ready Metrics")
    for item in metrics or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("# Gaps & Unknowns")
    for item in gaps or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("# Brain‑Pick Prompts")
    for item in prompts or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("# Deck Outline")
    for item in deck_outline or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("# Evidence Quotes")
    if not evidence:
        lines.append("- No evidence extracted.")
    else:
        for item in evidence:
            suffix = f" ({item['url']})" if item.get("url") else ""
            lines.append(f"- [{item['id']}] {item['text']}{suffix}")
    lines.append("")
    return "\n".join(lines)


def render_markdown_fundraise(
    company_name,
    website,
    stage,
    generated_on,
    readiness,
    summary,
    positioning,
    proof,
    narrative,
    use_of_funds,
    metrics,
    gaps,
    evidence,
):
    lines = [
        f"# {company_name} — Fundraise Memo",
        f"- Website: {website}",
        f"- Stage: {stage or 'Not specified'}",
        f"- Generated: {generated_on}",
        f"- Readiness: {readiness['level']} ({readiness['signals']})",
        "",
        "## Executive Summary",
    ]
    for item in summary or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Positioning (from evidence)")
    lines.append(positioning[0] if positioning else "Unknown — add details.")
    lines.append("")
    lines.append("## Investment Highlights")
    for item in proof or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Fundraise Narrative Spine")
    for key in [
        "Problem",
        "Solution",
        "Why Now",
        "Market Size",
        "Business Model",
        "Go-to-Market",
        "Moat",
        "Traction",
        "Ask",
    ]:
        value = narrative.get(key) if isinstance(narrative, dict) else None
        if isinstance(value, list):
            value = value[0] if value else ""
        lines.append(f"- **{key}:** {value or 'Unknown — add details.'}")
    lines.append("")
    lines.append("## Use of Funds + Milestones")
    for item in use_of_funds or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Investor Metrics to Track")
    for item in metrics or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Gaps & Unknowns")
    for item in gaps or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Evidence Quotes")
    if not evidence:
        lines.append("- No evidence extracted.")
    else:
        for item in evidence:
            suffix = f" ({item['url']})" if item.get("url") else ""
            lines.append(f"- [{item['id']}] {item['text']}{suffix}")
    lines.append("")
    return "\n".join(lines)


def render_markdown_growth(
    company_name,
    website,
    stage,
    generated_on,
    summary,
    audience,
    narrative,
    use_of_funds,
    metrics,
    prompts,
):
    lines = [
        f"# {company_name} — 90-Day Growth Plan",
        f"- Website: {website}",
        f"- Stage: {stage or 'Not specified'}",
        f"- Generated: {generated_on}",
        "",
        "## Executive Summary",
    ]
    for item in summary or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Target Customer")
    lines.append(audience[0] if audience else "Unknown — add details.")
    lines.append("")
    lines.append("## 90-Day Objectives")
    for item in use_of_funds or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Go-to-Market Hypotheses")
    for item in prompts or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Metrics Scoreboard")
    for item in metrics or ["Unknown — add details."]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Narrative Spine (for alignment)")
    for key in ["Problem", "Solution", "Go-to-Market", "Traction"]:
        value = narrative.get(key) if isinstance(narrative, dict) else None
        if isinstance(value, list):
            value = value[0] if value else ""
        lines.append(f"- **{key}:** {value or 'Unknown — add details.'}")
    lines.append("")
    return "\n".join(lines)


def extract_positioning(blocks, meta):
    candidates = []
    if meta.get("description"):
        candidates.append(meta["description"])
    for b in blocks:
        t = b["text"]
        lower = t.lower()
        if any(p in lower for p in ["is a", "we are", "we help", "we build", "we provide", "solutions", "studio", "agency", "platform"]):
            candidates.append(t)
    return candidates[:4]


def extract_services(blocks):
    services = []
    for b in blocks:
        if b.get("tag") == "li" and 3 < len(b["text"]) < 80:
            services.append(b["text"])
    return services[:8]


def extract_audience(blocks):
    aud = []
    for b in blocks:
        t = b["text"]
        lower = t.lower()
        if any(p in lower for p in ["for ", "serving", "helping", "brands", "teams", "businesses", "founders"]):
            aud.append(t)
    return aud[:4]


def extract_proof(blocks):
    proof = []
    for b in blocks:
        t = b["text"]
        if re.search(r"\d", t) or "$" in t or "%" in t or "clients" in t.lower():
            proof.append(t)
    return proof[:4]


def infer_gaps(positioning, services, audience, proof):
    gaps = []
    if not positioning:
        gaps.append("Clear positioning statement (who you are and what you do).")
    if not services:
        gaps.append("Explicit list of services or product features.")
    if not audience:
        gaps.append("Target customer definition (who buys, why now).")
    if not proof:
        gaps.append("Traction / proof (metrics, customers, revenue, growth).")
    gaps.append("Fundraise ask (how much, for what milestones).")
    return gaps[:6]


def build_metrics(stage):
    if not stage:
        return [
            "ARR / MRR (and growth rate)",
            "Gross margin (or unit economics)",
            "Activation → Retention",
            "CAC payback or Magic Number",
        ]
    base = [
        "ARR / MRR (and growth rate)",
        "Gross margin (or unit economics)",
        "Activation → Retention",
        "CAC payback or Magic Number",
    ]
    if stage.lower().startswith("pre"):
        base.extend(
            [
                "Design partners / LOIs",
                "Pipeline value (qualified)",
                "Waitlist or pre‑orders",
                "Pilot conversion rate",
            ]
        )
    elif stage.lower().startswith("seed"):
        base.extend(
            [
                "Revenue growth rate (MoM)",
                "NRR / Expansion",
                "Churn (logo + revenue)",
                "Payback period",
            ]
        )
    else:
        base.extend(
            [
                "NRR / Expansion",
                "Payback period",
                "Sales efficiency (LTV/CAC)",
                "Pipeline coverage",
            ]
        )
    return base


def build_use_of_funds(stage):
    if not stage:
        return [
            "Define the smallest fundable milestone",
            "Validate pricing + positioning",
            "Prove one repeatable acquisition channel",
            "Ship MVP or v1 product",
        ]
    if stage.lower().startswith("pre"):
        return [
            "Ship MVP or v1 product",
            "Convert 3–5 design partners",
            "Validate pricing + positioning",
            "Prove distribution channel",
        ]
    if stage.lower().startswith("seed"):
        return [
            "Scale GTM experiments",
            "Expand team (eng + growth)",
            "Prove repeatable acquisition",
            "Increase retention / expansion",
        ]
    return [
        "Scale revenue engine",
        "Expand product lines",
        "International or vertical expansion",
        "Improve gross margins",
    ]


def compute_readiness(positioning, services, audience, proof, notes):
    signals = sum(
        1
        for v in [positioning, services, audience, proof, [notes] if notes else []]
        if v
    )
    if signals <= 1:
        level = "Low"
    elif signals <= 3:
        level = "Medium"
    else:
        level = "High"
    return {"level": level, "signals": f"{signals}/5"}


def build_narrative(blocks, positioning, services, audience, proof, notes):
    problem = pick_sentence(blocks, ["problem", "pain", "challenge", "friction"])
    solution = positioning[0] if positioning else None
    traction = proof[0] if proof else None
    audience_line = audience[0] if audience else None
    return {
        "Problem": [problem or "Define the painful, costly problem (who feels it, how often)."],
        "Solution": [solution or "Describe the product in one sentence."],
        "Why Now": ["What changed in the market to make this urgent now?"],
        "Market Size": ["TAM → SAM → SOM with a bottom‑up sanity check."],
        "Business Model": ["Pricing + how revenue scales (ACV, margins)."],
        "Go-to-Market": [audience_line or "How you acquire buyers (channel + motion)."],
        "Moat": ["What you can win that others can’t (data, workflow, cost)."],
        "Traction": [traction or "Show proof: revenue, pilots, waitlist, usage."],
        "Ask": [notes or "How much are you raising and for which milestones?"],
    }


def build_llm_prompt(mode_key, payload):
    mode = LLM_MODES.get(mode_key, LLM_MODES["fundraise"])
    evidence_lines = "\n".join(
        [f"{e['id']} | {e['url']} | {e['text']}" for e in payload.get("evidence", [])]
    )
    return f"""You are a product strategist. Output JSON only.
Mode: {mode["label"]}. Focus: {mode["focus"]}.
Use the evidence below. Every statement should cite evidence IDs in square brackets (e.g., [E1][E3]).
If something is unknown, write "Unknown — add details." without citations.

Return a JSON object with these keys:
- executive_summary (array of 3-5 short bullets)
- positioning (string, 1-2 sentences)
- offer_services (array)
- target_audience (string, 1-2 sentences)
- proof (array)
- narrative (object with keys: Problem, Solution, Why Now, Market Size, Business Model, Go-to-Market, Moat, Traction, Ask)
- use_of_funds (array)
- metrics (array)
- gaps (array)
- deck_outline (array)
- brain_pick_prompts (array)

Website URL: {payload["url"]}
Stage: {payload["stage"] or "Not specified"}
Founder notes: {payload["notes"] or "Not provided"}

Evidence list (ID | url | quote):
{evidence_lines}

Site text (truncated for context only):
{payload["site_text"]}
"""


def extract_output_text(resp_json):
    texts = []
    for item in resp_json.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                texts.append(content.get("text", ""))
    return "\n".join(texts).strip()


def parse_json_from_text(text):
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                return None
    return None


def build_text_format(model):
    if model.startswith("gpt-4o-mini") or model.startswith("gpt-4o-2024"):
        return {"type": "json_schema", "json_schema": {**LLM_SCHEMA, "strict": True}}
    return {"type": "json_object"}


def _openai_request(api_key, model, prompt, text_format):
    payload = {
        "model": model,
        "input": prompt,
        "temperature": 0.2,
        "max_output_tokens": 1200,
        "text": {"format": text_format},
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    req = Request(OPENAI_API_URL, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with urlopen(req, timeout=TIMEOUT + 10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = extract_output_text(data)
        return parse_json_from_text(text), None, None
    except HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8")
        except Exception:
            body = ""
        detail = f"{e.code}"
        if body:
            try:
                payload = json.loads(body)
                detail = f"{e.code} {payload.get('error', {}).get('message', '')}".strip()
            except Exception:
                detail = f"{e.code} {body[:200]}".strip()
        return None, f"OpenAI API error: {detail}", e.code
    except URLError:
        return None, "OpenAI API connection error", None
    except Exception:
        return None, "OpenAI API error", None


def call_openai_enhance(api_key, model, prompt):
    primary_format = build_text_format(model)
    formats = [primary_format]
    if primary_format.get("type") == "json_schema":
        formats.append({"type": "json_object"})
    last_error = None
    for fmt in formats:
        data, err, code = _openai_request(api_key, model, prompt, fmt)
        if data:
            return data, None
        last_error = err
        if code == 400 and fmt.get("type") == "json_schema":
            continue
        break
    return None, last_error or "OpenAI API error"


def coerce_list(value):
    if value is None:
        return None
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    if isinstance(value, str):
        return [value]
    return None


def apply_llm_overrides(
    llm_data,
    snapshot,
    positioning,
    services,
    audience,
    proof,
    gaps,
    narrative,
    use_of_funds,
    metrics,
    deck_outline,
    prompts,
):
    if not llm_data:
        return snapshot, positioning, services, audience, proof, gaps, narrative, use_of_funds, metrics, deck_outline, prompts
    executive = coerce_list(llm_data.get("executive_summary"))
    if executive:
        snapshot = executive
    pos = llm_data.get("positioning")
    if isinstance(pos, str) and pos.strip():
        positioning = [pos.strip()]
    offer = coerce_list(llm_data.get("offer_services"))
    if offer:
        services = offer
    ta = llm_data.get("target_audience")
    if isinstance(ta, str) and ta.strip():
        audience = [ta.strip()]
    pr = coerce_list(llm_data.get("proof"))
    if pr:
        proof = pr
    gg = coerce_list(llm_data.get("gaps"))
    if gg:
        gaps = gg
    nar = llm_data.get("narrative")
    if isinstance(nar, dict):
        narrative = nar
    uof = coerce_list(llm_data.get("use_of_funds"))
    if uof:
        use_of_funds = uof
    met = coerce_list(llm_data.get("metrics"))
    if met:
        metrics = met
    deck = coerce_list(llm_data.get("deck_outline"))
    if deck:
        deck_outline = deck
    bp = coerce_list(llm_data.get("brain_pick_prompts"))
    if bp:
        prompts = bp
    return snapshot, positioning, services, audience, proof, gaps, narrative, use_of_funds, metrics, deck_outline, prompts


def build_questions():
    return [
        "What is the single most painful problem you solve?",
        "Who is the exact buyer, and why now?",
        "What proof shows repeatable demand?",
        "What is the core distribution advantage?",
        "What do you believe that competitors don’t?",
        "What is your 12‑month proof plan?",
        "What is the smallest fundable milestone?",
    ]


def build_one_pager(snapshot, notes, stage):
    return {
        "Company Snapshot": snapshot,
        "Stage": [stage] if stage else ["Not specified"],
        "Founder Notes": [notes] if notes else ["Not provided"],
        "Problem": ["(Write 1–2 sentences on the core pain)"],
        "Solution": ["(Write 1–2 sentences on the product)"],
        "Target Buyer": ["(Who buys, why now)"],
        "Business Model": ["(Pricing + why it scales)"],
        "Go‑to‑Market": ["(Acquisition channel + motion)"],
        "Moat": ["(Why you win)"],
        "Traction": ["(Add metrics or proof)"],
        "Ask": ["(What are you raising for and how much?)"],
    }


def build_deck_outline():
    return [
        "1. Title (name + tagline)",
        "2. Problem (who feels it, how often)",
        "3. Solution (what you built)",
        "4. Why Now (market timing)",
        "5. Market Size (TAM/SAM/SOM)",
        "6. Product (demo or screenshots)",
        "7. Traction (metrics, proof)",
        "8. Business Model (pricing + scalability)",
        "9. Go‑to‑Market",
        "10. Competition & Differentiation",
        "11. Team",
        "12. Ask + Use of Funds",
    ]


def html_section(title, items):
    out = [f"<section class=\"block\"><h2>{html.escape(title)}</h2>"]
    if isinstance(items, list):
        out.append("<ul>")
        for i in items:
            out.append(f"<li>{html.escape(str(i))}</li>")
        out.append("</ul>")
    elif isinstance(items, dict):
        for k, v in items.items():
            out.append(f"<h3>{html.escape(k)}</h3>")
            out.append("<ul>")
            for i in v:
                out.append(f"<li>{html.escape(str(i))}</li>")
            out.append("</ul>")
    else:
        out.append(f"<p>{html.escape(str(items))}</p>")
    out.append("</section>")
    return "\n".join(out)


def render_fallback_html(md_text, company_name):
    css = (UI_DIR / "pack.css").read_text(encoding="utf-8")
    body = html.escape(md_text)
    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>{html.escape(company_name)} — Company Brain Brief</title>
  <style>{css}</style>
</head>
<body>
  <pre>{body}</pre>
</body>
</html>"""


def try_pandoc(md_path, pdf_path, html_path):
    pandoc = which("pandoc")
    if not pandoc:
        return False, False
    subprocess.run([pandoc, str(md_path), "-o", str(pdf_path)], check=False)
    subprocess.run([pandoc, str(md_path), "-o", str(html_path)], check=False)
    return pdf_path.exists(), html_path.exists()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload, content_type="application/json"):
        body = payload if isinstance(payload, (bytes, bytearray)) else json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in {"/", "/index.html"}:
            content = (UI_DIR / "index.html").read_text(encoding="utf-8")
            self._send(200, content.encode("utf-8"), "text/html; charset=utf-8")
            return
        if parsed.path == "/app.js":
            content = (UI_DIR / "app.js").read_text(encoding="utf-8")
            self._send(200, content.encode("utf-8"), "application/javascript; charset=utf-8")
            return
        if parsed.path == "/style.css":
            content = (UI_DIR / "style.css").read_text(encoding="utf-8")
            self._send(200, content.encode("utf-8"), "text/css; charset=utf-8")
            return
        if parsed.path == "/assets/logo.svg":
            content = (UI_DIR / "assets" / "logo.svg").read_text(encoding="utf-8")
            self._send(200, content.encode("utf-8"), "image/svg+xml")
            return
        if parsed.path.startswith("/output/"):
            fname = parsed.path.replace("/output/", "")
            target = OUTPUT_DIR / fname
            if not target.exists():
                self._send(404, {"error": "not found"})
                return
            content = target.read_bytes()
            if target.suffix == ".pdf":
                ctype = "application/pdf"
            elif target.suffix == ".md":
                ctype = "text/markdown; charset=utf-8"
            else:
                ctype = "text/html; charset=utf-8"
            self._send(200, content, ctype)
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/generate":
            data = self._read_json()
            url = normalize_input_url(data.get("url"))
            notes = (data.get("notes") or "").strip()
            stage = (data.get("stage") or "").strip()
            model = (data.get("model") or DEFAULT_MODEL).strip()
            mode = (data.get("mode") or "fundraise").strip()
            enhance = bool(data.get("enhance", True))
            extra_sources = parse_extra_sources(data.get("extra_sources") or "")
            include_external = bool(data.get("include_external", True))
            if not url:
                self._send(400, {"error": "Please enter a website URL."})
                return
            job_id = uuid.uuid4().hex
            try:
                blocks, meta = extract_site_text(url, extra_sources=extra_sources, include_external=include_external)
                blocks = clean_blocks(blocks)
                snapshot = build_snapshot(blocks)
                if meta.get("description") and meta["description"] not in snapshot:
                    snapshot = [meta["description"]] + snapshot
                    snapshot = snapshot[:5]
                positioning = extract_positioning(blocks, meta)
                services = extract_services(blocks)
                audience = extract_audience(blocks)
                proof = extract_proof(blocks)
                gaps = infer_gaps(positioning, services, audience, proof)
                questions = build_questions()
                deck_outline = build_deck_outline()
                metrics = build_metrics(stage)
                narrative = build_narrative(blocks, positioning, services, audience, proof, notes)
                use_of_funds = build_use_of_funds(stage)
                readiness = compute_readiness(positioning, services, audience, proof, notes)
                evidence = build_evidence(blocks)
                sources = sorted({b.get("source") for b in blocks if b.get("source")}) or [url]
                llm_used = False
                llm_note = None
                artifact_outputs = {}
                api_key = load_api_key()
                if enhance:
                    if api_key:
                        payload = {
                            "url": url,
                            "stage": stage,
                            "notes": notes,
                            "snapshot": snapshot,
                            "positioning": positioning,
                            "services": services,
                            "audience": audience,
                            "proof": proof,
                            "site_text": compact_site_text(blocks),
                            "evidence": evidence,
                        }
                        primary_mode = mode if mode in LLM_MODES else "founder"
                        for artifact in ARTIFACTS:
                            mode_key = primary_mode if artifact["key"] == "brain" else artifact["mode"]
                            prompt = build_llm_prompt(mode_key, payload)
                            llm_data, llm_error = call_openai_enhance(api_key, model, prompt)
                            if llm_data:
                                (
                                    a_snapshot,
                                    a_positioning,
                                    a_services,
                                    a_audience,
                                    a_proof,
                                    a_gaps,
                                    a_narrative,
                                    a_use_of_funds,
                                    a_metrics,
                                    a_deck_outline,
                                    a_questions,
                                ) = apply_llm_overrides(
                                    llm_data,
                                    snapshot,
                                    positioning,
                                    services,
                                    audience,
                                    proof,
                                    gaps,
                                    narrative,
                                    use_of_funds,
                                    metrics,
                                    deck_outline,
                                    questions,
                                )
                                artifact_outputs[artifact["key"]] = {
                                    "snapshot": a_snapshot,
                                    "positioning": a_positioning,
                                    "services": a_services,
                                    "audience": a_audience,
                                    "proof": a_proof,
                                    "gaps": a_gaps,
                                    "narrative": a_narrative,
                                    "use_of_funds": a_use_of_funds,
                                    "metrics": a_metrics,
                                    "deck_outline": a_deck_outline,
                                    "questions": a_questions,
                                }
                                llm_used = True
                            else:
                                llm_note = llm_error or "LLM enhancement failed."
                        if artifact_outputs:
                            readiness = compute_readiness(
                                artifact_outputs.get("brain", {}).get("positioning", positioning),
                                artifact_outputs.get("brain", {}).get("services", services),
                                artifact_outputs.get("brain", {}).get("audience", audience),
                                artifact_outputs.get("brain", {}).get("proof", proof),
                                notes,
                            )
                    else:
                        llm_note = "LLM enhancement skipped (no API key)."
                company_name = (meta.get("title") or urlparse(url).netloc.replace("www.", "")).strip()
                generated_on = time.strftime("%B %d, %Y")
                downloads = []
                outputs = {}
                for artifact in ARTIFACTS:
                    data = {
                        "snapshot": snapshot,
                        "positioning": positioning,
                        "services": services,
                        "audience": audience,
                        "proof": proof,
                        "gaps": gaps,
                        "narrative": narrative,
                        "use_of_funds": use_of_funds,
                        "metrics": metrics,
                        "deck_outline": deck_outline,
                        "questions": questions,
                    }
                    if enhance and api_key and artifact_outputs:
                        data.update(artifact_outputs.get(artifact["key"], {}))
                    if artifact["key"] == "brain":
                        md_out = render_markdown_brief(
                            company_name,
                            url,
                            stage,
                            generated_on,
                            sources,
                            readiness,
                            data["snapshot"],
                            data["positioning"],
                            data["services"],
                            data["audience"],
                            data["proof"],
                            data["narrative"],
                            data["use_of_funds"],
                            data["metrics"],
                            data["gaps"],
                            data["deck_outline"],
                            data["questions"],
                            evidence,
                        )
                    elif artifact["key"] == "fundraise":
                        md_out = render_markdown_fundraise(
                            company_name,
                            url,
                            stage,
                            generated_on,
                            readiness,
                            data["snapshot"],
                            data["positioning"],
                            data["proof"],
                            data["narrative"],
                            data["use_of_funds"],
                            data["metrics"],
                            data["gaps"],
                            evidence,
                        )
                    else:
                        md_out = render_markdown_growth(
                            company_name,
                            url,
                            stage,
                            generated_on,
                            data["snapshot"],
                            data["audience"],
                            data["narrative"],
                            data["use_of_funds"],
                            data["metrics"],
                            data["questions"],
                        )
                    md_path = OUTPUT_DIR / f"{job_id}_{artifact['filename']}.md"
                    md_path.write_text(md_out, encoding="utf-8")
                    html_path = OUTPUT_DIR / f"{job_id}_{artifact['filename']}.html"
                    pdf_path = OUTPUT_DIR / f"{job_id}_{artifact['filename']}.pdf"
                    has_pdf, has_html = try_pandoc(md_path, pdf_path, html_path)
                    if not has_html:
                        html_out = render_fallback_html(md_out, company_name)
                        html_path.write_text(html_out, encoding="utf-8")
                    outputs[artifact["key"]] = {
                        "md": str(md_path.name),
                        "html": str(html_path.name),
                        "pdf": str(pdf_path.name) if has_pdf else None,
                    }
                    downloads.append({"label": f"{artifact['title']} (Markdown)", "url": f"/output/{md_path.name}"})
                    if has_pdf:
                        downloads.append({"label": f"{artifact['title']} (PDF)", "url": f"/output/{pdf_path.name}"})
                    if html_path.exists():
                        downloads.append({"label": f"{artifact['title']} (HTML)", "url": f"/output/{html_path.name}"})
                log_event(
                    {
                        "type": "job",
                        "url": url,
                        "stage": stage,
                        "notes": notes,
                        "extra_sources": extra_sources,
                        "include_external": include_external,
                        "llm": {"used": llm_used, "model": model, "mode": mode} if enhance else {"used": False},
                        "outputs": outputs,
                    }
                )
                self._send(
                    200,
                    {
                        "job_id": job_id,
                        "snapshot": snapshot,
                        "downloads": downloads,
                        "llm_used": llm_used,
                        "llm_note": llm_note,
                    },
                )
                return
            except Exception as exc:
                error_msg = f"{type(exc).__name__}: {exc}"
                log_event(
                    {
                        "type": "error",
                        "url": url,
                        "stage": stage,
                        "notes": notes,
                        "extra_sources": extra_sources,
                        "include_external": include_external,
                        "error": error_msg,
                    }
                )
                self._send(
                    200,
                    {
                        "error": "Could not generate report. See runtime log for details.",
                        "detail": error_msg,
                    },
                )
                return
        self._send(404, {"error": "not found"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    ensure_dirs()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"ShipFirst {APP_VERSION} running at http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()

"""Fresh Indian news about documents (Aadhaar, PAN, ITR, exam forms, bank statements...) that one of our
tools helps with. Owner, 14 Dec 2026: the non-proven reel of the day is about current news when there is some.

Source: Google News RSS for India (free, no key). Only well-known outlets are used, only news from the last
two days, and the reel may state only what the headline says.
"""
import html
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import requests

from . import claude, store

QUERIES = ["Aadhaar", "UIDAI", "PAN card", "income tax return ITR", "DigiLocker",
           "exam application form", "EPFO", "passport seva", "voter ID card", "bank statement"]
TRUSTED = ["the hindu", "indian express", "hindustan times", "times of india", "ndtv", "economic times",
           "livemint", "mint", "business standard", "moneycontrol", "financial express", "india today",
           "news18", "zee business", "business today", "cnbctv18", "deccan herald", "press information bureau",
           "pib", "the print", "theprint", "dna india", "abp live", "aaj tak", "jagran"]
MAX_AGE_H = 48


def fetch(queries=QUERIES, max_age_h=MAX_AGE_H):
    """Recent headlines from trusted Indian outlets, newest first."""
    seen, items = set(), []
    for q in queries:
        url = f"https://news.google.com/rss/search?q={quote_plus(q + ' when:2d')}&hl=en-IN&gl=IN&ceid=IN:en"
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0 reelbot"})
            root = ET.fromstring(r.content)
        except Exception as e:                       # one bad feed never stops the reel
            print(f"news: {q}: {type(e).__name__}")
            continue
        for it in root.iter("item"):
            src = it.find("source")
            source = (src.text or "").strip() if src is not None else ""
            title = html.unescape(it.findtext("title") or "").strip()
            if source and title.endswith(" - " + source):
                title = title[: -len(source) - 3].strip()
            try:
                age_h = (store.now() - parsedate_to_datetime(it.findtext("pubDate"))).total_seconds() / 3600
            except Exception:
                continue
            key = title.lower()[:80]
            if not title or key in seen or age_h > max_age_h or age_h < 0:
                continue
            if not any(t in source.lower() for t in TRUSTED):
                continue
            seen.add(key)
            items.append({"title": title, "source": source, "link": it.findtext("link") or "",
                          "hours_ago": round(age_h, 1), "query": q})
        time.sleep(1)
    return sorted(items, key=lambda i: i["hours_ago"])[:40]


def pick(cfg, items=None):
    """At most one news item an ordinary Indian must act on, with the tool that helps. None if nothing fits."""
    if not claude.available(cfg):
        return None
    used_list = store.read("news_used", [])
    used = set(used_list)
    recent = "\n".join(f"- {t}" for t in used_list[-6:]) or "- (none)"
    items = [i for i in (items if items is not None else fetch()) if i["title"] not in used]
    if not items:
        print("news: no fresh headlines from trusted outlets")
        return None
    topics = cfg["content"]["topics"]
    tools = "\n".join(f'- {t["id"]}: {t.get("tool", t["title"])} ({t["title"]})' for t in topics)
    heads = "\n".join(f'[{n}] {i["title"]} ({i["source"]}, {i["hours_ago"]} h ago)' for n, i in enumerate(items))
    system = ("You choose news for short Hinglish reels of ilovedocuments.ai, free PDF and image tools for Indians. "
              "Accuracy matters more than reach: a wrong fact in a reel is worse than no reel.")
    prompt = f"""Headlines from the last two days:
{heads}

Our tools:
{tools}

Pick at most ONE headline that:
1. tells ordinary Indians about something they must do, check or prepare with a document or form
   (a new rule, a deadline, a new way to download or update, an exam form opening), and
2. one of our tools genuinely helps with (making a PDF, compressing, resizing a photo, unlocking, converting...).
Skip politics, crime, scams without an action, stock or market news, opinion pieces and anything unclear.
Also skip any headline about the same story as one of our recent news reels, even from another outlet:
{recent}

Rules for what you write:
- "fact": one plain sentence saying ONLY what the headline says. No dates, amounts or rules that are not in it.
- "hook_hinglish": a spoken Hinglish hook (Roman script) built on that fact, under 12 words, no "breaking".
- "hook_en": the same hook in English.
- "angle": 1-2 sentences on how the reel goes from the news to what the viewer should do and the tool.
  Never claim or show that the news process itself needs a document, upload or file the headline does not
  mention (an Aadhaar email or mobile update, for example, needs no documents). If the tool is not part of
  that process, present it as a separate tip ("aur kisi form ke liye...").

Return {{"pick": <number or null>, "tool": "<tool id>", "fact": "...", "hook_hinglish": "...", "hook_en": "...", "angle": "..."}}"""
    try:
        r = claude.ask_json(cfg, system, prompt, max_tokens=700)
    except Exception as e:
        print(f"news: Claude failed: {type(e).__name__}: {str(e)[:200]}")
        return None
    n = r.get("pick")
    if not isinstance(n, int) or not 0 <= n < len(items) or r.get("tool") not in {t["id"] for t in topics}:
        print("news: nothing fits today")
        return None
    item = items[n]
    print(f'news: picked "{item["title"]}" ({item["source"]}, {item["hours_ago"]} h ago) for {r["tool"]}')
    return {"tool": r["tool"], "hook_en": r.get("hook_en", ""), "hook_hinglish": r.get("hook_hinglish", ""),
            "angle": r.get("angle", ""), "fact": r.get("fact", ""), "news": True, **item}


def apply(cfg, plan):
    """Turn the day's non-proven reel into a news reel when a fitting headline exists; else leave the plan."""
    try:
        idea = pick(cfg)
    except Exception as e:                           # news is a bonus: never lose the reel over it
        print(f"news: skipped ({type(e).__name__}: {e})")
        return plan
    if not idea:
        return plan
    return {**plan, "topic": idea["tool"], "idea": idea, "format": "news",
            "reason": plan.get("reason", "") + f'; news from {idea["source"]}: {idea["title"]}'}


def mark_used(idea):
    if idea and idea.get("news"):
        used = store.read("news_used", [])
        store.write("news_used", (used + [idea["title"]])[-200:])

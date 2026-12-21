"""Writes the reel script (scenes, narration, visuals, caption) with Claude, then checks it."""
import re

from . import claude, research, scout, store

SYSTEM = """You write scripts for faceless Instagram Reels (9:16) for {name} ({url}): {tagline}.
Each reel is fast: a new visual every 2-3 seconds, big on-screen text, animated file/upload
graphics, voiceover with word-by-word captions. Viewers decide in the first second whether to skip.
Audience: {audience}
Tone: {tone}
You may only make these product claims: {facts}
Never invent statistics, prices, testimonials or official rules. Sizes used in visuals must be
realistic examples, not promises. Never copy wording from other creators' captions; they are shown
only so you can see which subjects and hooks get attention.
Language: {write_in}"""

FORMATS = {
    "problem_fix": "Show the painful moment (upload rejected), then the fix in 2-3 quick steps, then the result.",
    "three_mistakes": "Three mistakes people make with this task, one scene each, then the easy way.",
    "before_after": "Open on the before/after size reveal, then show how in 2 steps.",
    "myth_buster": "State a common wrong belief about this task, break it, show the right way.",
}

PROMPT = """Write one reel.

Topic: {topic}
Format: {format} - {format_help}
Hook style: {hook_style}  (question | problem | bold_claim | number | how_to)
Spoken length: {lo}-{hi} seconds, about {wlo}-{whi} spoken words in total.

What is working for other creators in this niche right now (studied by our scout; learn the pattern,
never copy their words):
{research}

What our own results have taught us so far:
keep: {keep}
avoid: {avoid}
test next: {tests}

Hooks we used recently (do not repeat them): {recent}

Rules:
- 6 to 8 scenes, each 2-4 seconds of speech. Scene 1 kind "hook". Middle scenes "step" or "point". Last scene "cta".
- The hook names the viewer's exact pain in the first second. No greeting, no "did you know".
- "screen": the big on-screen text, at most 6 words, no emoji, no hashtags.
- "voice": what is spoken in that scene, one short sentence. Numbers and units written the way they are said.
  {voice_rule}
- "emphasis": 1-2 words from "screen" to highlight.
- "visual": an animated graphic for the scene. Use one in at least 3 scenes. Options:
    {{"type": "error", "file": "photo.jpg", "size": "2.4 MB", "message": "File too large. Max 50 KB"}}
    {{"type": "size_drop", "file": "photo.jpg", "from": "2.4 MB", "to": "48 KB"}}
    {{"type": "success", "file": "photo.jpg", "size": "48 KB", "message": "Uploaded"}}
    {{"type": "none"}}
  Sizes are a number plus KB or MB. "message" is at most 5 words.
- "broll" (hook scene only): 2-3 English words describing a stock video for the background,
  for example "stressed student laptop".
- The cta scene's screen text is "{cta}".
- Caption: 2-3 short lines in the same language, a question to invite comments, then the site. Never ask viewers to write a password, Aadhaar/PAN/account number, date of birth or any personal detail in the comments.
  At most {max_tags} hashtags.

Return:
{{"title": "...", "scenes": [{{"kind": "hook", "screen": "...", "voice": "...", {say_field}"emphasis": ["..."],
  "visual": {{"type": "error", "file": "...", "size": "...", "message": "..."}}, "broll": "..."}}],
 "caption": "...", "hashtags": ["#..."]}}"""

STORY_FORMATS = {
    "what_if": 'Open with "What if ...?" and play the idea out over time (labels like DAY 1, WEEK 2), '
               "with one named character who struggles, a small funny or warm twist near the end.",
    "deadline_story": "One named person, a ticking clock (labels are clock times), the upload fails, "
                      "the fix, success with seconds left.",
    "two_friends": "Two friends with the same task: one does it the hard way, one the easy way. Light humour.",
    "explainer": 'Answer one "Why does ...?" question about this task in plain steps, then show the fix.',
    "secret_answer": "Say the verified answer in the very first line, within 2 seconds; it is also the big hook text "
                     "(a contrarian hook knocks down the usual wrong guess and gives the answer in the same line). "
                     "Then make it usable: a real example of exactly what to type, the one wrong guess almost everyone "
                     "tries, and when it applies. Our best reels used this answer.",
    "news": "A fresh-news reel. The hook says the news in plain words (never 'breaking'), then one or two lines on "
            "what it means for the viewer and what they should do now, then show the tool helping with that step. "
            "State only the fact you are given; never invent dates, amounts or rules.",
    "boss_junior": "A boss loses his temper at a junior over a file problem; the junior fixes it in seconds; "
                   "the boss goes quiet and asks how. End on a punchline. English or Indian first names.",
}

STORY_PROMPT = """Write one reel as a low-poly 3D animated short story (like the viral "What if" 3D story reels):
simple 3D characters act out a tiny story while a narrator tells it, with big captions.

Topic: {topic}
Story format: {format} - {format_help}
Hook style: {hook_style}
{answer_text}{idea}Spoken length: {lo}-{hi} seconds, about {wlo}-{whi} spoken words in total.

MAKE IT FUNNY. These are cartoon reels; people share the ones that make them laugh. Use our own recurring cast
(our original characters, never characters from any TV show or film):
{cast}
Our mascot DOCU (a cheerful white PDF page with big eyes, a red heart and "ilovedocuments.ai" printed on it) pops in
by itself on the answer shot and the last shot; do not put Docu in "actors". You may have a character call for it
once ("Docu, help!" / "Docu ne kar diya!") so people remember the page's character.
Pick 1-3 of the cast, keep each one's colour in every shot. Humour comes from a relatable desi moment taken one step
too far: Pappu's confident wrong fix, an over-the-top panic, Sharma Uncle's outburst, a deadpan one-liner from
Chinki, a punchline twist at the end. Keep jokes clean and kind (no insults about looks, caste, religion or gender).
The facts must still be exactly right: the joke is in the people, never in the answer.
If a hook style is "contrarian", open by knocking down the wrong guess almost everyone makes
("X nahi hota" / "it's not X") - that hook got 3-4x the views of the same answer asked as a question.

What is working for other creators in this niche right now (studied by our scout; learn the pattern,
never copy their words):
{research}

What our own results have taught us so far:
keep: {keep}
avoid: {avoid}
test next: {tests}

Hooks we used recently (do not repeat them): {recent}

Story rules:
- 5 or 6 shots, each ONE short spoken sentence (3 to 7 words). The whole reel is {lo} to {hi} seconds,
  so at most {whi} spoken words in total.
  First shot kind "hook", last shot kind "cta", the rest "point". No scene-setting shots: every shot must change something.
- ANSWER FIRST. Our viewers watched only 7 of 20 seconds and most left before the answer (16 Dec 2026), so the
  payoff comes in the first 2 seconds: shot 1 SAYS the answer, the fix or the news itself, and its "screen" text
  SHOWS it in big words (like "e-PAN PASSWORD = PAN + DOB"). Never open on a bare question, a slow build-up or
  "wait for it". A contrarian hook knocks down the wrong guess and gives the answer in the same line. For news,
  the hook is the one thing to do or know, never a teaser such as "5 instructions" or "big update".
- Shots 2-4 make it usable and give a reason to save it: a real example of exactly what to type or do (a text or
  size_drop panel), the one mistake almost everyone makes (Pappu makes it, which is the joke), when it applies.
  Then the tool as the shortcut, then the cta.
- The hook line is spoken AND shown as "screen" text, and it already contains the answer.
- Give the main character an Indian first name. Concrete details beat general statements
  (a time on the clock, a real file size, a specific form).
- The product appears as the turning point of the story, not as an advert. One mention of the site is enough.
- End by telling people to save it for their next form (saves are our strongest signal), and put a comment
  prompt in the caption.

Each shot has:
- "kind", "screen" (hook and cta only need it; at most 8 words; cta screen is "{cta}"), "emphasis" (1-2 words of screen)
- "voice": the narration as it is pronounced. {voice_rule}
  Write it the way a good storyteller SPEAKS, not the way text is read: short sentences, one idea each.
  Put "..." only where a short pause helps, at most twice in the whole reel and never inside the first line. Use contractions and everyday words. Never a list of features in one breath.
- "say": the same line as it should be written in the captions (Roman letters, numbers as digits, ilovedocuments.ai).
- "label": optional short time/place tag shown at the top, like "11:58 PM", "DAY 3", "NEXT MORNING".
- "set": one of park, sunset, night, bedroom, office, exam.
- "camera": one of wide, close, push_in, orbit, low, high. Vary it from shot to shot.
- "actors": 1 to 3 of {{"color": orange|blue|green|red|purple|yellow|teal|pink|grey, "pose": stand|walk|sit|type|sad|cheer|phone|point|panic|wave|yell|talk,
   "tie": true (only for Sharma Uncle),
   "x": -1.3 to 1.3, "look": left|right|camera, "float": {{"text": "2.4 MB", "color": "#ff5a66"}} (optional text floating over the head)}}.
   Keep the same colour for the same character in every shot.
- "props": 0 or 1 of
   {{"type": "panel", "show": "error", "file": "photo.jpg", "size": "2.4 MB", "message": "Max size 50 KB"}}
   {{"type": "panel", "show": "size_drop", "file": "photo.jpg", "from": "2.4 MB", "to": "48 KB"}}
   {{"type": "panel", "show": "success", "file": "photo.jpg", "size": "48 KB", "message": "Uploaded"}}
   {{"type": "panel", "show": "text", "text": "MAX 50 KB"}}
   {{"type": "clock", "text": "11:58 PM"}}
   {{"type": "paper"}}
  Use a panel in at least 2 shots: it is how the viewer sees the answer and the fix.

Caption: 2-3 short lines in the same language, a comment prompt, then the site. At most {max_tags} hashtags. Never ask viewers to write a password, Aadhaar/PAN/account number, date of birth or any personal detail in the comments.

Return:
{{"title": "...", "scenes": [{{"kind": "hook", "screen": "...", "emphasis": ["..."], "voice": "...", "say": "...",
  "label": null, "set": "night", "camera": "push_in", "actors": [{{"color": "orange", "pose": "type"}}], "props": []}}],
 "caption": "...", "hashtags": ["#..."]}}"""

PHONE_PROMPT = """Write one reel in our PHONE-SCREEN style (owner's test from 16 Dec 2026): it looks like a screen
recording of an Indian phone while a narrator explains over it, the way the top creators in our niche do it
(Kowshik Maridi, UIDAI). No cartoon characters. The first line's answer is pinned as a big headline on top of the
screen for the whole reel, so viewers can screenshot it.

Topic: {topic}
Format: {format} - {format_help}
Hook style: {hook_style}
{answer_text}{idea}Spoken length: {lo}-{hi} seconds, about {wlo}-{whi} spoken words in total.

What is working for other creators in this niche right now (studied by our scout; learn the pattern,
never copy their words):
{research}

What our own results have taught us so far:
keep: {keep}
avoid: {avoid}

Hooks we used recently (do not repeat them): {recent}

Rules:
- ANSWER FIRST. Our viewers watched only 7 of 20 seconds and most left before the answer, so shot 1 SAYS the
  answer, the fix or the news itself within 2 seconds, and its "screen" (the pinned headline, at most 8 words)
  SHOWS it. Never open on a bare question or a build-up. For news, the headline is the one thing to do or know
  (like "CUET PG: AADHAAR + DIGILOCKER READY RAKHO"), never a teaser such as "5 instructions" or "big update".
- 5 or 6 shots, each ONE short spoken sentence (3 to 7 words) from a friendly narrator talking to "aap"/"you".
  At most {whi} spoken words in total: the reel must stay under {hi} seconds.
  First shot kind "hook", last shot kind "cta", the rest "point".
- Shots 2-4 show it on the phone: exactly what to type or tap with a clearly made-up sample value (like
  ABCDE1234F or 01011990, never a real person's details), the one mistake most people make, when it applies.
  Then our site doing the job (app "site", with our real tool name) as the shortcut, then the cta.
- Facts must be exactly right: use only the verified answer or the news fact you are given; never invent a
  date, amount, deadline, size limit or rule. Screens are generic: never draw a real bank or government website,
  app or logo; a form is just "Application Form".
- End by telling people to save it for later (saves are our strongest signal); put a comment prompt in the caption.

Each shot has:
- "kind", "screen" (hook and cta only; at most 8 words; cta screen is "{cta}"), "emphasis" (1-2 words of screen)
- "voice": the narration as it is pronounced. {voice_rule}
  Short spoken sentences, one idea each; at most two "..." pauses in the whole reel, never in the first line.
- "say": the same line as it should be written in the captions (Roman letters, numbers as digits, ilovedocuments.ai).
- "phone": what the phone shows during this shot, exactly one of
   {{"app": "notes", "title": "the answer in 2-4 words", "lines": ["the answer, part 1", "the answer, part 2"], "example": "a made-up sample value"}}
   {{"app": "pdf", "file": "e-PAN.pdf", "typed": "what gets typed", "result": "wrong" or "ok"}}
   {{"app": "site", "tool": "our tool name", "action": "button text", "file": "photo.jpg", "from": "2.4 MB" or "Locked", "to": "48 KB" or "Unlocked", "out_file": "photo-small.jpg"}}
   {{"app": "form", "title": "Application Form", "field": "Upload photo", "file": "photo.jpg", "size": "2.4 MB", "message": "File too large", "result": "error" or "ok"}}
   {{"app": "news", "source": "the outlet", "headline": "the headline exactly as given", "when": "5 h ago"}}   (news reels only)
   {{"app": "files", "files": [{{"name": "e-PAN.pdf", "size": "120 KB"}}], "pick": 0}}
  Use at least 3 different apps. Shot 1 is usually "notes" (the answer written out) or "news".

Caption: 2-3 short lines in the same language, a comment prompt, then the site. At most {max_tags} hashtags. Never ask viewers to write a password, Aadhaar/PAN/account number, date of birth or any personal detail in the comments.

Return:
{{"title": "...", "scenes": [{{"kind": "hook", "screen": "...", "emphasis": ["..."], "voice": "...", {say_field}"phone": {{"app": "notes", "title": "...", "lines": ["..."], "example": "..."}}}}],
 "caption": "...", "hashtags": ["#..."]}}"""

PHONE_APPS = {"notes", "pdf", "site", "form", "news", "files"}


def _clean_phone(sc):
    """Keep only what studio/phone.js draws, with short safe strings."""
    p = sc.get("phone") if isinstance(sc.get("phone"), dict) else {}
    app = p.get("app") if p.get("app") in PHONE_APPS else "notes"
    t = lambda k, n=40: str(p.get(k) or "")[:n]
    if app == "notes":
        out = {"title": t("title"), "lines": [str(x)[:40] for x in (p.get("lines") or [])[:4]], "example": t("example", 26)}
    elif app == "pdf":
        out = {"file": t("file", 24) or "document.pdf", "typed": t("typed", 24),
               "result": "wrong" if p.get("result") == "wrong" else "ok"}
    elif app == "site":
        out = {k: t(k, 30) for k in ("tool", "action", "file", "from", "to", "out_file")}
    elif app == "form":
        out = {k: t(k, 34) for k in ("title", "field", "file", "size", "message")}
        out["result"] = "ok" if p.get("result") == "ok" else "error"
    elif app == "news":
        out = {"source": t("source", 30), "headline": t("headline", 120), "when": t("when", 16)}
    else:
        files = [{"name": str(f.get("name", ""))[:24], "size": str(f.get("size", ""))[:10]}
                 for f in (p.get("files") or [])[:5] if isinstance(f, dict) and f.get("name")]
        out = {"files": files or [{"name": "document.pdf", "size": ""}], "pick": int(p.get("pick") or 0)}
    sc["phone"] = {"app": app, **out}
    sc["screen"] = str(sc.get("screen") or "")
    return sc


EXPLAINER_PROMPT = """Write one reel in our flat, hand-drawn animated explainer style: every sentence builds on screen word
by word as a big headline while a drawing animates under it.

LANGUAGE: every "say", the caption and all text inside the drawings are in {write_in}

THE MOST IMPORTANT RULE: the reel must be worth watching even if our website did not exist: a real question
people have, a fact or a lesson they will save or send to a friend. Our audience is young people in India dealing
with forms, exams, jobs and documents. What our own page has proven: specific, searchable document questions
answered exactly (the Aadhaar PDF password reel) get the shares and saves; off-topic stories got almost none.
Only the LAST one or two sentences bring in ilovedocuments.ai, as the natural next step.

The tool to plug at the very end: {topic}
How far to wander: {distance}
{answer_text}
Story structure for this reel: {format} - {format_help}
Hook style: {hook_style}
{idea}Length: 20-27 seconds spoken: 55 to 75 words in total, 7 to 10 sentences. Short beats long.

Make it feel nothing like our recent reels. These are their openings, structures and drawings; do not reuse their
hooks, their order of ideas or their set of drawings:
{recent_reels}

What is working for other creators in this niche right now (learn the pattern, never copy their words):
{research}

What our own results have taught us so far:
keep: {keep}
avoid: {avoid}

How to write it:
- Sentence 1 is the hook: a line someone would stop scrolling for. Specific, a little surprising, never an advert,
  never "Your form got rejected?" again. No brand name in the first sentences.
- Then give real value: the fact, the story, the tips, the comparison. Concrete details beat general claims.
- Vary the rhythm: some very short sentences ("Three seconds."), some longer. Each "say" is 2 to 12 words.
- The plug (last one or two sentences) mentions ilovedocuments.ai and the tool in one natural line, then asks
  them to save the reel. Never ask for a comment to get a link or a DM: we cannot send links.
- Honesty: only true, widely known facts. Never invent statistics, news events, quotes, government rules, dates,
  deadlines or prices. If you are not sure something is true, do not say it. A story about a person is fine when
  it is clearly a story (a first name, everyday detail), never presented as news.
- Numbers as digits in "say".
- "accent": 1 or 2 words copied exactly from "say" that carry the meaning (shown in coral italic).
- "tag": a 1-3 word lowercase label shown at the top left. "meter": optional small counter at the top right,
  e.g. {{"label": "SIZE", "value": "48 KB"}}.
- "voice": the narration as it is pronounced. {voice_rule} Put "..." where the speaker pauses for effect (at most
  one per sentence). The voice engine stumbles on some words: write "water mark" and "sign up" as two words.
- "say": the same line in Roman letters for the headline (ilovedocuments.ai written like that).
- "scene": one drawing per sentence that SHOWS what is being said. Use at least 5 different ones, and pick the ones
  that fit this story, not the usual set. Params in brackets:
  General: news {{"source": "short masthead", "headline": "a general truth as a headline, never a made-up event", "tag": "TRUE"}}
    chat {{"name": "Rahul", "messages": [{{"from": "them"|"me", "text": "short"}}]}} (2-4 messages)
    search {{"query": "what people type", "results": ["result 1", "result 2"]}}
    chart {{"label": "what is measured", "direction": "up"|"down", "value": "short label"}}
    checklist {{"title": "short", "items": ["2-4 short items"]}}
    versus {{"left": "Option A", "right": "Option B", "left_sub": "short", "right_sub": "short", "winner": "left"|"right"}}
    big_text {{"text": "2-3 WORDS", "sub": "short line"}}
    person {{"name": "Priya", "role": "short", "quote": "short line she says"}}
    timeline {{"items": [{{"time": "1993", "text": "short"}}]}} (2-4 items, true dates only)
    bulb {{"text": "the idea in a few words"}}
    money {{"amount": "Rs 0", "crossed": true|false, "text": "short"}}
    notification {{"time": "11:58", "day": "short", "app": "short", "title": "short", "text": "short"}}
    warning {{"text": "short"}}
    stamp {{"word": "FREE", "on": "big text on the card", "label": "small label"}}
    counter {{"value": 3, "label": "short", "badge": "SHORT"}}
    deadline {{"time": "11:59 PM", "text": "TODAY"}}
    steps {{"items": ["2-3 one-word steps"]}}
    spotlight {{"title": "2-12 letters"}} (a dark, dramatic moment; only when the story has one)
  Documents: phone_upload {{"state": "error"|"success", "file": "photo.jpg", "size": "1.8 MB", "text": "short", "title": "short"}}
    file_shrink {{"file": "resume.pdf", "from": "2.4 MB", "to": "180 KB"}}
    before_after {{"before": "2.4 MB", "after": "180 KB", "before_label": "REJECTED", "after_label": "ACCEPTED"}}
    convert {{"from": "PDF", "to": "WORD", "text": "short"}}   photo_cutout {{"text": "short"}}
    id_card {{"title": "short", "name": "Riya Sharma", "sub": "short"}}   privacy {{"text": "short"}}
    cyber_cafe {{"price": "Paid", "text": "short", "free": "FREE"}}
  The plug: browser {{"url": "ilovedocuments.ai", "button": "the tool name"}}   tool_grid {{"highlight": "the tool name", "count": 45}}
    split_flap {{"word": "ILOVEDOCS", "sub": "ilovedocuments.ai"}}
  Last sentence always: cta {{"keyword": "SAVE", "line": "// short line"}}

Caption: 2-3 short lines in the same language as the reel that continue the story (not an advert), a question that
invites a comment, then the site. At most {max_tags} hashtags.
  Never ask viewers to write a password, Aadhaar/PAN/account number, date of birth or any personal detail in the comments.

Return:
{{"title": "...", "scenes": [{{"say": "...", "voice": "...", "accent": ["..."], "tag": "...",
  "meter": null, "scene": {{"type": "...", "...": "..."}}}}],
 "caption": "...", "hashtags": ["#..."]}}"""

HINDI = {"hai", "hain", "ho", "ka", "ki", "ke", "ko", "se", "mein", "me", "nahi", "na", "kar", "karo", "karein", "kya",
         "kyun", "aur", "bhi", "toh", "to", "yeh", "ye", "woh", "wo", "ek", "apna", "apni", "apne", "aap", "tum", "hum",
         "jab", "par", "pe", "bas", "sirf", "abhi", "kaise", "kaun", "kitna", "wala", "wali", "gaya", "gayi", "hota",
         "hoti", "chahiye", "lo", "do", "dekho", "bolo", "matlab", "yaar", "bhai", "ab", "phir", "agar", "lekin"}

EXPLAINER_SCENES = {"phone_upload", "file_shrink", "stamp", "counter", "tool_grid", "steps", "browser", "before_after",
                    "cyber_cafe", "privacy", "deadline", "id_card", "split_flap", "convert", "photo_cutout",
                    "spotlight", "cta", "news", "chat", "search", "chart", "checklist", "versus", "big_text",
                    "person", "timeline", "bulb", "money", "notification", "warning"}


def _clean_explainer(sc, last):
    scene = sc.get("scene") if isinstance(sc.get("scene"), dict) else {}
    kind = scene.get("type")
    if last:
        scene = {**scene, "type": "cta"} if kind != "cta" else scene
    elif kind not in EXPLAINER_SCENES or kind == "cta":
        scene = {"type": "stamp", "word": "FREE", "on": (sc.get("say") or "")[:24]}
    sc["scene"] = {k: (v[:3] if isinstance(v, list) else v) for k, v in scene.items() if v is not None}
    sc["accent"] = [str(a) for a in (sc.get("accent") or [])][:2]
    sc["tag"] = str(sc.get("tag") or "").lower()[:24]
    m = sc.get("meter")
    sc["meter"] = {"label": str(m.get("label", ""))[:12].upper(), "value": str(m.get("value", ""))[:10]} if isinstance(m, dict) else None
    sc["screen"] = (sc.get("say") or sc.get("voice") or "").replace("...", " ")[:60]


SETS = {"park", "sunset", "night", "bedroom", "office", "exam"}
CAMERAS = {"wide", "close", "push_in", "orbit", "low", "high"}
POSES = {"yell", "talk", "stand", "walk", "sit", "type", "sad", "cheer", "phone", "point", "panic", "wave"}


def _clean_shot(sc):
    """Make a 3D shot safe for the renderer: unknown values fall back to defaults."""
    sc["set"] = sc.get("set") if sc.get("set") in SETS else "park"
    sc["camera"] = sc.get("camera") if sc.get("camera") in CAMERAS else "wide"
    actors = []
    for a in (sc.get("actors") or [])[:3]:
        if not isinstance(a, dict):
            continue
        try:
            x = max(-1.5, min(1.5, float(a.get("x", 0))))
        except (TypeError, ValueError):
            x = 0.0
        actor = {"color": str(a.get("color", "orange")), "pose": a.get("pose") if a.get("pose") in POSES else "stand",
                 "x": x}
        if a.get("look") in ("left", "right", "camera"):
            actor["look"] = a["look"]
        if a.get("tie"):
            actor["tie"] = True
        if a.get("screen") == "error":
            actor["screen"] = "error"
        f = a.get("float")
        if isinstance(f, dict) and f.get("text"):
            actor["float"] = {"text": str(f["text"])[:10], "color": str(f.get("color", "#ffffff"))[:9]}
        actors.append(actor)
    sc["actors"] = actors or [{"color": "orange", "pose": "stand", "x": 0.0}]
    props = []
    for p in (sc.get("props") or [])[:1]:
        if not isinstance(p, dict):
            continue
        if p.get("type") == "panel":
            if p.get("show") == "text" and p.get("text"):
                props.append({"type": "panel", "show": "text", "text": str(p["text"])[:24]})
            else:
                v = _clean_visual({**p, "type": p.get("show")})
                if v:
                    props.append({**v, "type": "panel", "show": v["type"]})
        elif p.get("type") == "clock":
            props.append({"type": "clock", "text": str(p.get("text", ""))[:9]})
        elif p.get("type") == "paper":
            props.append({"type": "paper"})
    sc["props"] = props
    sc["label"] = str(sc["label"])[:22] if sc.get("label") else None
    return sc


SIZE = re.compile(r"^\s*([\d.]+)\s*(KB|MB)\s*$", re.I)


class ScriptError(ValueError):
    pass


def size_kb(text):
    m = SIZE.match(str(text or ""))
    if not m:
        return None
    return float(m.group(1)) * (1024 if m.group(2).upper() == "MB" else 1)


def _clean_visual(v):
    """Keep a visual only if it has everything the renderer needs."""
    if not isinstance(v, dict):
        return None
    t = v.get("type")
    v["file"] = str(v.get("file") or "document.pdf")[:22]
    v["message"] = str(v.get("message") or "")[:34]
    if t == "size_drop" and size_kb(v.get("from")) and size_kb(v.get("to")):
        return v
    if t in ("error", "success") and v["message"]:   # size is optional (e.g. a password error)
        v["size"] = v["size"] if size_kb(v.get("size")) else ""
        return v
    return None


def validate(cfg, s, lang):
    story = cfg["content"].get("style") == "story3d"
    explainer = cfg["content"].get("style") == "explainer"
    phone = cfg["content"].get("style") == "phone"
    scenes = s.get("scenes") or []
    if not 4 <= len(scenes) <= 12:
        raise ScriptError(f"needs 4-12 scenes, got {len(scenes)}")
    if explainer:
        scenes[0]["kind"], scenes[-1]["kind"] = "hook", "cta"
        for sc in scenes[1:-1]:
            sc["kind"] = "point"
    if scenes[0].get("kind") != "hook" or scenes[-1].get("kind") != "cta":
        raise ScriptError("must start with a hook and end with a cta")
    for i, sc in enumerate(scenes):
        if explainer:
            _clean_explainer(sc, i == len(scenes) - 1)
            if len(sc["screen"]) > 60:
                sc["screen"] = sc["screen"][:60]
        elif phone:
            _clean_phone(sc)
            if sc["kind"] in ("hook", "cta") and not sc["screen"]:
                raise ScriptError("hook and cta need screen text")
        elif story:
            _clean_shot(sc)
            sc["screen"] = sc.get("screen") or sc.get("label") or ""
            if sc["kind"] in ("hook", "cta") and not sc["screen"]:
                raise ScriptError("hook and cta need screen text")
        if not sc.get("voice") or (not story and not explainer and not phone and not sc.get("screen")):
            raise ScriptError("every scene needs screen text and voice")
        if len(sc["screen"]) > 60 and not explainer:
            raise ScriptError(f"screen text too long: {sc['screen']}")
        if lang.get("tts_script") and not sc.get("say"):
            raise ScriptError('every scene needs "say" (the spoken line in Roman letters)')
        sc["say"] = " ".join((sc.get("say") or sc["voice"]).replace("...", " ").replace("…", " ").split())
        sc.setdefault("emphasis", [])
        sc["visual"] = None if (story or explainer or phone) else _clean_visual(sc.get("visual"))
    if explainer:
        kinds = {sc["scene"]["type"] for sc in scenes}
        if len(kinds) < 5:
            raise ScriptError(f"use at least 5 different scenes, got {sorted(kinds)}")
        long = [sc["say"] for sc in scenes if len(sc["say"].split()) > 16]
        if long:
            raise ScriptError(f"sentences too long for the headline (max 12 words): {long[0]}")
        n_words = sum(len(sc["say"].split()) for sc in scenes)
        if n_words > 82:
            raise ScriptError(f"{n_words} words is too long: keep it to 55-75 words (about 25 seconds)")
        if lang.get("tts_script"):    # Hinglish: the headline must read as Hinglish, not English
            words = " ".join(sc["say"] for sc in scenes).lower().split()
            hindi = sum(w.strip(".,?!") in HINDI for w in words)
            if hindi < max(4, len(words) * 0.12):
                raise ScriptError("write every 'say' line in Hinglish (Roman letters), not English")
        early = [sc["say"] for sc in scenes[:-2] if "ilovedocuments" in sc["say"].lower().replace(" ", "")]
        if early:
            raise ScriptError(f"the site may only come in the last two sentences, not: {early[0]}")
        if not any("ilovedocuments" in sc["say"].lower().replace(" ", "") for sc in scenes[-2:]):
            raise ScriptError("the last two sentences must name ilovedocuments.ai")
    cap = (s.get("caption") or "").lower()
    if re.search(r"\b(password|aadhaar|aadhar|pan|dob|birth|account)\b[^.!?\n]{0,40}\b(likho|batao|comment|type)"
                 r"|\b(comment|likho|batao)\b[^.!?\n]{0,30}\b(password|aadhaar number|pan number|dob|birth date)", cap):
        raise ScriptError("the caption asks viewers to post personal data in the comments; ask a harmless question instead")
    words = sum(len(sc["say"].split()) for sc in scenes)
    lo_w, hi_w = (16, 36) if (story or phone) else (30, 150)   # 10-14 s reels since 16 Dec 2026 (answer first);
    # 45-word scripts came out at 18-19 s on 17 Dec, so the cap is 36 words
    if phone and len({sc["phone"]["app"] for sc in scenes}) < 3:
        raise ScriptError("use at least 3 different phone apps")
    if not lo_w <= words <= hi_w:
        raise ScriptError(f"voiceover is {words} words, outside {lo_w}-{hi_w}")
    if not s.get("caption"):
        raise ScriptError("caption missing")
    if not lang.get("tts_script"):    # English reels: the Hindi cast must not pull the lines into Hinglish
        text = " ".join([sc["say"] for sc in scenes] + [sc.get("screen") or "" for sc in scenes] + [s["caption"]])
        words = [w.strip(".,?!:;\"'()") for w in text.lower().split()]
        hindi = sum(w in HINDI for w in words)
        if hindi > max(3, len(words) * 0.06):
            raise ScriptError(f"this is the English reel: write every line, on-screen text and the caption in simple "
                              f"English (the characters can keep their names), not Hinglish ({hindi} Hindi words found)")
    tags = [t if t.startswith("#") else f"#{t}" for t in s.get("hashtags", [])]
    s["hashtags"] = tags[: cfg["content"]["max_hashtags"]]
    return s


def _offline(cfg, topic_title, lang):
    """Fixed sample used only for dry runs without Claude. Never posted."""
    c = cfg["content"]
    if lang.get("tts_script"):
        rows = [
            ("hook", "Photo upload nahi ho raha?", "फोटो अपलोड नहीं हो रहा?", "Photo upload nahi ho raha?",
             ["upload"], {"type": "error", "file": "photo.jpg", "size": "2.4 MB", "message": "File too large. Max 50 KB"}),
            ("point", "Form ko chahiye 50 KB", "फॉर्म को चाहिए सिर्फ पचास के बी।", "Form ko chahiye sirf pachaas KB.",
             ["50", "KB"], None),
            ("step", "ilovedocuments.ai kholo", "आई लव डॉक्यूमेंट्स डॉट ए आई खोलो। साइन अप नहीं चाहिए।",
             "I love documents dot A I kholo. Sign up nahi chahiye.", ["ilovedocuments.ai"], None),
            ("step", "Photo daalo, size chuno", "फोटो डालो और साइज़ चुनो।", "Photo daalo aur size chuno.",
             ["size"], {"type": "size_drop", "file": "photo.jpg", "from": "2.4 MB", "to": "48 KB"}),
            ("point", "Photo phone se bahar nahi jaati", "फोटो आपके फोन से बाहर नहीं जाती।",
             "Photo aapke phone se bahar nahi jaati.", ["nahi"], None),
            ("step", "Ab upload karo", "अब फॉर्म में अपलोड करो। हो गया।", "Ab form mein upload karo. Ho gaya.",
             ["upload"], {"type": "success", "file": "photo.jpg", "size": "48 KB", "message": "Uploaded"}),
            ("cta", c["cta"], "बिल्कुल फ्री। अगले फॉर्म के लिए सेव कर लो।", "Bilkul free. Agle form ke liye save kar lo.",
             ["Free."], None),
        ]
    else:
        rows = [
            ("hook", "Photo upload rejected again?", "Your form rejected your photo again?", None,
             ["rejected"], {"type": "error", "file": "photo.jpg", "size": "2.4 MB", "message": "File too large. Max 50 KB"}),
            ("point", "The form wants 50 KB", "The form wants fifty K B. Your photo is fifty times bigger.", None,
             ["50", "KB"], None),
            ("step", "Open ilovedocuments.ai", "Open I love documents dot A I. No sign up.", None,
             ["ilovedocuments.ai"], None),
            ("step", "Add photo, pick the size", "Add your photo and pick the size.", None,
             ["size"], {"type": "size_drop", "file": "photo.jpg", "from": "2.4 MB", "to": "48 KB"}),
            ("point", "Photo never leaves your phone", "It runs in your browser, so the photo is never uploaded.", None,
             ["never"], None),
            ("step", "Upload it. Done.", "Now upload it to the form. Done.", None,
             ["Done."], {"type": "success", "file": "photo.jpg", "size": "48 KB", "message": "Uploaded"}),
            ("cta", c["cta"], "It is free. Save this for your next form.", None, ["Free."], None),
        ]
    scenes = [{"kind": k, "screen": sc, "voice": v, "say": say, "emphasis": e, "visual": vis}
              for k, sc, v, say, e, vis in rows]
    scenes[0]["broll"] = "stressed student laptop"
    return {"title": topic_title, "scenes": scenes,
            "caption": f"{topic_title}.\nWhich form gave you the most trouble?\n{cfg['brand']['url']}",
            "hashtags": c["hashtags"]}


EN_SAY = {
    "File too large. The form wants fifty K B.": "File too large. The form wants 50 KB.",
    "No app. No sign up. He opens I love documents dot A I.": "No app. No sign-up. He opens ilovedocuments.ai",
    "Two point four M B becomes forty eight K B. In seconds.": "2.4 MB becomes 48 KB. In seconds.",
}


def _offline_story(cfg, topic_title, lang):
    """Fixed 3D story sample for dry runs without Claude. Never posted."""
    hi = bool(lang.get("tts_script"))
    A = lambda pose, **k: {"color": "orange", "pose": pose, **k}
    rows = [
        ("hook", "night", "push_in", None, [A("type", screen="error")], [],
         "What if your form closed in 2 minutes?", ["2", "minutes?"],
         "What if your exam form closed in two minutes?",
         "क्या हो अगर आपका एग्ज़ाम फॉर्म दो मिनट में बंद हो जाए?", "Kya ho agar aapka exam form do minute mein band ho jaye?"),
        ("point", "bedroom", "wide", "11:58 PM", [A("type", screen="error")],
         [{"type": "panel", "show": "error", "file": "photo.jpg", "size": "2.4 MB", "message": "Max size 50 KB"}],
         "Rejected", [], "Rohan uploads his photo. Rejected.",
         "रोहन ने फोटो अपलोड की। रिजेक्ट।", "Rohan ne photo upload ki. Reject."),
        ("point", "bedroom", "close", "11:58 PM", [A("panic")],
         [{"type": "panel", "show": "text", "text": "MAX 50 KB"}],
         "Max 50 KB", [], "File too large. The form wants fifty K B.",
         "फाइल बहुत बड़ी है। फॉर्म को पचास के बी चाहिए।", "File bahut badi hai. Form ko pachaas KB chahiye."),
        ("step", "bedroom", "push_in", "11:59 PM", [A("phone")], [],
         "Opens ilovedocuments.ai", [], "No app. No sign up. He opens I love documents dot A I.",
         "ना ऐप, ना साइन अप। उसने आई लव डॉक्यूमेंट्स डॉट ए आई खोला।", "Na app, na sign up. Usne I love documents dot A I khola."),
        ("step", "bedroom", "wide", "11:59 PM", [A("phone")],
         [{"type": "panel", "show": "size_drop", "file": "photo.jpg", "from": "2.4 MB", "to": "48 KB"}],
         "2.4 MB to 48 KB", [], "Two point four M B becomes forty eight K B. In seconds.",
         "दो पॉइंट चार एम बी बन गया अड़तालीस के बी। कुछ ही सेकंड में।", "2.4 MB ban gaya 48 KB. Kuch hi second mein."),
        ("point", "bedroom", "low", "12:00 AM", [A("cheer")],
         [{"type": "panel", "show": "success", "file": "photo.jpg", "size": "48 KB", "message": "Uploaded"}],
         "Uploaded", [], "Uploaded. With one second left.",
         "अपलोड हो गया। सिर्फ एक सेकंड बाकी था।", "Upload ho gaya. Sirf ek second baaki tha."),
        ("point", "park", "wide", "NEXT MORNING",
         [A("walk", x=-1.3, look="right"), {"color": "blue", "pose": "sad", "x": 1.0, "float": {"text": "2.4 MB", "color": "#ff5a66"}}], [],
         "Only Kevin struggled", [], "Rohan slept fine. Only Kevin is still stuck.",
         "रोहन आराम से सोया। बस केविन अभी भी अटका है।", "Rohan aaram se soya. Bas Kevin abhi bhi atka hai."),
        ("cta", "sunset", "orbit", None, [A("wave", x=-0.6), {"color": "blue", "pose": "cheer", "x": 0.7}], [],
         "Send this to your Kevin", ["Kevin"], "It is free. Send this to the friend who waits till the last day.",
         "बिल्कुल फ्री है। उस दोस्त को भेजो जो आखिरी दिन तक रुकता है।", "Bilkul free hai. Us dost ko bhejo jo aakhri din tak rukta hai."),
    ]
    scenes = [{"kind": k, "set": st, "camera": cam, "label": lab, "actors": actors, "props": props, "screen": screen,
               "emphasis": emph, "voice": v_hi if hi else v_en, "say": say_hi if hi else EN_SAY.get(v_en)}
              for k, st, cam, lab, actors, props, screen, emph, v_en, v_hi, say_hi in rows]
    return {"title": topic_title, "scenes": scenes,
            "caption": "Tag the friend who fills forms at 11:58 PM.\nComment FORM and I will send the link.\n"
                       + cfg["brand"]["url"], "hashtags": cfg["content"]["hashtags"]}


def format_help(name, cfg=None):
    learned = {k: v["description"] + (f' A hook that worked in this format: "{v["hook_pattern"]}".' if v.get("hook_pattern") else "")
               for k, v in store.read("formats", {}).get("learned", {}).items()}
    ours = (cfg or {}).get("content", {}).get("explainer_formats", {})
    return {**FORMATS, **STORY_FORMATS, **learned, **ours}.get(name, "")


def recent_reels(n=6):
    """Openings, structures and drawings of our latest reels, so the next one can be different."""
    out = []
    from .learn import live
    for p in live(store.posts())[-n:]:
        scenes = (p.get("script") or {}).get("scenes") or []
        kinds = [(sc.get("scene") or {}).get("type", "") for sc in scenes]
        out.append(f'- "{p.get("hook", "")}" ({p.get("format", "")}; drawings: {", ".join(k for k in kinds if k) or "3D story"})')
    return "\n".join(out) or "(none yet)"


def idea_text(idea, lang):
    """A fresh angle the scout found for this tool. A starting point, not a script."""
    if not idea:
        return ""
    if idea.get("news"):
        hook = idea.get("hook_hinglish") if lang.get("tts_script") and idea.get("hook_hinglish") else idea.get("hook_en")
        return (f'Build this reel on today\'s news ({idea.get("source")}, {idea.get("hours_ago")} hours ago): "{idea.get("title")}". '
                f'The only news fact you may state: {idea.get("fact")} Do not add any date, amount, deadline or rule that is not '
                f'in that sentence. Hook idea: "{hook}"; story: {idea.get("angle", "")} '
                f'Do not say or show that this news process needs a document, upload or file unless the headline says so; '
                f'if our tool is not part of it, bring the tool in as a separate tip ("aur kisi form ke liye..."). '
                f'In the caption, name {idea.get("source")} as the source of the news.\n')
    hook = idea.get("hook_hinglish") if lang.get("tts_script") and idea.get("hook_hinglish") else idea.get("hook_en")
    return (f"Idea to build on (from studying a top reel in the niche; make it fit the story format, improve it if you can): "
            f'hook "{hook}"; story: {idea.get("angle", "")}\n')


def write(cfg, plan, playbook):
    c, b = cfg["content"], cfg["brand"]
    lang = next(l for l in c["languages"] if l["id"] == plan["language"])
    topic = next(t for t in c["topics"] if t["id"] == plan["topic"])
    topic_title = f"{topic['title']} (the site's tool for this is called \"{topic.get('tool', topic['title'])}\")"
    story = c.get("style") == "story3d"
    explainer = c.get("style") == "explainer"
    phone = c.get("style") == "phone"
    if not claude.available(cfg):
        if not cfg["posting"]["dry_run"]:
            raise ScriptError("No Claude credentials: refusing to post a template script")
        return validate(cfg, (_offline_story if story else _offline)(cfg, topic_title, lang), lang)

    lo, hi = c["target_seconds"]
    if lang.get("tts_script"):
        voice_rule = (f'Write "voice" in {lang["tts_script"]} script for the voice engine (English words '
                      f'transliterated, the site as "आई लव डॉक्यूमेंट्स डॉट ए आई"). Keep it how friends actually talk: short, '
                      f'casual, mostly Hindi grammar with everyday English words, never formal or textbook Hindi. Write "say" as the same '
                      f'line in Roman letters for the captions.')
        say_field = '"say": "...", '
    else:
        voice_rule, say_field = 'Say the site as "I love documents dot A I" and spell out numbers and units.', ""
    system = SYSTEM.format(name=b["name"], url=b["url"], tagline=b["tagline"],
                           audience=c["audience"].strip(), tone=c["voice_and_tone"],
                           facts="; ".join(c["facts"]), write_in=lang["write_in"].strip())
    prompt = (PHONE_PROMPT if phone else EXPLAINER_PROMPT if explainer else STORY_PROMPT if story else PROMPT).format(
        topic=topic_title, format=plan["format"],
        format_help=format_help(plan["format"], cfg), idea=idea_text(plan.get("idea"), lang),
        recent_reels=recent_reels(), write_in=lang["write_in"].strip(),
        answer_text=(f'THE VERIFIED ANSWER THIS REEL IS BUILT AROUND (use it exactly, add nothing that is not here):\n'
                     f'  question: {plan["answer"]["question"]}\n  answer: {plan["answer"]["answer"]}\n'
                     if plan.get("answer") else ""),
        distance=c.get("distances", {}).get(plan.get("distance"), "either, whichever makes the better story"),
        hook_style=plan["hook_style"], lo=lo, hi=hi, wlo=int(lo * 2.0), whi=int(hi * 2.0),   # the narrator pauses, so fewer words fit
        research="\n".join(x for x in (scout.digest(), research.digest()) if x) or "(no research data yet)",
        keep=playbook.get("keep") or "nothing proven yet",
        avoid=playbook.get("avoid") or "nothing proven yet",
        tests=playbook.get("next_tests") or "none",
        recent=[p["hook"] for p in store.posts()[-10:]] or "none",
        voice_rule=voice_rule, say_field=say_field, cta=c["cta"], max_tags=c["max_hashtags"],
        cast="\n".join(f'  - {m["name"]} ({m["color"]} shirt{", tie" if m.get("tie") else ""}): {m["role"]}'
                       for m in c.get("cast", [])) or "  (any Indian first names)",
    )
    last = None
    for _ in range(3):  # retry when a draft fails the checks
        try:
            return validate(cfg, claude.ask_json(cfg, system, prompt), lang)
        except (ScriptError, claude.ClaudeError, ValueError) as e:
            last = e
            prompt += f"\n\nYour previous draft was rejected: {e}. Fix it."
    raise ScriptError(f"no valid script after 3 tries: {last}")

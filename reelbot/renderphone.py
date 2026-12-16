"""Renders a phone-screen reel (owner, 16 Dec 2026: test the real-phone-screen look of the niche's top creators).

A headless browser draws the phone screen for each frame (studio/phone.html); Python fills the dark band on top
with the headline (the answer stays on screen the whole reel) and word-by-word captions; ffmpeg encodes it.
"""
import io
import math
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from .config import ASSETS
from .render import FPS, H, W, caption_chunks, font, norm, rgb, scene_word_times, wrap
from .render3d import _serve


def _headline(d, text, emphasis, accent, top=95, bottom=395, max_w=980):
    """The answer as a big two-colour headline, sized to fit the dark band above the phone screen."""
    hot = {norm(e) for e in emphasis}
    for size in (82, 74, 66, 58, 52):
        fnt = font("Bold", size)
        lines = wrap(text.upper().split(), fnt, max_w)
        if len(lines) * size * 1.18 <= bottom - top:
            break
    lines = lines[:4]
    y = top + (bottom - top - len(lines) * size * 1.18) / 2 + size * 0.59
    for line in lines:
        x = (W - fnt.getlength(" ".join(line))) / 2
        for w in line:
            d.text((x, y), w, font=fnt, anchor="lm", fill=accent if norm(w) in hot else (255, 255, 255))
            x += fnt.getlength(w + " ")
        y += size * 1.18


def render(cfg, script, audio, speech, starts, total, out_path):
    from playwright.sync_api import sync_playwright

    b = cfg["brand"]
    accent = rgb(b["accent"])
    cap_font, brand_font, url_font = font("Bold", 58), font("Medium", 30), font("Bold", 48)
    scenes = []
    for i, sc in enumerate(script["scenes"]):
        words = [w.upper() for w in sc["say"].split()]
        scenes.append({**sc, "start": starts[i], "end": starts[i + 1] if i + 1 < len(starts) else total,
                       "words": words, "times": scene_word_times(sc, words, starts[i], speech[i]),
                       "chunks": caption_chunks(words, max_words=3, max_chars=18)})
    board = [{"phone": sc.get("phone")} for sc in script["scenes"]]
    head = script["scenes"][0]

    out_path = Path(out_path)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(audio)]
    music = sorted((ASSETS / "music").glob("*.mp3"))
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music[0]), "-filter_complex",
                "[2:a]volume=0.08[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-t", f"{total:.2f}",
            "-movflags", "+faststart", str(out_path)]

    srv = _serve()
    chrome = next((p for p in ("/usr/bin/google-chrome", "/usr/bin/chromium") if os.path.exists(p)), None)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": W, "height": H})
        page.goto(f"http://127.0.0.1:{srv.server_address[1]}/studio/phone.html")
        page.wait_for_function("window.ready === true", timeout=30000)
        page.evaluate("document.fonts.ready.then(() => true)")
        page.evaluate("b => window.load(b)", board)

        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        frames, cover_at = int(total * FPS), int(0.6 * FPS)
        last_key, last_png = None, None
        for n in range(frames):
            t = n / FPS
            i = next((j for j, s in enumerate(scenes) if s["start"] <= t < s["end"]), len(scenes) - 1)
            sc = scenes[i]
            lt, span = t - sc["start"], max(0.1, sc["end"] - sc["start"])
            k = round(min(1.0, lt / span), 3)
            key = (i, k)
            if key != last_key:
                page.evaluate("([i, lt, k]) => window.frame(i, lt, k)", [i, lt, k])
                last_png = page.screenshot(type="jpeg", quality=92)
                last_key = key
            frame = Image.open(io.BytesIO(last_png)).convert("RGB")
            d = ImageDraw.Draw(frame)

            d.rectangle((0, 0, int(W * t / total), 10), fill=accent)
            d.text((W / 2, 50), b["url"], font=brand_font, fill=(170, 176, 190), anchor="mm")
            if sc["kind"] == "cta":
                _headline(d, sc["screen"] or head["screen"], sc.get("emphasis", []), accent, bottom=300)
                pulse = 1 + 0.035 * math.sin(t * 7)
                uw, uh, cy = (url_font.getlength(b["url"]) + 100) * pulse, 92 * pulse, 355
                d.rounded_rectangle(((W - uw) / 2, cy - uh / 2, (W + uw) / 2, cy + uh / 2), int(uh / 2), fill=accent)
                d.text((W / 2, cy), b["url"], font=url_font, fill=rgb(b["background"]), anchor="mm")
            else:                         # the answer stays up the whole reel, like a pinned title
                _headline(d, head["screen"], head.get("emphasis", []), accent)

            idx = next((j for j, (a, z) in enumerate(sc["times"]) if a <= t < z), None)
            if idx is not None:
                chunk = next(c for c in sc["chunks"] if idx in c)
                words = [sc["words"][j] for j in chunk]
                tw = cap_font.getlength(" ".join(words))
                y = 478                      # captions sit in the dark band, so they never hide the screen
                x = (W - tw) / 2
                for j, w in zip(chunk, words):
                    d.text((x, y), w, font=cap_font, anchor="lm", fill=accent if j == idx else (255, 255, 255))
                    x += cap_font.getlength(w + " ")

            if n == cover_at:
                frame.save(out_path.with_suffix(".jpg"), quality=90)
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        browser.close()
    srv.shutdown()
    if ff.wait() != 0:
        raise RuntimeError("ffmpeg failed to encode the reel")
    return out_path

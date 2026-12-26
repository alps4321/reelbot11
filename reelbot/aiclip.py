"""AI opening clips (owner, 27 Dec 2026: option B, a 4-second Google Flow clip, then our phone tool screen).

Claude makes the clips by hand in Flow and commits them as aiclips/<date>_<HHMM>.mp4 with a .json beside it:
{"answer": "<id in content.answers>", "line": "what the clip says"}. A slot with no clip, or any problem with
one, gives the usual reel, so a slot is never skipped because of this."""
import json
import subprocess

from .config import OUT, ROOT
from .render import FPS, H, W

FOLDER = ROOT / "aiclips"


def find(cfg, at, day):
    """(video path, verified answer) for this date and time, or None."""
    if not at:
        return None
    stem = f"{day:%Y-%m-%d}_{at.replace(':', '')}"
    video, meta = FOLDER / f"{stem}.mp4", FOLDER / f"{stem}.json"
    try:
        if not (video.exists() and meta.exists()):
            return None
        wanted = json.loads(meta.read_text())["answer"]
        answer = next((a for a in cfg["content"].get("answers") or [] if a["id"] == wanted), None)
        if not answer:
            print(f"ai clip {stem}: unknown answer {wanted!r}, making the usual reel")
            return None
        return video, answer
    except Exception as e:
        print(f"ai clip {stem}: unreadable ({e}), making the usual reel")
        return None


def plan_for(plan, answer):
    """The reel after the clip is about the same checked answer, shown on the phone screen."""
    return {**plan, "answer": answer, "topic": answer["tool"], "format": "secret_answer", "style": "phone",
            "idea": None, "reason": f"AI opening clip for {answer['id']}; " + plan.get("reason", "")}


def prepend(clip, reel):
    """Join clip + reel into reel's own path. Raises on failure and leaves the reel as it was."""
    joined = reel.with_name(reel.stem + "-ai.mp4")
    v = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1,format=yuv420p"
    a = "aresample=44100,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-1.5"
    graph = (f"[0:v]{v}[v0];[0:a]{a},aresample=44100[a0];[1:v]{v}[v1];[1:a]{a},aresample=44100[a1];"
             "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-i", str(reel), "-filter_complex", graph,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(joined)],
                   check=True, timeout=600)
    joined.replace(reel)

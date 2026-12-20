#!/usr/bin/env python3
"""Render a captured terminal session into an mp4. Real output, readable pacing."""
import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 15
BG = (13, 17, 23)
FG = (222, 228, 235)
DIM = (139, 148, 158)
ACCENT = (110, 231, 183)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
PAD = 28
LH = 24

def wrap(text, font, width):
    out = []
    for raw in text.split("\n"):
        line = raw.rstrip()
        if not line:
            out.append("")
            continue
        cur = ""
        for word in line.split(" "):
            trial = (cur + " " + word).strip()
            if font.getlength(trial) <= width:
                cur = trial
            else:
                if cur:
                    out.append(cur)
                cur = word
        out.append(cur)
    return out

def build_events(session, rows_per_screen):
    events = []   # (kind, text) kind: prompt|out|blank
    for step in session:
        events.append(("prompt", step["cmd"]))
        text = "".join(c["s"] for c in step["chunks"]).replace("\x1b", "")
        # strip ANSI colour codes
        import re
        text = re.sub(r"\[\d{1,2}m", "", text)
        for line in text.split("\n"):
            events.append(("out", line.rstrip()))
        events.append(("out", ""))
    return events

def main(session_path, out_path, title):
    session = json.load(open(session_path))
    font = ImageFont.truetype(FONT, 17)
    bold = ImageFont.truetype(BOLD, 17)
    small = ImageFont.truetype(FONT, 14)
    width = W - 2 * PAD - 8
    rows = (H - 96) // LH

    # pre-wrap each event
    wrapped = []
    for kind, text in build_events(session, rows):
        if kind == "prompt":
            lines = wrap("$ " + text, bold, width)
        else:
            lines = wrap(text, font, width) or [""]
        for i, line in enumerate(lines):
            wrapped.append((kind if i == 0 else "out", line))

    # timing: prompt types out, output lines appear quickly, cap idle
    timeline = []
    t = 0.0
    for kind, line in wrapped:
        if kind == "prompt":
            t += min(1.6, 0.02 * len(line) + 0.3)
        else:
            t += 0.45 if line.strip() else 0.12
        timeline.append((t, kind, line))
    total = t + 2.0

    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
         "-crf", "20", "-pix_fmt", "yuv420p", out_path],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    shown = []
    idx = 0
    frames = int(total * FPS)
    intro = 1.6
    for f in range(frames):
        now = f / FPS
        while idx < len(timeline) and timeline[idx][0] <= now:
            shown.append(timeline[idx])
            idx += 1
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        if now < 1.6:
            big = ImageFont.truetype(BOLD, 44)
            mid = ImageFont.truetype(FONT, 20)
            d.text((W/2 - big.getlength("deadline-sentry")/2, H/2 - 60), "deadline-sentry", font=big, fill=ACCENT)
            sub = "an OpenClaw skill that answers: what do I actually have to do today?"
            d.text((W/2 - mid.getlength(sub)/2, H/2), sub, font=mid, fill=FG)
            sub2 = "real terminal run, output unedited"
            d.text((W/2 - mid.getlength(sub2)/2, H/2 + 40), sub2, font=mid, fill=DIM)
            ff.stdin.write(img.tobytes())
            continue
        # title bar
        d.rectangle([0, 0, W, 40], fill=(22, 27, 34))
        for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
            d.ellipse([18 + i * 22, 15, 30 + i * 22, 27], fill=c)
        d.text((W / 2 - font.getlength(title) / 2, 12), title, font=small, fill=DIM)
        # terminal body
        visible = shown[-rows:]
        y = 62
        for _, kind, line in visible:
            if kind == "prompt":
                d.text((PAD, y), line, font=bold, fill=ACCENT)
            else:
                d.text((PAD, y), line, font=font, fill=FG)
            y += LH
        if idx < len(timeline):
            cx = PAD + (bold.getlength(shown[-1][1]) if shown and shown[-1][0] == "prompt" else 0)
            d.rectangle([cx + 2, y - LH + 4, cx + 12, y - LH + 18], fill=ACCENT)
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    ff.wait()
    print("wrote", out_path, "frames", frames, "seconds", round(total, 1))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "deadline-sentry")

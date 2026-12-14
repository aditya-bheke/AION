"""Speed up the waiting periods recorded in ff.json and encode an MP4 (one segment at a time)."""
import json, os, subprocess, sys
d = json.load(open(sys.argv[1])); src, out = d["video"], sys.argv[2]
work = os.path.join(os.path.dirname(os.path.abspath(out)), "segs"); os.makedirs(work, exist_ok=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                           capture_output=True, text=True).stdout.strip() or d["total"])
segs, t = [], 0.0
for s, e in d["ff"]:
    if s > t: segs.append((t, s, 1.0))
    segs.append((s, e, max(1.0, (e - s) / 3.0))); t = e
segs.append((t, dur, 1.0))
names = []
for i, (a, b, f) in enumerate(segs):
    if b - a < 0.05: continue
    n = os.path.join(work, f"s{i:02d}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", "2", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", src,
                    "-vf", f"setpts=PTS/{f:.4f},fps=30,format=yuv420p", "-an", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "19", "-threads", "2", n], check=True)
    names.append(n)
lst = os.path.join(work, "list.txt"); open(lst, "w").write("".join(f"file '{n}'\n" for n in names))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                "-movflags", "+faststart", out], check=True)
print("segments", [(round(a, 1), round(b, 1), round(f, 1)) for a, b, f in segs])
print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "default=nw=1", out],
                     capture_output=True, text=True).stdout)

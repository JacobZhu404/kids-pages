"""Turn the browser-rendered demo slides and their captions into a narrated MP4."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

def run(*args):
    subprocess.run(args, check=True)

def render(frames, output):
    captions = json.loads((frames / "narration.json").read_text())
    clips = [frames / f"{i:02}.mp4" for i in range(len(captions))]

    def render_scene(index):
        caption = captions[index].replace("1/2", "二分之一").replace("1/3", "三分之一").replace("2/5", "五分之二").replace("5/6", "六分之五")
        audio = frames / f"{index:02}.aiff"
        run("say", "-v", "Tingting", "-r", "190", "-o", str(audio), caption)
        run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-loop", "1", "-framerate", "24", "-i", str(frames / f"{index:02}.png"),
            "-i", str(audio), "-af", "apad=pad_dur=0.8",
            "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-tune", "stillimage",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-ac", "1",
            "-shortest", str(clips[index]))

    with ThreadPoolExecutor(max_workers=3) as executor:
        list(executor.map(render_scene, range(len(captions))))
    listing = frames / "concat.txt"
    listing.write_text("".join(f"file '{clip.name}'\n" for clip in clips))
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
        "-movflags", "+faststart", str(output))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.frames, args.output)

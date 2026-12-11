"""stopwatch.exe
同じフォルダ内の動画(webm/mp4/mov)に、右半分が黒くなった時点から
カウントアップするストップウォッチを焼き込み、out フォルダへ出力する。
"""
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

EXTS = {".webm", ".mp4", ".mov"}   # 大文字小文字は区別しない (.MOV もOK)
THRESH = 10                        # 右半分の平均輝度がこれ未満なら「黒」
W, H = 64, 36                      # 検出用の縮小サイズ
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\consola.ttf",   # 等幅(数字がブレない)
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
]


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def find_tool(name: str) -> str | None:
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "StopwatchTool" / "bin"
    for c in (app_dir() / f"{name}.exe", local / f"{name}.exe"):
        if c.exists():
            return str(c)
    return shutil.which(name)


def find_font() -> str | None:
    for f in FONT_CANDIDATES:
        if os.path.exists(f):
            return f
    return None


def ffmpeg_path_escape(p: str) -> str:
    # C:\Windows\Fonts\x.ttf -> C\:/Windows/Fonts/x.ttf
    return p.replace("\\", "/").replace(":", r"\:")


def frame_times(ffprobe: str, src: Path) -> list[float]:
    r = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "frame=best_effort_timestamp_time",
         "-of", "csv=p=0", str(src)],
        capture_output=True, text=True)
    out = []
    for line in r.stdout.splitlines():
        line = line.strip().rstrip(",")
        try:
            out.append(float(line))
        except ValueError:
            pass
    return out


def avg_fps(ffprobe: str, src: Path) -> float:
    r = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=avg_frame_rate",
         "-of", "default=nw=1:nk=1", str(src)],
        capture_output=True, text=True)
    try:
        a, b = r.stdout.strip().split("/")
        return float(a) / float(b)
    except Exception:
        return 30.0


def detect_t0(ffmpeg: str, ffprobe: str, src: Path) -> float | None:
    """右半分が最初に黒くなる時刻(秒)。見つからなければ None。"""
    times = frame_times(ffprobe, src)
    fps = avg_fps(ffprobe, src)
    fs = W * H
    p = subprocess.Popen(
        [ffmpeg, "-v", "error", "-i", str(src), "-map", "0:v:0",
         "-vf", f"crop=iw/2:ih:iw/2:0,scale={W}:{H},format=gray",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    i = 0
    try:
        while True:
            buf = p.stdout.read(fs)
            if len(buf) < fs:
                return None
            if sum(buf) / fs < THRESH:
                return times[i] if i < len(times) else i / fps
            i += 1
    finally:
        p.kill()
        p.wait()


def convert(ffmpeg: str, src: Path, dst: Path, t0: float, font: str) -> bool:
    t = f"{t0:.4f}"
    vf = (
        f"drawtext=fontfile='{ffmpeg_path_escape(font)}':"
        f"text='%{{eif\\:trunc(t-{t})\\:d}}.%{{eif\\:mod(trunc((t-{t})*1000)\\,1000)\\:d\\:3}}':"
        f"enable='gte(t,{t})':x=w-tw-60:y=(h-th)/2:fontsize=90:fontcolor=white"
    )
    r = subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-stats", "-i", str(src), "-vf", vf,
         "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", str(dst)])
    return r.returncode == 0


def main():
    folder = app_dir()
    ffmpeg, ffprobe = find_tool("ffmpeg"), find_tool("ffprobe")
    if not ffmpeg or not ffprobe:
        print("ffmpeg が見つかりません。先に install.exe を実行してください。")
        return
    font = find_font()
    if not font:
        print("フォントが見つかりません (C:\\Windows\\Fonts)。")
        return

    videos = sorted(p for p in folder.iterdir()
                    if p.is_file() and p.suffix.lower() in EXTS)
    if not videos:
        print("このフォルダに変換できる動画 (webm/mp4/mov) がありません。")
        return

    out_dir = folder / "out"
    out_dir.mkdir(exist_ok=True)
    print(f"{len(videos)} 件の動画を変換します。\n")

    ok = 0
    for n, v in enumerate(videos, 1):
        print(f"[{n}/{len(videos)}] {v.name}")
        t0 = detect_t0(ffmpeg, ffprobe, v)
        if t0 is None:
            print("  -> 右半分が黒くなる場面が見つからず、スキップしました。\n")
            continue
        print(f"  開始時刻: {t0:.3f} 秒")
        dst = out_dir / (v.stem + ".mov")
        if convert(ffmpeg, v, dst, t0, font):
            ok += 1
            print(f"  -> 完了: out\\{dst.name}\n")
        else:
            print("  -> 変換に失敗しました。\n")

    print(f"終了: {ok}/{len(videos)} 件を変換しました。")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
    input("\nEnter キーで閉じます...")

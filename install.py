"""install.exe
ffmpeg / ffprobe をダウンロードして %LOCALAPPDATA%\\StopwatchTool\\bin に配置する。
(管理者権限もPATH設定も不要。stopwatch.exe がこの場所を自動で探します)
"""
import os
import shutil
import sys
import tempfile
import traceback
import urllib.request
import zipfile
from pathlib import Path

URLS = [
    "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip",
    "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",
]
DEST = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "StopwatchTool" / "bin"
NEEDED = ("ffmpeg.exe", "ffprobe.exe")


def download(url: str, path: Path):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {done/1e6:6.1f} / {total/1e6:.1f} MB ({done*100//total}%)",
                      end="", flush=True)
            else:
                print(f"\r  {done/1e6:6.1f} MB", end="", flush=True)
    print()


def extract(zip_path: Path):
    DEST.mkdir(parents=True, exist_ok=True)
    found = set()
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            base = os.path.basename(name)
            if base in NEEDED:
                with z.open(name) as src, open(DEST / base, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                found.add(base)
    return found == set(NEEDED)


def main():
    if all((DEST / n).exists() for n in NEEDED):
        print(f"ffmpeg は既にインストール済みです:\n  {DEST}")
        return
    tmp = Path(tempfile.mkdtemp())
    try:
        for url in URLS:
            try:
                print(f"ffmpeg をダウンロード中...\n  {url}")
                z = tmp / "ffmpeg.zip"
                download(url, z)
                print("展開中...")
                if extract(z):
                    print(f"\nインストール完了:\n  {DEST}")
                    return
                print("zip 内に ffmpeg/ffprobe が見つかりませんでした。次の配布元を試します。")
            except Exception as e:
                print(f"\n失敗: {e}\n次の配布元を試します。")
        print("\nインストールに失敗しました。ネット接続を確認して、もう一度実行してください。")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
    input("\nEnter キーで閉じます...")

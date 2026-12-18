"""Test MP4 export and, only on request, a small local Blender render."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

def blender_path():
    binary = shutil.which("blender")
    if binary:
        return binary
    candidates = []
    if sys.platform == "darwin":
        for root in (Path("/Applications"), Path.home() / "Applications"):
            candidates.extend(sorted(root.glob("Blender*.app/Contents/MacOS/Blender"),
                                     reverse=True))
    elif os.name == "nt":
        root = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        candidates.extend(sorted(root.glob("Blender Foundation/Blender */blender.exe"),
                                 reverse=True))
    return next((str(path) for path in candidates if path.is_file()), None)


def check_blender():
    binary = blender_path()
    if not binary:
        print("Blender не найден. Можно проверить другой 3D-движок.")
        return False
    # Render the factory cube, without loading user projects, add-ons or startup files.
    code = """import bpy, sys
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = 1
s.cycles.use_denoising = False
s.render.resolution_x = s.render.resolution_y = 64
s.render.resolution_percentage = 100
s.render.image_settings.file_format = 'PNG'
s.render.filepath = sys.argv[-1]
bpy.ops.render.render(write_still=True)
"""
    with tempfile.TemporaryDirectory() as tmp:
        frame = Path(tmp) / "probe.png"
        try:
            result = subprocess.run(
                [binary, "--background", "--factory-startup", "--disable-autoexec",
                 "--threads", "2", "--python-exit-code", "1", "--python-expr", code,
                 "--", str(frame)], cwd=tmp, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, timeout=90)
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"Пробный рендер не прошёл — {exc}")
            return False
        if result.returncode or not frame.is_file() or frame.stat().st_size < 64:
            print("Blender не создал пробный кадр.", result.stdout[-420:].decode(
                "utf-8", errors="replace"))
            return False
    print("Blender создал пробный кадр 64 × 64.")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", action="store_true", help="Проверить также 3D")
    args = parser.parse_args()
    missing = [app for app in ('ffmpeg','ffprobe') if not shutil.which(app)]
    if missing:
        raise SystemExit('Не найдены ' + ', '.join(missing))
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / 'test.mp4'
        subprocess.run(['ffmpeg','-v','error','-nostdin','-f','lavfi','-i',
                        'color=c=blue:s=360x640:r=30:d=1','-f','lavfi','-i',
                        'sine=frequency=440:duration=1','-c:v','libx264',
                        '-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',
                        str(target)],check=True)
        subprocess.run([sys.executable,str(Path(__file__).with_name('check_export.py')),
                        str(target)],check=True)
    print('Тест H.264/AAC пройден. Распознавание речи и шрифты проверь на материале.')
    if args.blender and not check_blender():
        raise SystemExit(2)

if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'Ошибка тестового экспорта — {exc}')

"""Check an exported reel with ffprobe and ffmpeg."""
import argparse
import json
import math
import subprocess
from pathlib import Path

def probe(path):
    data = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json',
        str(path.resolve())]))
    streams = data['streams']
    video = next((s for s in streams if s['codec_type']=='video'
                  and not s.get('disposition', {}).get('attached_pic')), None)
    audio = next((s for s in streams if s['codec_type']=='audio'), None)
    if not video or not audio:
        raise ValueError(f'{path.name} — нужны видео и звук')
    duration = float(video.get('duration') or data['format']['duration'])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Некорректная длительность')
    print(f"{path.name} — {video['width']}×{video['height']} | {duration:.3f} с | "
          f"{video['codec_name']} + {audio['codec_name']}", flush=True)
    return duration, video, audio

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--cut', type=Path)
    args = parser.parse_args()
    duration, video, audio = probe(args.file)
    if args.cut and abs(duration - probe(args.cut)[0]) > 0.1:
        raise ValueError('Расхождение со склейкой более 0,1 с')
    if audio.get('duration') and abs(float(audio['duration'])-duration) > 0.2:
        print('Проверь окончание звука — расхождение более 0,2 с')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(args.file.resolve()),
                    '-map',f"0:{video['index']}",'-map',f"0:{audio['index']}",
                    '-f','null','-'],check=True)
    print('Потоки декодированы. Проверь синхрон и графику визуально.')

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:
        raise SystemExit(f'Проверка не пройдена — {err}')

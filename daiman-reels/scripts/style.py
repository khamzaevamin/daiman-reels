"""Read, preview or explicitly save DAIMAN Reels preferences locally."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile


LEVELS = {"1": 1, "лёгкий": 1, "легкий": 1, "2": 2, "средний": 2,
          "3": 3, "сложный": 3}
COLORS = {"синий": "#236BEB", "голубой": "#228ACF", "зелёный": "#087F64",
          "зеленый": "#087F64", "красный": "#D13D43", "оранжевый": "#ED681B",
          "жёлтый": "#F5BC27", "желтый": "#F5BC27", "фиолетовый": "#774CD2",
          "бирюзовый": "#008D94", "розовый": "#D94286", "белый": "#FFFFFF",
          "чёрный": "#101113", "черный": "#101113", "без акцентов": "none",
          "none": "none"}


def parse_level(value):
    key = str(value).strip().lower()
    if key not in LEVELS:
        raise argparse.ArgumentTypeError("Укажи номер уровня 1, 2 или 3")
    return LEVELS[key]


def parse_color(value):
    key = value.strip().lower()
    if key in COLORS:
        return COLORS[key]
    if re.fullmatch(r"#?[0-9a-f]{6}", key):
        return "#" + key.lstrip("#").upper()
    if re.fullmatch(r"#[0-9a-f]{3}", key):
        return "#" + "".join(c * 2 for c in key[1:]).upper()
    raise argparse.ArgumentTypeError("Подбери код #RRGGBB по названию цвета или передай none")


def atomic_save(path, profile):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as handle:
        tmp = Path(handle.name)
    try:
        tmp.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    if json.loads(path.read_text(encoding="utf-8")) != profile:
        raise ValueError("Не удалось проверить сохранённые настройки")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path,
                        default=Path.home() / ".daiman-reels" / "brand.json")
    parser.add_argument("--level", type=parse_level)
    parser.add_argument("--accent", type=parse_color)
    parser.add_argument("--defaults", action="store_true",
                        help="Заполнить пропуски значениями 2 и #236BEB")
    parser.add_argument("--save", action="store_true", help="Сохранить локально")
    args = parser.parse_args()
    path = args.file.expanduser()
    profile = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    if not isinstance(profile, dict):
        raise ValueError("Ожидался JSON-объект с настройками")
    if args.level is not None:
        profile["level"] = args.level
    elif profile.get("level"):
        profile["level"] = parse_level(profile["level"])
    if args.accent is not None:
        profile["accent"] = args.accent
    for key, default in (("level", 2), ("accent", "#236BEB")):
        if args.defaults and not profile.get(key):
            profile[key] = default
    missing = [key for key in ("level", "accent") if not profile.get(key)]
    if args.save:
        if missing:
            parser.error("Неполный стиль. Не хватает " + ", ".join(missing))
        atomic_save(path, profile)
    print(json.dumps({"style": profile, "missing": missing, "saved": args.save},
                     ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, argparse.ArgumentTypeError) as error:
        raise SystemExit(f"Проверь локальный профиль DAIMAN Reels — {error}")

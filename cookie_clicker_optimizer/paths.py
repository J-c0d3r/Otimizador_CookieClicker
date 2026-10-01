"""Locate Steam libraries without modifying the installation."""

from pathlib import Path
import os
import re

OUTPUT_PATH = Path("resources/app/file_outputs/CookieClickerOptimizer.txt")


def parse_library_paths(text: str) -> list[Path]:
    return [Path(value.replace("\\\\", "\\"))
            for value in re.findall(r'"path"\s*"([^"\r\n]+)"', text)]


def discover_game_dir() -> Path | None:
    roots = []
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                roots.append(Path(winreg.QueryValueEx(key, "SteamPath")[0]))
        except OSError:
            pass
    program_files = os.environ.get("ProgramFiles(x86)")
    if program_files:
        roots.append(Path(program_files) / "Steam")
    libraries = list(roots)
    for root in roots:
        try:
            text = (root / "steamapps/libraryfolders.vdf").read_text(encoding="utf-8")
            libraries.extend(parse_library_paths(text))
        except OSError:
            continue
    for library in dict.fromkeys(libraries):
        game = library / "steamapps/common/Cookie Clicker"
        if (game / "resources/app/steam/steam.js").is_file():
            return game
    return None

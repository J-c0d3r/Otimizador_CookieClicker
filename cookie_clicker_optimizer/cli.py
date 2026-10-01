"""CLI entry point and polling loop."""

import argparse
import math
import os
from pathlib import Path
import sys
import time

from .display import render
from .paths import OUTPUT_PATH, discover_game_dir
from .reader import SnapshotReader


def positive_seconds(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("informe um número positivo e finito")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description="Leitor de dados do Cookie Clicker Steam 2.053.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--file", type=Path, help="arquivo JSON exportado (extensão .txt)")
    source.add_argument("--game-dir", type=Path, help="pasta de instalação Cookie Clicker")
    parser.add_argument("--interval", type=positive_seconds, default=2, help="intervalo em segundos (2)")
    parser.add_argument("--stale-after", type=positive_seconds, default=10, help="limite de idade em segundos (10)")
    parser.add_argument("--once", action="store_true", help="ler uma vez e encerrar; código 1 se ausente/inválido/antigo")
    parser.add_argument("--no-clear", action="store_true", help="preservar histórico de saída")
    args = parser.parse_args(argv)

    path = args.file
    if path is None:
        game_dir = args.game_dir or discover_game_dir()
        if game_dir is None:
            parser.error("Instalação não encontrada. Use --game-dir ou --file.")
        path = game_dir / OUTPUT_PATH
    path = path.resolve()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    reader = SnapshotReader(path, args.stale_after)
    try:
        while True:
            result = reader.read()
            if not args.no_clear and not args.once and sys.stdout.isatty():
                if os.name == "nt":
                    os.system("cls")
                else:
                    print("\033[2J\033[H", end="")
            print(render(result, path), flush=True)
            if args.once:
                return int(result.error is not None or result.stale)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nLeitor encerrado.")
        return 0

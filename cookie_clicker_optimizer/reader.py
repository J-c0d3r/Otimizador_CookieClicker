"""Recover from partial writes while retaining the last valid snapshot."""

from dataclasses import dataclass
import json
from pathlib import Path
import time

from .schema import SnapshotError, validate_snapshot


@dataclass
class ReadResult:
    snapshot: dict | None
    age_seconds: float | None
    stale: bool
    error: str | None


class SnapshotReader:
    def __init__(self, path: Path, stale_after: float = 10):
        self.path = path
        self.stale_after = stale_after
        self.last_valid = None

    def read(self, now: float | None = None) -> ReadResult:
        error = None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.last_valid = validate_snapshot(data)
        except FileNotFoundError:
            error = "Arquivo ainda não encontrado. Abra o jogo e habilite o mod."
        except (json.JSONDecodeError, UnicodeDecodeError):
            error = "JSON incompleto ou inválido; nova tentativa no próximo ciclo."
        except SnapshotError as exc:
            error = f"Dados incompatíveis: {exc}."
        except OSError as exc:
            error = f"Não foi possível ler o arquivo: {exc}."

        if self.last_valid is None:
            return ReadResult(None, None, True, error)
        current = time.time() if now is None else now
        age = current - self.last_valid["exported_at_ms"] / 1000
        # A clock adjustment must not make an old export appear fresh indefinitely.
        stale = age > self.stale_after or age < -5
        if age < -5:
            error = "Timestamp no futuro; confira o relógio do Windows."
        return ReadResult(self.last_valid, age, stale, error)

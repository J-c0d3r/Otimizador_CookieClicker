"""Presentation only: never feed these strings back into ranking calculations."""

import math

# Short-scale suffixes: each step is 1,000 times the previous one.
SUFFIXES = ("", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc")


def _decimal(text: str) -> str:
    return text.translate(str.maketrans({",": ".", ".": ","}))


def format_number(value: float) -> str:
    """Three decimal places, decimal comma, short scale through decillion (1e33)."""
    if not math.isfinite(value):
        raise ValueError("Número não finito não pode ser formatado.")
    magnitude = abs(value)
    if 0 < magnitude < 0.001 or magnitude >= 1e36:
        return _decimal(f"{value:.3e}")
    index = 0
    while magnitude >= 1000 and index < len(SUFFIXES) - 1:
        magnitude /= 1000
        index += 1
    # Promote at a rounding boundary: 999.9996 K should display as 1.000 M.
    if round(magnitude, 3) >= 1000:
        index += 1
        magnitude /= 1000
    if index == len(SUFFIXES):
        return _decimal(f"{value:.3e}")
    sign = "-" if value < 0 else ""
    suffix = f" {SUFFIXES[index]}" if index else ""
    return sign + _decimal(f"{magnitude:.3f}") + suffix


def format_seconds(seconds: float) -> str:
    """Keep seconds explicit for the efficiency column; compact only extreme values."""
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Tempo deve ser não negativo e finito.")
    if seconds >= 1e12 or 0 < seconds < 0.001:
        return format_number(seconds)
    return _decimal(f"{seconds:,.3f}")


def format_duration(seconds: float) -> str:
    """Round only for display to the nearest second (half up), including carry."""
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("Tempo deve ser não negativo e finito.")
    whole = int(seconds)
    whole += int(seconds - whole >= 0.5)
    days, remainder = divmod(whole, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, secs = divmod(remainder, 60)
    parts = []
    if days:
        parts.append(f"{days if days < 1000 else format_number(days)}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)

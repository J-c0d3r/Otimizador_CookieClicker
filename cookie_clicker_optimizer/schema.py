"""Validate the small, versioned data contract shared with the mod."""

import math


class SnapshotError(ValueError):
    pass


def number(value, label, *, integer=False):
    expected = (int,) if integer else (int, float)
    if type(value) not in expected or value < 0:
        raise SnapshotError(f"{label}: número não negativo esperado")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        raise SnapshotError(f"{label}: número fora do intervalo suportado")


def validate_snapshot(data):
    if not isinstance(data, dict):
        raise SnapshotError("objeto JSON esperado")
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise SnapshotError("versão de protocolo não suportada")
    if data.get("game_version") != "2.053":
        raise SnapshotError("versão de jogo não suportada (esperada: 2.053)")
    for key in ("cookies", "cps", "exported_at_ms"):
        number(data.get(key), key)
    if type(data.get("on_ascend")) is not bool:
        raise SnapshotError("on_ascend: booleano esperado")
    for key, price in (("buildings", "next_price"), ("upgrades", "price")):
        items = data.get(key)
        if not isinstance(items, list):
            raise SnapshotError(f"{key}: lista esperada")
        seen = set()
        for item in items:
            if not isinstance(item, dict):
                raise SnapshotError(f"{key}: item inválido")
            number(item.get("id"), f"{key}.id", integer=True)
            if item["id"] in seen:
                raise SnapshotError(f"{key}: ID duplicado")
            seen.add(item["id"])
            for field in ("name", "display_name"):
                if not isinstance(item.get(field), str) or not item[field]:
                    raise SnapshotError(f"{key}.{field}: texto esperado")
            number(item.get(price), f"{key}.{price}")
            if key == "buildings":
                number(item.get("amount"), "amount", integer=True)
            elif not isinstance(item.get("pool"), str):
                raise SnapshotError("pool: texto esperado")
    return data

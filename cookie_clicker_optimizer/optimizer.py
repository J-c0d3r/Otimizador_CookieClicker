"""Rank a validated snapshot by current unit production, without simulating buys."""

from dataclasses import dataclass
import math

from .schema import validate_snapshot


class RankingError(ValueError):
    """An unsafe or internally inconsistent recommendation must not be displayed."""


@dataclass(frozen=True)
class RankedBuilding:
    id: int
    name: str
    next_price: float
    current_cps_per_unit: float
    efficiency: float


def rank_buildings(snapshot: dict) -> list[RankedBuilding]:
    """Include unlocked buildings with positive CPS, regardless of bank or amount.

    Input is validated without changing values. Old exports and ascension have no ranking.
    Ties use building ID for deterministic presentation. No input is modified.
    """
    validate_snapshot(snapshot)
    if snapshot["schema_version"] != 2 or snapshot["on_ascend"]:
        return []
    ranking = []
    for building in snapshot["buildings"]:
        cps = building["current_cps_per_unit"]
        if not building["unlocked"] or cps <= 0:
            continue
        efficiency = building["next_price"] / cps
        if not math.isfinite(efficiency) or efficiency <= 0:
            raise RankingError(f"construção {building['id']}: eficiência fora do intervalo numérico suportado")
        ranking.append(RankedBuilding(
            building["id"], building["display_name"], building["next_price"], cps, efficiency,
        ))
    return sorted(ranking, key=lambda item: (item.efficiency, item.id))


def validate_ranking(snapshot: dict, ranking: list[RankedBuilding]) -> None:
    """Check source correspondence, completeness, ratios and numeric ordering."""
    expected = {b["id"]: b for b in snapshot["buildings"]
                if b["unlocked"] and b["current_cps_per_unit"] > 0}
    if len(ranking) != len(expected) or {item.id for item in ranking} != set(expected):
        raise RankingError("ranking não corresponde às construções elegíveis")
    previous = -math.inf
    for item in ranking:
        source = expected[item.id]
        if (not math.isfinite(item.next_price) or item.next_price <= 0
                or not math.isfinite(item.current_cps_per_unit) or item.current_cps_per_unit <= 0):
            raise RankingError(f"construção {item.id}: preço e CPS/unidade devem ser positivos e finitos")
        if (item.next_price != source["next_price"]
                or item.current_cps_per_unit != source["current_cps_per_unit"]):
            raise RankingError(f"construção {item.id}: ranking diverge dos dados originais")
        calculated = source["next_price"] / source["current_cps_per_unit"]
        if (not math.isfinite(item.efficiency) or item.efficiency <= 0
                or not math.isclose(item.efficiency, calculated, rel_tol=1e-12, abs_tol=0)):
            raise RankingError(f"construção {item.id}: eficiência inconsistente com preço / CPS por unidade")
        if item.efficiency < previous:
            raise RankingError("ranking fora da ordem crescente de eficiência")
        previous = item.efficiency

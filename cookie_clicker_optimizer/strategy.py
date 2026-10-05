"""Compare waiting with one hypothetical purchase using current unit CPS only."""

from dataclasses import dataclass
import math

from .optimizer import RankedBuilding, RankingError, rank_buildings, validate_ranking
from .reader import ReadResult
from .schema import SnapshotError, validate_snapshot


@dataclass(frozen=True)
class Scenario:
    candidate_id: int | None
    candidate_name: str | None
    time_seconds: float
    simulated_balance: float
    simulated_cps: float


@dataclass(frozen=True)
class StrategyAnalysis:
    target: RankedBuilding | None = None
    target_affordable: bool = False
    scenarios: tuple[Scenario, ...] = ()
    wait_seconds: float | None = None
    saved_seconds: float = 0
    warning: str | None = None


def _time_to_target(price: float, balance: float, cps: float) -> float:
    if not math.isfinite(cps) or cps <= 0:
        raise RankingError("CPS simulado fora do intervalo numérico suportado")
    needed = max(0, price - balance)
    seconds = needed / cps
    if not math.isfinite(seconds) or (needed > 0 and seconds <= 0):
        raise RankingError("tempo até o alvo fora do intervalo numérico suportado")
    return seconds


def analyze_strategy(
    result: ReadResult, ranking: list[RankedBuilding] | None = None
) -> StrategyAnalysis:
    """Read-only analysis. `cps` is the GLOBAL current CPS, not a building total.

    Use the original ranking's first item, never re-order it. Compare all unlocked,
    currently affordable buildings, including zero-unit-CPS candidates (no gain).
    Exact time ties prefer waiting, then building ID. No rounding before comparison.
    """
    if result.snapshot is None or result.stale or result.error is not None:
        return StrategyAnalysis(warning="dados ausentes, antigos ou leitura inválida")
    target = None
    try:
        data = validate_snapshot(result.snapshot)
        if data["schema_version"] != 2:
            return StrategyAnalysis(warning="protocolo 2 necessário para analisar o caminho")
        if data["on_ascend"]:
            return StrategyAnalysis(warning="jogo em ascensão")
        ranked = rank_buildings(data) if ranking is None else ranking
        validate_ranking(data, ranked)
        if not ranked:
            return StrategyAnalysis(warning="nenhuma construção elegível para ser alvo")
        target = ranked[0]
        cookies, cps = data["cookies"], data["cps"]
        affordable = cookies >= target.next_price
        if cps <= 0:
            return StrategyAnalysis(target=target, target_affordable=affordable,
                                    warning="CPS global atual é zero; sem recomendação de caminho")
        if affordable:
            return StrategyAnalysis(target=target, target_affordable=True)

        wait_seconds = _time_to_target(target.next_price, cookies, cps)
        scenarios = [Scenario(None, None, wait_seconds, cookies, cps)]
        for candidate in data["buildings"]:
            if not candidate["unlocked"] or candidate["next_price"] > cookies:
                continue
            balance = cookies - candidate["next_price"]
            production = cps + candidate["current_cps_per_unit"]
            seconds = _time_to_target(target.next_price, balance, production)
            scenarios.append(Scenario(candidate["id"], candidate["display_name"],
                                      seconds, balance, production))
        scenarios.sort(key=lambda scenario: (
            scenario.time_seconds,
            scenario.candidate_id is not None,
            scenario.candidate_id if scenario.candidate_id is not None else -1,
        ))
        return StrategyAnalysis(target=target, scenarios=tuple(scenarios),
                                wait_seconds=wait_seconds,
                                saved_seconds=wait_seconds - scenarios[0].time_seconds)
    except (SnapshotError, RankingError) as exc:
        return StrategyAnalysis(target=target, warning=f"dados inconsistentes: {exc}")

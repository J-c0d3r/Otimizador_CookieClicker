"""Terminal data and ranking presentation, with explicit freshness labels."""

from .reader import ReadResult
from .optimizer import RankingError, rank_buildings, validate_ranking
from .schema import SnapshotError
from .formatting import format_number, format_seconds, format_duration
from .strategy import StrategyAnalysis, analyze_strategy


def safe_text(value):
    # Do not allow game/mod supplied text to emit terminal control sequences.
    return "".join(char if char.isprintable() else " " for char in value)


def table(headers, rows):
    widths = [max(len(str(row[i])) for row in [headers, *rows])
              for i in range(len(headers))]
    lines = [" | ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row))
             for row in [headers, *rows]]
    lines.insert(1, "-+-".join("-" * width for width in widths))
    return "\n".join(lines)


def render(result: ReadResult, path) -> str:
    lines = ["COOKIE CLICKER OPTIMIZER — custo por CPS/unidade", str(path)]
    if result.error:
        lines.append(f"AVISO: {result.error}")
    data = result.snapshot
    if data is None:
        return "\n".join(lines + ["Aguardando a primeira exportação válida...",
                                  "Análise estratégica indisponível sem dados válidos."])
    status = "DADOS ANTIGOS / SEM ATUALIZAÇÃO" if result.stale else "EXPORTAÇÃO RECENTE"
    if result.error:
        status += " — exibindo última leitura válida (cache)"
    age = f"{result.age_seconds:.1f}".replace(".", ",")
    lines += [f"{status} | Idade: {age}s | Jogo: {data['game_version']}",
              f"Cookies: {format_number(data['cookies'])} | CPS: {format_number(data['cps'])}"]
    if data["on_ascend"]:
        lines.append("Jogo em ascensão/transição; loja pode estar desatualizada.")
    lines.append("")
    if data["schema_version"] == 1:
        lines.append("Ranking indisponível: mod antigo (protocolo 1). Atualize o mod para a versão 2.")
        lines.append(table(["ID", "Construção", "Quantidade", "Próximo preço"],
                           [[str(b["id"]), safe_text(b["display_name"]), str(b["amount"]),
                             format_number(b["next_price"])] for b in data["buildings"]]))
        lines.append("Análise estratégica indisponível: requer protocolo 2.")
    elif data["on_ascend"]:
        lines.append("Ranking suspenso durante a ascensão.")
        lines.append("Análise estratégica suspensa durante a ascensão.")
    elif result.stale or result.error is not None:
        lines.append("AVISO: Ranking suspenso — dados antigos ou leitura inválida; aguardando exportação recente e consistente.")
        lines.append("Análise estratégica suspensa até receber dados recentes e consistentes.")
    else:
        lines.extend(render_ranking(result))
    lines += ["", "UPGRADES NA LOJA (podem custar mais que o saldo)"]
    if data["upgrades"]:
        lines.append(table(["ID", "Nome", "Preço", "Tipo"],
                           [[str(u["id"]), safe_text(u["display_name"]),
                             format_number(u["price"]), safe_text(u["pool"])]
                            for u in data["upgrades"]]))
    else:
        lines.append("Nenhum upgrade na loja neste snapshot.")
    lines.append("\nCtrl+C para encerrar. Números abreviados apenas na apresentação.")
    return "\n".join(lines)


def render_ranking(result: ReadResult) -> list[str]:
    data = result.snapshot
    try:
        ranking = rank_buildings(data)
        validate_ranking(data, ranking)
        lines = ["RANKING — menor preço / CPS por unidade primeiro"]
        if ranking:
            best = ranking[0]
            tied = sum(item.efficiency == best.efficiency for item in ranking)
            lines.append(f"MAIS EFICIENTE AGORA: {safe_text(best.name)} | {format_seconds(best.efficiency)} s"
                         + f" ({format_duration(best.efficiency)})"
                         + (f" (empate entre {tied} construções; ordem por ID)" if tied > 1 else ""))
            lines.append(table(["Construção", "Próximo preço", "CPS/unidade", "Eficiência (s)", "Tempo", "Status"],
                               [[("> " if i == 0 else "  ") + safe_text(item.name),
                                 format_number(item.next_price), format_number(item.current_cps_per_unit),
                                 format_seconds(item.efficiency), format_duration(item.efficiency),
                                 "COMPRÁVEL" if data["cookies"] >= item.next_price else "FALTA SALDO"]
                                for i, item in enumerate(ranking)]))
        else:
            lines.append("Nenhuma construção elegível: requer desbloqueio, CPS positivo e índice finito.")
        omitted = len(data["buildings"]) - len(ranking)
        lines.append(f"{omitted} construção(ões) fora do ranking. Saldo insuficiente não exclui itens.")
        lines.append("Índice baseado na produção atual; não calcula ΔCPS nem efeitos de uma compra.")
        lines.extend(render_strategy(analyze_strategy(result, ranking)))
        return lines
    except (SnapshotError, RankingError) as exc:
        return [f"AVISO: Ranking suspenso — dados inconsistentes: {safe_text(str(exc))}.",
                "Análise estratégica suspensa pelos mesmos dados inconsistentes."]


def render_strategy(analysis: StrategyAnalysis) -> list[str]:
    lines = ["", "ANÁLISE ESTRATÉGICA — uma compra hipotética, sem executar compras",
             "Aproximação: current_cps_per_unit como ganho de CPS; sem ΔCPS real, upgrades ou mudanças de buffs.",
             "Preço atual do alvo e CPS global constantes durante a estimativa."]
    if analysis.target is not None:
        name = safe_text(analysis.target.name)
        lines.extend([f"ALVO MAIS EFICIENTE: {name}",
                      f"Preço: {format_number(analysis.target.next_price)}"])
    if analysis.target_affordable:
        lines.append("ALVO JÁ COMPRÁVEL — saldo suficiente; não há compra intermediária a propor para alcançá-lo.")
    if analysis.warning:
        lines.append(f"AVISO: Análise estratégica suspensa — {safe_text(analysis.warning)}.")
        return lines
    if analysis.target_affordable:
        return lines
    lines.extend(["", "Caminho até o alvo:", table(
        ["Cenário", "Tempo estimado", "Segundos"],
        [["Esperar" if item.candidate_id is None else f"Comprar {safe_text(item.candidate_name)} primeiro",
          format_duration(item.time_seconds), format_seconds(item.time_seconds)]
         for item in analysis.scenarios],
    )])
    best = analysis.scenarios[0]
    path = (f"Esperar → {name}" if best.candidate_id is None
            else f"{safe_text(best.candidate_name)} → {name}")
    ties = sum(item.time_seconds == best.time_seconds for item in analysis.scenarios)
    if ties > 1:
        lines.append("EMPATE no menor tempo estimado: preferência por esperar; entre compras, ordem por ID.")
    if len(analysis.scenarios) == 1:
        lines.append("Nenhuma construção intermediária comprável agora.")
    lines.extend([f"MELHOR CAMINHO (nesta aproximação): {path}",
                  f"Economia de tempo em relação a esperar: {format_duration(analysis.saved_seconds)}"
                  + f" ({format_seconds(analysis.saved_seconds)} s)"])
    return lines

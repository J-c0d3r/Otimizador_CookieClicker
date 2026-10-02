"""Terminal data and ranking presentation, with explicit freshness labels."""

from .reader import ReadResult
from .optimizer import RankingError, rank_buildings, validate_ranking
from .schema import SnapshotError
from .formatting import format_number, format_seconds, format_duration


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
        return "\n".join(lines + ["Aguardando a primeira exportação válida..."])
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
    elif data["on_ascend"]:
        lines.append("Ranking suspenso durante a ascensão.")
    elif result.stale or result.error is not None:
        lines.append("AVISO: Ranking suspenso — dados antigos ou leitura inválida; aguardando exportação recente e consistente.")
    else:
        lines.extend(render_ranking(data))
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


def render_ranking(data: dict) -> list[str]:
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
        return lines
    except (SnapshotError, RankingError) as exc:
        return [f"AVISO: Ranking suspenso — dados inconsistentes: {safe_text(str(exc))}."]

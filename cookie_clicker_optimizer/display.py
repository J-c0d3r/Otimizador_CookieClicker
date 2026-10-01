"""Plain terminal presentation; never infer efficiency or recommendations."""

from .reader import ReadResult


def format_number(value):
    return f"{value:,.3f}" if abs(value) < 1e12 else f"{value:.8e}"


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
    lines = ["COOKIE CLICKER OPTIMIZER — integração de dados", str(path)]
    if result.error:
        lines.append(f"AVISO: {result.error}")
    data = result.snapshot
    if data is None:
        return "\n".join(lines + ["Aguardando a primeira exportação válida..."])
    status = "DADOS ANTIGOS / SEM ATUALIZAÇÃO" if result.stale else "EXPORTAÇÃO RECENTE"
    if result.error:
        status += " — exibindo última leitura válida (cache)"
    lines += [f"{status} | Idade: {result.age_seconds:.1f}s | Jogo: {data['game_version']}",
              f"Cookies: {format_number(data['cookies'])} | CPS: {format_number(data['cps'])}"]
    if data["on_ascend"]:
        lines.append("Jogo em ascensão/transição; loja pode estar desatualizada.")
    lines += ["", "CONSTRUÇÕES (preço da próxima unidade)", table(
        ["ID", "Nome", "Quantidade", "Preço"],
        [[str(b["id"]), safe_text(b["display_name"]), str(b["amount"]),
          format_number(b["next_price"])] for b in data["buildings"]])]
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

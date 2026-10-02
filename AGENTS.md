# Cookie Clicker Optimizer

## Objetivo e escopo atual

Aplicação para Windows 10 que obtém automaticamente dados do Cookie Clicker Steam.
A arquitetura decidida é: objeto `Game` → mod JavaScript → arquivo JSON → Python.
O jogo local investigado é a versão 2.053 (Electron).

O MVP de leitura foi validado. A etapa atual adiciona ranking de construções por
`next_price / current_cps_per_unit` (menor primeiro), com atualização automática.
Não implementar ΔCPS, ranking de upgrades, Cookie Monster, GUI, OCR, lotes ou compras automáticas.
A coleta/exibição de upgrades já existente permanece apenas informativa.
Python deve usar apenas a biblioteca padrão. Manter coleta, leitura, validação e apresentação separadas.

## Produção e elegibilidade (verificadas na versão 2.053)

- O tooltip usa `(storedTotalCps / amount) * Game.globalCpsMult` por unidade.
- `storedTotalCps = amount * storedCps`; `storedCps` sozinho não inclui o multiplicador global.
- Para quantidade zero, usar `storedCps * Game.globalCpsMult`; total é zero.
- Exportar `current_cps_per_unit`, `current_total_cps` e `unlocked` no protocolo 2.
- Desbloqueio segue a loja: `Game.cookiesEarned >= building.basePrice || building.bought > 0`.
- Exigir próximo preço positivo. Incluir desbloqueadas com CPS positivo e índice finito,
  mesmo sem saldo ou unidades possuídas.
- Empates são ordenados por ID. Não ranquear durante ascensão.
- Protocolo 1 continua legível, mas sem ranking: orientar atualização do mod.
- Suspender o ranking com aviso se os dados estiverem antigos/em cache ou inconsistentes.
- Validar CPS total ≈ quantidade × CPS/unidade (rel_tol=1e-9, abs_tol=1e-12),
  correspondência da eficiência (rel_tol=1e-12), completude e ordem numérica do ranking.
- Cadência padrão: exportação e leitura a cada aproximadamente 1 segundo.
- Não arredondar valores de entrada ou cálculo. Formatação compacta, vírgula decimal e
  tempo humano existem apenas no terminal, em `formatting.py`.
- Status COMPRÁVEL/FALTA SALDO usa saldo >= preço e nunca altera a ordenação.
- Mod versão 3 mantém protocolo 2; sua instalação exige autorização como as anteriores.
- Ver evidências em `docs/CPS_PER_UNIT.md`. Não recalcular o jogo; esperar caches atualizados.

## Regras de integração

- Nunca modificar arquivos originais do jogo.
- Antes de instalar, atualizar ou remover qualquer arquivo dentro da instalação do jogo,
  apresentar os caminhos e alterações concretas e obter autorização do usuário.
- Desenvolver e testar primeiro nesta pasta; não executar código na partida para testar sem autorização.
- O mod usa `window.api.send('toMain', {id: 'log to file', list: [...]})`.
- A ponte existente grava em `resources/app/file_outputs`, impõe extensão `.txt`
  e remove caracteres que não sejam letras, números ou espaços do nome base.
- `CookieClickerOptimizer.txt` contém JSON, apesar da extensão imposta pelo jogo.
- A escrita da ponte não é atômica: o Python deve tolerar arquivo ausente, leitura parcial,
  acesso temporariamente negado e dados antigos. Nunca tratar dados em cache como atuais.
- Usar `getPrice()` para preços atuais; não extrair números de textos formatados.
- Não chamar `buy()`, `CalculateGains()` ou alterar `Game`: recalcular pode conceder conquistas.
- Exportar versão do protocolo, versão do jogo e timestamp. Validar o protocolo no Python.
- `AllowSteamAchievs: 1` é apropriado para este mod informativo.

## Estrutura e verificação

- `mod/cookie_clicker_optimizer/`: arquivos a copiar para `mods/local` após autorização.
- `cookie_clicker_optimizer/`: leitor Python, descoberta de instalação e terminal.
- `cookie_clicker_optimizer/optimizer.py`: cálculo puro e ordenação, separados da apresentação.
- `cookie_clicker_optimizer/formatting.py`: números compactos e duração humana apenas para exibição.
- `tests/`: testes de falhas de leitura e mod em ambiente JavaScript simulado.
- `py -3 -m unittest discover -s tests -v`
- `node tests/test_mod.cjs` (Node é ferramenta opcional de desenvolvimento).

Testes simulados não comprovam a comunicação real com Electron. Registrar essa limitação
até validar a exportação com o mod autorizado, instalado e habilitado no jogo.

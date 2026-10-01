# Cookie Clicker Optimizer

## Objetivo e escopo atual

Aplicação para Windows 10 que obtém automaticamente dados do Cookie Clicker Steam.
A arquitetura decidida é: objeto `Game` → mod JavaScript → arquivo JSON → Python.
O jogo local investigado é a versão 2.053 (Electron).

Neste MVP, apenas coletar e exibir saldo, CPS, construções e upgrades da loja.
Não implementar ΔCPS, eficiência, ranking, Cookie Monster, GUI, OCR ou compras automáticas.
Python deve usar apenas a biblioteca padrão. Manter coleta, leitura, validação e apresentação separadas.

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
- `tests/`: testes de falhas de leitura e mod em ambiente JavaScript simulado.
- `py -3 -m unittest discover -s tests -v`
- `node tests/test_mod.cjs` (Node é ferramenta opcional de desenvolvimento).

Testes simulados não comprovam a comunicação real com Electron. Registrar essa limitação
até validar a exportação com o mod autorizado, instalado e habilitado no jogo.

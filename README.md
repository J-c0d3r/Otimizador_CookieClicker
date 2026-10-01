# Cookie Clicker Optimizer

Primeiro MVP para Windows 10 e **Cookie Clicker Steam 2.053**: coleta automática de dados
e exibição no terminal. Sem digitar nomes, preços ou CPS manualmente.

```text
Game → mod JavaScript → ponte nativa de arquivo → JSON → leitor Python
```

Este MVP não calcula ΔCPS, eficiência ou ranking. Não usa Cookie Monster, OCR,
interface gráfica ou automação de compras. Nenhum arquivo original do jogo precisa ser editado.

## Requisitos

- Cookie Clicker Steam **2.053**. O mod recusa outras versões até serem validadas.
- Python **3.10 ou superior**; desenvolvimento e testes locais com Python 3.12.
- Nenhuma biblioteca Python externa e nenhum `pip install` necessário.
- Node.js é opcional, apenas para os testes JavaScript; não é necessário para usar o mod/leitor.

## Estrutura

```text
AGENTS.md                          decisões e regras do projeto
mod/cookie_clicker_optimizer/
    info.txt                       metadados do mod
    main.js                        coleta e exportação
cookie_clicker_optimizer/
    __main__.py                    entrada python -m
    cli.py                         argumentos e ciclo de leitura
    paths.py                       descoberta da instalação Steam
    schema.py                      validação dos dados
    reader.py                      leitura, cache e detecção de dados antigos
    display.py                     tabelas no terminal
tests/                             testes em arquivos temporários e jogo simulado
```

## Instalar o mod (somente após autorização)

Os arquivos deste projeto ainda não significam que o mod está instalado. Antes de qualquer
cópia para a pasta do jogo, o responsável pela instalação deve apresentar os destinos e
obter autorização. Não substitua pastas ou arquivos preexistentes sem revisão.

1. Feche o jogo para instalar.
2. Na Steam, abra os arquivos locais do Cookie Clicker.
3. Copie a pasta `mod/cookie_clicker_optimizer` deste projeto para `resources/app/mods/local/`.
4. Confira que `info.txt` e `main.js` estão diretamente dentro da nova pasta, sem pasta duplicada.
5. Abra o jogo, vá a **Options/Opções → Manage mods/Gerenciar mods**, habilite
   **Cookie Clicker Optimizer - Data Bridge** e aplique/reinicie conforme solicitado pelo jogo.
   O mod vem desabilitado por padrão (`Disabled: 1`).
6. Aguarde alguns segundos e execute o leitor.

Na instalação encontrada neste computador, os únicos arquivos do mod a criar são:

```text
E:\SteamLibrary\steamapps\common\Cookie Clicker\resources\app\mods\local\cookie_clicker_optimizer\info.txt
E:\SteamLibrary\steamapps\common\Cookie Clicker\resources\app\mods\local\cookie_clicker_optimizer\main.js
```

Ao funcionar, a ponte do próprio jogo cria/atualiza:

```text
E:\SteamLibrary\steamapps\common\Cookie Clicker\resources\app\file_outputs\CookieClickerOptimizer.txt
```

O conteúdo é **JSON UTF-8**. A extensão `.txt` é imposta pela ponte nativa; não renomeie
o arquivo para `.json`. A pasta `file_outputs` será criada pelo jogo se necessário.
O mod usa `AllowSteamAchievs: 1`; as preferências de ativação são gerenciadas pelo próprio jogo.

## Executar o leitor

Abra PowerShell na pasta deste projeto:

```powershell
py -3 -m cookie_clicker_optimizer
```

A descoberta automática consulta a localização Steam no registro do Windows e suas
bibliotecas em `libraryfolders.vdf`. O leitor nunca instala o mod ou escreve no jogo.

Para informar explicitamente a instalação ou arquivo:

```powershell
py -3 -m cookie_clicker_optimizer --game-dir "E:\SteamLibrary\steamapps\common\Cookie Clicker"
py -3 -m cookie_clicker_optimizer --file "E:\SteamLibrary\steamapps\common\Cookie Clicker\resources\app\file_outputs\CookieClickerOptimizer.txt"
```

Opções úteis:

```powershell
py -3 -m cookie_clicker_optimizer --interval 2 --stale-after 10
py -3 -m cookie_clicker_optimizer --once
py -3 -m cookie_clicker_optimizer --no-clear
py -3 -m cookie_clicker_optimizer --help
```

`Ctrl+C` encerra o leitor. `--once` retorna código 0 para leitura válida e recente, ou 1
para dados ausentes, inválidos ou antigos. `--no-clear` mantém o histórico no terminal.

## Dados e funcionamento

O mod lê o objeto `Game` a cada aproximadamente 2 segundos pelo hook `logic` e envia uma
mensagem `log to file` via `window.api.send`. Não requer acesso direto ao Node no renderer,
servidor HTTP ou alterações em `start.js`/`preload.js`.

O protocolo `schema_version: 1` inclui:

| Campo | Conteúdo |
| --- | --- |
| `game_version`, `exported_at_ms` | Versão do jogo e timestamp Unix em milissegundos |
| `cookies`, `cps` | `Game.cookies` e `Game.cookiesPs` |
| `on_ascend` | Indica tela/animação de ascensão |
| `buildings` | ID, nome interno, nome localizado, quantidade e preço da próxima unidade |
| `upgrades` | ID, nome interno, nome localizado, preço e categoria dos itens em `Game.UpgradesInStore` |

Preços vêm de `getPrice()`, incluindo os descontos já aplicados pelo jogo. Upgrades na
loja incluem itens ainda caros demais para o saldo atual; disponibilidade não significa
que você pode pagar. A lista acompanha `Game.UpgradesInStore`, inclusive categorias especiais.
O preço das construções é sempre de **uma unidade**, independentemente do modo 10/100 da loja.

O CPS é o informado pelo jogo, incluindo buffs; não é cálculo de ganho marginal nem
garantia do fluxo líquido para o saldo (por exemplo, wrinklers). Valores são exportados
numericamente, sem `Beautify`; a apresentação usa separador de milhares `,`, decimal `.`
e notação científica para números grandes. A precisão original é a do JavaScript.

## Falhas esperadas

- **Arquivo ausente:** o leitor aguarda; confira instalação, ativação do mod e caminho.
- **JSON parcialmente escrito/UTF-8 incompleto:** exibe aviso, mantém a última leitura válida
  explicitamente marcada como cache e tenta novamente no próximo ciclo.
- **Arquivo temporariamente inacessível:** comportamento equivalente, sem encerrar o leitor.
- **Sem exportação há mais de 10 segundos:** marca **DADOS ANTIGOS / SEM ATUALIZAÇÃO**.
  Isso detecta falta de atualização, não prova que o processo do jogo foi fechado.
- **Jogo fechado, pausado ou limitado em segundo plano:** a exportação pode parar/atrasar.
  Ajuste `--stale-after` se necessário; ao retomar, a próxima leitura válida recupera a exibição.
- **Versão/protocolo incompatível:** o leitor rejeita os dados; o mod recusa versões diferentes de 2.053.
- **Ascensão:** os dados da loja podem ficar desatualizados; o terminal sinaliza esse estado.

A ponte usa escrita síncrona e não atômica. Mantemos baixa frequência e um único arquivo;
o leitor tolera a janela de escrita parcial. A ponte não confirma sucesso de gravação ao mod:
ausência de arquivo/atualização deve ser investigada no caminho de saída e nas permissões.

## Verificar o MVP

```powershell
py -3 -m unittest discover -s tests -v
node tests/test_mod.cjs
```

Os testes usam arquivos temporários e um objeto `Game` simulado/congelado. Com Node disponível,
o teste Python também valida JSON produzido pelo código real do mod. Esses testes não instalam
arquivos nem acessam a partida.

Após autorização e instalação, a validação real deve confirmar:

1. Criação e renovação do arquivo, com versão 2.053 e valores correspondentes à tela.
2. Atualização automática do saldo, CPS e loja no terminal, sem entrada manual.
3. Aviso de dados antigos após fechar o jogo e recuperação após reabrir.

**Integração real validada em 30/09/2026:** cinco exportações sucessivas a aproximadamente
cada dois segundos, leitura única com código 0 e quatro atualizações no leitor contínuo
sem avisos. Foram recebidos 20 tipos de construção e 13 upgrades. Veja o
[registro da integração](docs/INTEGRATION.md). A comparação visual com a tela e o ciclo
de fechar/reabrir o jogo não foram exercitados nesse teste.

Referências: [documentação oficial de mods](https://orteil.dashnet.org/cookieclickerworkshop.html)
e código local da versão 2.053 (`src/main.js`, `preload.js`, `start.js`, comando `log to file`).

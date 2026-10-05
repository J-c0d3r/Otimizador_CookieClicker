# Cookie Clicker Optimizer

Otimizador inicial para Windows 10 e **Cookie Clicker Steam 2.053**: coleta automática
e ranking de construções por `next_price / current_cps_per_unit`, menor primeiro.
Sem digitar nomes, preços ou CPS manualmente.

```text
Game → mod JavaScript → ponte nativa de arquivo → JSON → leitor Python
```

O ranking usa a produção atual de uma unidade e destaca a construção mais eficiente.
Uma análise adicional compara esperar pelo alvo com comprar uma construção agora e
então juntar para esse mesmo alvo, usando apenas os dados já exportados.
Não calcula ΔCPS nem ranqueia upgrades. Não usa Cookie Monster, OCR, interface gráfica,
compra automática ou comparação de lotes. Nenhum arquivo original do jogo precisa ser editado.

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
    optimizer.py                   cálculo puro de eficiência e ordenação
    strategy.py                    esperar versus uma compra intermediária hipotética
    formatting.py                  números compactos e tempo humano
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

### Atualizar do MVP de leitura para o ranking

O mod deste projeto agora é **versão 3 / protocolo 2** (exportação a cada 1 segundo).
O MVP original usava protocolo 1.
Antes de substituir os arquivos `info.txt` e `main.js` na pasta do mod
instalado, apresente os dois caminhos acima e obtenha autorização para a substituição.
Após a cópia autorizada, reinicie o jogo para carregar o novo JavaScript.

Enquanto o mod antigo estiver instalado, o Python continua mostrando os dados, mas avisa
que o ranking está indisponível. Não basta atualizar apenas o Python. Neste computador,
a versão 2 foi instalada com autorização e validada na partida em 01/10/2026.
A versão 3 está preparada no projeto e aguarda autorização para substituir novamente
apenas os dois arquivos do mod instalado. O leitor atualizado funciona com o protocolo 2
anterior, mas a exportação só passa a 1 segundo após instalar e carregar o novo mod.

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
py -3 -m cookie_clicker_optimizer --interval 1 --stale-after 10
py -3 -m cookie_clicker_optimizer --once
py -3 -m cookie_clicker_optimizer --no-clear
py -3 -m cookie_clicker_optimizer --help
```

`Ctrl+C` encerra o leitor. `--once` retorna código 0 para leitura válida e recente, ou 1
para dados ausentes, inválidos ou antigos. `--no-clear` mantém o histórico no terminal.

## Dados e funcionamento

O mod lê o objeto `Game` a cada aproximadamente 1 segundo pelo hook `logic` e envia uma
mensagem `log to file` via `window.api.send`. Não requer acesso direto ao Node no renderer,
servidor HTTP ou alterações em `start.js`/`preload.js`.

O protocolo `schema_version: 2` inclui:

| Campo | Conteúdo |
| --- | --- |
| `game_version`, `exported_at_ms` | Versão do jogo e timestamp Unix em milissegundos |
| `cookies`, `cps` | `Game.cookies` e `Game.cookiesPs` |
| `on_ascend` | Indica tela/animação de ascensão |
| `buildings` | ID, nomes, quantidade, próximo preço, `unlocked`, `current_cps_per_unit` e `current_total_cps` |
| `upgrades` | ID, nome interno, nome localizado, preço e categoria dos itens em `Game.UpgradesInStore` |

Preços vêm de `getPrice()`, incluindo os descontos já aplicados pelo jogo. Upgrades na
loja incluem itens ainda caros demais para o saldo atual; disponibilidade não significa
que você pode pagar. A lista acompanha `Game.UpgradesInStore`, inclusive categorias especiais.
O preço das construções é sempre de **uma unidade**, independentemente do modo 10/100 da loja.

## Produção por unidade e eficiência

O tooltip de produção do próprio jogo usa:

```text
CPS/unidade = (storedTotalCps / amount) × Game.globalCpsMult
CPS total do tipo = storedTotalCps × Game.globalCpsMult
```

O mod segue essas fórmulas. Com quantidade zero, usa `storedCps × Game.globalCpsMult`
por unidade e total zero; o tooltip não exibe produção por unidade nesse caso.
`storedCps` sozinho é insuficiente porque não inclui o multiplicador global. Leia a
[verificação do código local](docs/CPS_PER_UNIT.md) para os detalhes e linhas consultadas.

A tabela ordena `próximo preço / CPS por unidade` e destaca o menor índice. Inclui todas
as construções desbloqueadas com preço e CPS positivos e índice finito, mesmo sem saldo suficiente
ou com quantidade zero. Exclui bloqueadas e sinaliza quantas ficaram fora do ranking.
Empates são ordenados por ID e indicados no destaque. A tabela é refeita a cada leitura.

O índice tem unidade de segundos e usa buffs atuais; não é retorno marginal por ΔCPS,
não inclui efeitos de uma compra sobre outras construções e não considera tempo para
juntar cookies. Upgrades permanecem apenas na listagem informativa já existente.
Durante ascensão, o ranking é suspenso. Dados antigos ou em cache também suspendem a
recomendação, com aviso explícito. A leitura ocorre a cada 1 segundo por padrão; o limite
de idade permanece em 10 segundos, ajustável com `--stale-after`.

O CPS é o informado pelo jogo, incluindo buffs; não é cálculo de ganho marginal nem
garantia do fluxo líquido para o saldo (por exemplo, wrinklers). Valores são exportados
numericamente, sem `Beautify`. A precisão original do JSON/JavaScript e do cálculo Python
é preservada; nenhuma string de apresentação volta para o cálculo ou a ordenação.

### Formatação no terminal

`formatting.format_number` usa três casas decimais e vírgula decimal: `1,324 B`,
`140,875 M`, `17,615 M`. Os sufixos seguem a escala curta:
K (10³), M (10⁶), B (10⁹), T (10¹²), Qa (10¹⁵), Qi (10¹⁸), Sx (10²¹),
Sp (10²⁴), Oc (10²⁷), No (10³⁰), Dc (10³³). Notação científica é fallback para valores
além desses sufixos ou menores que 0,001, para não exibir um valor positivo como zero.
Arredondamentos na fronteira promovem o sufixo (por exemplo, `999,9996 K` vira `1,000 M`).

A eficiência é mostrada em segundos com três casas (`4.618,418`) e também como duração
(`1h 16m 58s`), arredondada ao segundo mais próximo, com meio segundo arredondado para cima.
Tempos maiores podem incluir dias. Valores extremos em segundos usam formatação compacta.
A coluna **Status** mostra **COMPRÁVEL** quando saldo >= próximo preço, inclusive na
igualdade; caso contrário, **FALTA SALDO**. Esse status não muda a ordenação.

### Verificações antes de recomendar

- Preço da próxima construção positivo e campos numéricos finitos.
- CPS/unidade positivo para cada item ranqueado (CPS zero é válido no JSON, mas não entra).
- Para quantidade > 0, CPS total aproximadamente igual a quantidade × CPS/unidade,
  com tolerância relativa 1e-9 e absoluta 1e-12 para diferenças de ponto flutuante.
- Eficiência coerente com preço / CPS por unidade (tolerância relativa 1e-12), sem
  arredondamento prévio, e valores do ranking correspondentes aos do snapshot.
- Todas as construções elegíveis presentes uma vez e índices em ordem crescente.
- Leitura recente e sem erro. Um snapshot válido em cache não libera a recomendação
  enquanto a leitura atual estiver com erro.

Falhas importantes mostram **AVISO: Ranking suspenso**, sem destacar uma melhor compra.
O leitor continua tentando; a próxima exportação recente e consistente recupera o ranking.
Overflow/underflow da eficiência gera aviso, em vez de ocultar um candidato silenciosamente.

## Esperar ou comprar antes do alvo

`strategy.analyze_strategy` usa o primeiro item do ranking de eficiência como alvo,
independentemente de seu preço caber no saldo. Não altera a ordem desse ranking.
Esta funcionalidade funciona com o protocolo 2 existente e não requer mudar o mod.

Se o alvo já for comprável, o terminal informa isso e não propõe compras intermediárias.
Caso contrário, compara os seguintes cenários, cada um partindo do mesmo snapshot:

```text
Esperar:
    wait_time = (target_price - cookies) / cps

Comprar uma unidade intermediária agora:
    simulated_balance = cookies - candidate_price
    simulated_cps = cps + candidate_current_cps_per_unit
    time_after_purchase = max(0, target_price - simulated_balance) / simulated_cps
```

`cps` é o campo GLOBAL do JSON (`Game.cookiesPs`). Não é o campo `current_total_cps`
de um tipo de construção e não é reconstruído somando os tipos.

Somente construções desbloqueadas que podem ser pagas com o saldo atual entram como
intermediárias. Cada cenário contém uma única compra hipotética, seguida de espera.
Mesmo uma construção com CPS por unidade zero pode aparecer como intermediária,
sem ganho de produção; não entra no ranking de eficiência.

A tabela **Caminho até o alvo** mostra os cenários ordenados pelo tempo exato, com duração
humana e segundos. Destaca o melhor caminho e a economia de tempo em relação a esperar.
Em empate exato, prioriza esperar; se só as compras empatam, usa o ID e sinaliza o empate.
Arredondamentos na exibição não causam empates no cálculo. A análise é refeita a cada leitura.

Exemplo de teste, com alvo de 1.000 cookies, saldo 200 e CPS global 10:

| Cenário | Tempo até o alvo |
| --- | ---: |
| Comprar Banco primeiro (preço 100, CPS/unidade 5) | 1m 0s |
| Esperar | 1m 20s |

Nesse exemplo, o saldo simulado fica 100, o CPS simulado fica 15 e a economia é 20 segundos.

**Limitação explícita no terminal:** `current_cps_per_unit` aproxima o ganho de CPS.
Ainda não há ΔCPS real, upgrades, sequências de compras, mudanças de buffs ou efeitos
indiretos da compra. Preço do alvo e produção são mantidos constantes durante cada
estimativa. Trata-se de tempo estimado até acumular o preço do alvo, não de retorno
financeiro ou de uma estratégia ótima de longo prazo.

Dados antigos, leitura inválida, inconsistências, CPS global zero, ascensão ou resultados
fora do intervalo numérico suspendem a análise com aviso. Nenhuma compra é executada;
o módulo não altera o jogo, o save, o snapshot nem o ranking recebido.

Os testes em `tests/test_strategy.py` cobrem esperar, comprar antes, múltiplos candidatos,
alvo já comprável, falta de intermediárias, CPS zero, empates e mudanças após uma nova
leitura, além de filtros, precisão, dados inválidos e ausência de mutações.

## Falhas esperadas

- **Arquivo ausente:** o leitor aguarda; confira instalação, ativação do mod e caminho.
- **JSON parcialmente escrito/UTF-8 incompleto:** exibe aviso, mantém a última leitura válida
  explicitamente marcada como cache e tenta novamente no próximo ciclo.
- **Arquivo temporariamente inacessível:** comportamento equivalente, sem encerrar o leitor.
- **Sem exportação há mais de 10 segundos:** marca **DADOS ANTIGOS / SEM ATUALIZAÇÃO**.
  Isso detecta falta de atualização, não prova que o processo do jogo foi fechado.
- **Jogo fechado, pausado ou limitado em segundo plano:** a exportação pode parar/atrasar.
  Ajuste `--stale-after` se necessário; ao retomar, a próxima leitura válida recupera a exibição.
- **Versão/protocolo incompatível:** o leitor rejeita os dados; aceita protocolos 1 (sem ranking)
  e 2 (com ranking). O mod recusa versões do jogo diferentes de 2.053.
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

**Integração real do protocolo 1 validada em 30/09/2026:** cinco exportações sucessivas a aproximadamente
cada dois segundos, leitura única com código 0 e quatro atualizações no leitor contínuo
sem avisos. Foram recebidos 20 tipos de construção e 13 upgrades. Veja o
[registro da integração](docs/INTEGRATION.md). A comparação visual com a tela e o ciclo
de fechar/reabrir o jogo não foram exercitados nesse teste.

**Protocolo 2 e ranking validados em 01/10/2026:** três exportações recentes e sucessivas,
com CPS por unidade, CPS total e desbloqueio nos 20 tipos de construção; 10 elegíveis no
ranking. O leitor `--once` exibiu o ranking sem o aviso de mod antigo e terminou com código 0.

Referências: [documentação oficial de mods](https://orteil.dashnet.org/cookieclickerworkshop.html)
e código local da versão 2.053 (`src/main.js`, `preload.js`, `start.js`, comando `log to file`).

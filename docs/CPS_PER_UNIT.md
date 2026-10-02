# CPS por unidade e ranking — Cookie Clicker Steam 2.053

## Verificação no código instalado

Arquivo analisado apenas para leitura em 01/10/2026:
`E:\SteamLibrary\steamapps\common\Cookie Clicker\resources\app\src\main.js`.

| Linhas na versão local | Evidência |
| --- | --- |
| 5057–5060 | `storedCps` recebe `me.cps(me)` e ajustes locais; `storedTotalCps = amount * storedCps`. |
| 5156–5163 | Buffs `multCpS` entram em `mult`, que é atribuído a `Game.globalCpsMult` e aplicado ao CPS global. |
| 8079 e 8092 | Acessibilidade e tooltip usam `(me.storedTotalCps / me.amount) * Game.globalCpsMult` para a produção de uma unidade. |
| 8093 | Tooltip usa `me.storedTotalCps * Game.globalCpsMult` para a produção total daquele tipo. |
| 16701 | A loja desbloqueia uma construção quando `Game.cookiesEarned >= me.basePrice || me.bought > 0`. |

Portanto, **`storedCps` isolado não representa o CPS por unidade exibido**: falta o
multiplicador global. O novo mod usa a expressão exata do tooltip quando `amount > 0`:

```javascript
current_cps_per_unit = (building.storedTotalCps / building.amount) * Game.globalCpsMult;
current_total_cps = building.storedTotalCps * Game.globalCpsMult;
```

Quando `amount == 0`, o jogo não exibe a linha “cada unidade produz”. Nesse caso, a
coleta usa `building.storedCps * Game.globalCpsMult`, que estende o cálculo por unidade
sem dividir por zero. A rotina do jogo calcula `storedCps` para todos os tipos, inclusive
os não possuídos. O total daquele tipo continua zero. Esse valor descreve a unidade nas
condições atuais; não simula efeitos que seriam disparados ao comprar a primeira unidade.

Os números são exportados antes de `LBeautify`/arredondamento de apresentação. O mod
nunca chama a função de recálculo: se `Game.recalculateGains` estiver pendente, aguarda
um próximo hook `logic` com os caches atualizados pelo próprio jogo.

## Regra do ranking

`efficiency = next_price / current_cps_per_unit`.

- Ordenação crescente, com ID como desempate determinístico.
- Elegíveis: desbloqueadas pela regra da loja, preço e CPS por unidade maiores que zero e
  resultado finito. O saldo disponível e a quantidade possuída não são filtros.
- Inclui o multiplicador global atual e seus buffs; portanto o índice pode mudar.
- Não divide pelo CPS total do tipo nem pelo CPS total da partida.
- Não soma o efeito que essa construção causa em outras, mostrado separadamente
  pelo tooltip. Também não simula novas conquistas, compras ou desbloqueios.
- A unidade do índice é segundo, mas ele não é uma previsão de retorno calculada por ΔCPS.
- Ascensão suspende o ranking. Dados antigos/em cache ou inconsistentes também suspendem
  a recomendação com aviso (regra reforçada na melhoria de apresentação/confiabilidade).
- Upgrades continuam na tabela informativa existente; não entram no ranking.

Exemplo de teste:

| Construção | Próximo preço | CPS/unidade | Índice (s) |
| --- | ---: | ---: | ---: |
| Wizard Tower | 1.535.000.000 | 259.000 | 5.926,641 |
| Temple | 1.324.000.000 | 109.000 | 12.146,789 |

## Protocolo e instalação

O mod de versão 2 exporta `schema_version: 2`. Cada construção ganha `unlocked`,
`current_cps_per_unit` e `current_total_cps`. Os demais campos permanecem.

O Python aceita protocolos 1 e 2. Com protocolo 1, mantém a leitura informativa e pede
atualização do mod, sem inventar CPS nem gerar ranking. Protocolo 2 incompleto ou
numericamente inválido é rejeitado pelo validador, preservando o cache identificado.

Os testes cobrem o exemplo acima, ordenação, atualização, filtros, empates, valores
extremos, contrato JSON, expressão do tooltip com multiplicador global, produção total,
quantidade zero e espera pelo recálculo do jogo. O mock `Game` permanece congelado.

**A versão 2 foi instalada e validada na partida em 01/10/2026**, após autorização
específica para substituir apenas `info.txt` e `main.js` do mod. Três exportações
sucessivas do protocolo 2 foram aceitas pelo Python, com os novos campos presentes
em todos os 20 tipos de construção e ranking de 10 construções elegíveis.
Veja o registro em `INTEGRATION.md`. Futuras substituições continuam exigindo autorização.

## Apresentação e confiabilidade — mod versão 3

O protocolo permanece em 2, com a mesma fórmula e precisão dos valores. A cadência
preparada no projeto passa a 1 segundo. Números compactos, duração humana e status de saldo
existem apenas na apresentação; o ranking continua ordenado pelos valores numéricos exatos.

O validador agora exige preço positivo e confere o CPS total de tipos possuídos com
`math.isclose(rel_tol=1e-9, abs_tol=1e-12)`. Antes de exibir o ranking, são verificadas
a correspondência com os dados, a razão preço/CPS, a completude e a ordem crescente.
Uma falha de leitura/consistência ou dados antigos bloqueia a recomendação com aviso.

A versão 3 ainda não foi instalada: falta autorização para substituir os arquivos do mod.
Os testes automatizados verificam a cadência de 1 segundo em ambiente simulado.

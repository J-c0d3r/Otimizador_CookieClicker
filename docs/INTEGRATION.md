# Validação local — 30/09/2026

## Instalação concluída

O usuário autorizou copiar os dois arquivos e realizar o teste de integração, sem
sobrescrever arquivos existentes. Antes da cópia, a pasta de destino e o arquivo de
exportação não existiam. A cópia foi feita com sobrescrita desabilitada.

Destino:

```text
E:\SteamLibrary\steamapps\common\Cookie Clicker\resources\app\mods\local\cookie_clicker_optimizer\info.txt
E:\SteamLibrary\steamapps\common\Cookie Clicker\resources\app\mods\local\cookie_clicker_optimizer\main.js
```

Os dois arquivos instalados foram comparados por SHA-256 com os arquivos do projeto.
Os hashes de `start.js`, `preload.js`, `src/main.js` e `src/index.html` foram comparados
antes e depois da instalação e permaneceram iguais. Nenhum arquivo original foi editado.

## Teste real concluído após ativação

O Cookie Clicker 2.053 foi aberto. Duas tentativas de capturar a janela pelo Computer Use
falharam por timeout (`FrameArrived timed out` / `window capture timed out`).
Não foi possível habilitar o mod pelo menu automaticamente. O usuário habilitou o mod
manualmente em Opções → Gerenciar mods → Cookie Clicker Optimizer - Data Bridge e
autorizou a verificação do arquivo e do leitor.

**A comunicação real Game → arquivo → Python foi validada em 30/09/2026.**

- Arquivo criado: `resources/app/file_outputs/CookieClickerOptimizer.txt`, contendo JSON
  válido do protocolo 1 e jogo 2.053; tamanho observado: 3.588 bytes.
- `py -3 -m cookie_clicker_optimizer --once` descobriu automaticamente a instalação,
  exibiu os dados e terminou com código 0.
- Cinco leituras sucessivas pelo `SnapshotReader`, todas válidas e recentes.
- Timestamps de exportação e datas de modificação avançaram em todas as amostras.
- Intervalos entre exportações: 2.018, 2.008, 2.005 e 2.006 milissegundos
  (aproximadamente dois segundos cada).
- Idade dos snapshots nas leituras: entre 1,106 e 1,872 segundos.
- Dados recebidos: 20 tipos de construção e 13 upgrades na loja, com nomes, IDs e preços.
- CPS observado: 5.804.022,334848403; o saldo avançou de aproximadamente 2,999 bilhões
  para 3,046 bilhões durante a amostragem, sem compras ou cliques executados pelo teste.
- O leitor contínuo (`--interval 2 --no-clear`) foi executado por sete segundos:
  quatro telas de exportação recente e nenhum aviso. Apenas esse processo de teste
  do Python foi encerrado ao final; o jogo permaneceu aberto.

Nenhum arquivo dentro da instalação foi editado nesta verificação. O próprio jogo
continuou atualizando o arquivo de exportação pelo mod previamente autorizado.

## Limites da validação

- Não foi feita comparação visual campo a campo com a tela do jogo.
- Fechamento/reabertura do jogo não foram exercitados nesta verificação. Dados antigos,
  arquivo ausente e escrita parcial já têm cobertura nos testes automatizados do leitor.

Não reinstalar ou atualizar os arquivos já presentes sem nova autorização específica.

## Atualização para protocolo 2 — 01/10/2026

O usuário autorizou explicitamente substituir somente `info.txt` e `main.js` do mod
instalado. Ambos foram copiados da versão 2 no projeto e conferidos por SHA-256:

| Arquivo do mod | SHA-256 instalado |
| --- | --- |
| `info.txt` | `D0DBC4895CF1FB46D43BDBC2C42B4BA839C14B5A7D1D017A377FD45340E700A9` |
| `main.js` | `F4F7269B634013CEF74F51984623B729FE3743E0EB59F961D553B28932E26396` |

O jogo estava fechado e foi aberto para carregar a atualização. Nenhum arquivo original
foi editado. `start.js`, `preload.js`, `src/main.js` e `src/index.html` permaneceram com
os mesmos hashes antes e depois. O JSON de saída foi gerado pelo próprio jogo; não foi
reescrito manualmente pelo teste.

Validação real:

- Três snapshots recentes de `schema_version: 2`, timestamps `1790883667391`,
  `1790883669397` e `1790883671397`; intervalos de 2.006 e 2.000 milissegundos.
- `current_cps_per_unit`, `current_total_cps` e `unlocked` presentes e aceitos pelo
  validador Python nos 20 tipos de construção.
- Conferência numérica de `current_total_cps ≈ amount × current_cps_per_unit`
  em todos os tipos, incluindo os não possuídos.
- 10 construções elegíveis, ordenadas pelo índice preço/CPS por unidade.
- Melhor na amostra: Torre de bruxos, preço 1.535.289.161, CPS/unidade
  332.427,5021335999 e índice 4.618,418004365294 segundos.
- `py -3 -m cookie_clicker_optimizer --once` retornou código 0 e exibiu o ranking
  sem o aviso de protocolo antigo.

O jogo permaneceu aberto. Não foram efetuadas compras, cliques no cookie ou alterações
de produção. A comparação visual campo a campo do tooltip não faz parte deste teste;
a fórmula foi verificada no código local conforme `CPS_PER_UNIT.md`.

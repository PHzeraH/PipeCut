# PipeCut

**Kit para vídeo vertical (9:16) conduzido por agente. Instale com segurança e confira cada vídeo antes de ele sair.**

[![CI](https://github.com/PHzeraH/PipeCut/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/PHzeraH/PipeCut/actions/workflows/ci.yml)
· Versão **0.1.0** · [English](README.md)

> **Código-fonte disponível, mas não é open source.** O PipeCut usa a
> [PolyForm Noncommercial License 1.0.0](LICENSE). Uso pessoal, hobby, pesquisa, educação e outros usos
> não comerciais são livres. Uso comercial precisa de autorização por escrito: veja [COMMERCIAL.md](COMMERCIAL.md) (em inglês).

**Nesta página:**
[O que é](#o-que-é-o-pipecut) ·
[Onde o projeto está hoje](#onde-o-projeto-está-hoje) ·
[Como funciona](#como-funciona) ·
[Passo a passo](#passo-a-passo) ·
[O que o portão confere](#o-que-o-portão-de-qualidade-confere) ·
[Guia de estilo](#seu-próprio-guia-de-estilo) ·
[Com um agente de IA](#usando-com-um-agente-de-ia) ·
[Problemas comuns](#problemas-comuns) ·
[Compromissos](#compromissos)

---

## O que é o PipeCut

Quem corta lives, podcasts ou gravações longas em vídeos curtos verticais (Reels, Shorts, TikTok) esbarra
sempre nos mesmos erros: vídeo no tamanho errado, volume baixo, corte no meio da palavra, final seco, texto
em cima dos botões do aplicativo, tela preta ou imagem congelada no meio.

O PipeCut transforma essas regras em **números medidos**. Ele é um conjunto de:

- **regras escritas**: um guia de estilo em YAML e as regras que um agente de IA segue;
- **um instalador seguro**, que põe tudo só dentro da pasta do projeto;
- **ferramentas** que um agente de IA (por exemplo o Claude Code) ou uma pessoa usa para produzir vídeos
  verticais curtos, **um vídeo por vez**, e **conferir cada vídeo** antes da entrega.

A ideia central: **nenhum vídeo sai sem passar pelo portão de qualidade.** O portão mede o vídeo pronto,
diz `PASS` ou `FAIL` e aponta o segundo exato de cada problema.

## Onde o projeto está hoje

**Versão 0.1.0: a base.** Só entra no repositório o que já funciona e tem teste.

| Parte | Situação | O que faz |
|---|---|---|
| **Instalador** (`bootstrap.ps1`, `bootstrap.sh`) | ✅ pronto | Instala as ferramentas **só dentro da pasta do projeto**. Mostra o plano e cada licença antes, pergunta antes de mudar qualquer coisa, baixa só versões fixadas das fontes oficiais e confere o sha256 de cada arquivo. Tem `--dry-run`, `doctor` e `uninstall`. |
| **Portão de qualidade** (`pipecut_qc`) | ✅ pronto | Confere um vídeo vertical pronto: 12 checagens medidas e 4 itens para olho humano. Grava `report.md` e `report.json`. |
| **Exemplo completo** (`examples/synthetic`) | ✅ pronto | Gera uma "gravação bruta" sintética, faz um corte **errado** (reprova) e um **certo** (passa) e roda o portão nos dois. |
| **Regras do agente** (`CLAUDE.md`) | ✅ pronto | O que um agente de IA pode e não pode fazer na sua máquina. |
| **Testes e CI** | ✅ pronto | Testes com mídia sintética; CI em Windows, macOS e Linux, inclusive uma instalação do zero. |
| **Movimento** (`skills/motion`) | 🧩 componentes prontos, em desenvolvimento para a 0.2 | Legenda palavra por palavra, transição entre tela dividida e câmera cheia com som, replay lento e o [layout de react de clipe](docs/layouts/clip-reaction.md), como componentes do Remotion. |
| Conferir a gravação bruta, transcrever, escolher trechos, cortar, títulos animados, painel | 🔜 versão 0.2 | Planejado no [roteiro](docs/roadmap.md). |

Em resumo: **hoje o PipeCut instala as ferramentas e confere vídeos prontos**, feitos em qualquer editor
(Premiere, CapCut, DaVinci, ffmpeg...). Os componentes de movimento já servem para quem renderiza por código.
A edição automática é o próximo passo.

## Como funciona

```
  gravação longa ──► [0.2: conferir bruto → transcrever → escolher trecho → cortar → legendar]
                                                                                  │
  vídeo vertical pronto (de qualquer editor) ◄────────────────────────────────────┘
          │
          ▼
  ┌─────────────────────────┐     lê os números do guia de estilo (style/*.style.yaml)
  │  portão de qualidade    │◄─── e, se houver, os metadados do vídeo (cortes, palavras, títulos)
  │  (pipecut_qc)           │
  └───────────┬─────────────┘
              ▼
   report.md + report.json   ──►  PASS: pode entregar
                                  FAIL: corrija o que o relatório aponta e rode de novo
```

1. **O instalador** (`bootstrap`) cria as pastas `.venv/` (Python) e `.pipecut/` (ferramentas, como o
   FFmpeg no Windows). Não mexe em nada fora da pasta do projeto.
2. **O guia de estilo** (`style/example.style.yaml`) guarda as regras como números: tamanho 1080x1920,
   volume −14 LUFS, respiro de 0,8 a 1,2 s depois da última palavra, título da capa entre 58% e 72% da altura...
3. **O portão** (`pipecut_qc`) usa o FFmpeg para medir o vídeo e compara cada medida com o guia.
   Ele **nunca altera o vídeo**: só lê o vídeo e escreve o relatório.
4. **O relatório** dá o resultado de cada item, com o valor medido, a regra e o segundo exato de cada falha.

### Estrutura do repositório

| Pasta / arquivo | O que tem |
|---|---|
| `bootstrap.ps1`, `bootstrap.sh`, `bootstrap/` | O instalador (Windows e macOS/Linux; a lógica é a mesma, em Python) |
| `manifest.lock.json` | O que pode ser instalado: versão, endereço oficial, licença e sha256 |
| `skills/quality-gate/` | O portão de qualidade (`pipecut_qc`), a documentação dele (`SKILL.md`) e os testes |
| `skills/motion/` | Legenda, transições, replay lento e rodapé (Remotion), com exemplo |
| `style/example.style.yaml` | Guia de estilo de exemplo: copie e mude os números |
| `templates/metadata.example.json` | Modelo dos metadados opcionais de um vídeo |
| `examples/synthetic/` | Exemplo completo, antes e depois |
| `CLAUDE.md` | Regras para agentes de IA |
| `docs/` | Como o instalador funciona, layouts e o roteiro |
| `tests/`, `.github/` | Testes do repositório e CI |

## Passo a passo

O guia de instalação detalhado (o que cada passo baixa, o que cria, como conferir e como desfazer) está em
**[INSTALL.md](INSTALL.md)** (em inglês). Aqui vai o caminho resumido, do zero até conferir o seu vídeo.

### 1. Instale o que o PipeCut precisa

- **Python 3.11 ou mais novo** ([python.org](https://www.python.org/downloads/)). No Windows, marque "Add python.exe to PATH".
- **Git** ([git-scm.com](https://git-scm.com/downloads)).
- **FFmpeg**:
  - Windows: não precisa fazer nada, o instalador baixa uma versão fixada para dentro da pasta do projeto;
  - macOS: `brew install ffmpeg`;
  - Linux: `sudo apt install ffmpeg` (ou o gerenciador de pacotes da sua distribuição).

### 2. Baixe o projeto

```sh
git clone https://github.com/PHzeraH/PipeCut.git
cd PipeCut
```

### 3. Veja o plano antes de instalar (não muda nada)

```powershell
.\bootstrap.ps1 --dry-run          # Windows (PowerShell)
```
```sh
sh bootstrap.sh --dry-run          # macOS / Linux
```

Aparece tudo o que seria feito: cada download com endereço e licença, cada comando e cada pasta.

### 4. Instale

```powershell
.\bootstrap.ps1                    # Windows
```
```sh
sh bootstrap.sh                    # macOS / Linux
```

Ele pergunta antes de instalar e pede o aceite de cada licença. Rodar de novo é seguro: o que já está
instalado aparece como `SKIP`.

### 5. Confira se ficou tudo certo

```powershell
.\bootstrap.ps1 doctor             # Windows
```
```sh
sh bootstrap.sh doctor             # macOS / Linux
```

O esperado é ver `Project venv: present`, `pipecut-qc: importable` e `PyYAML: 6.0.4`.

### 6. Rode o exemplo (recomendado: 1 a 3 minutos, não baixa nada)

```powershell
.\.venv\Scripts\python examples\synthetic\run_example.py       # Windows
```
```sh
.venv/bin/python examples/synthetic/run_example.py             # macOS / Linux
```

O resultado esperado é:

```
BEFORE: FAIL (expected FAIL)   AFTER: PASS (expected PASS)
```

O *antes* reprova em formato (608x1080, sem tags de cor), respiro no final (o som vai até o último quadro) e
volume (cerca de −29 LUFS). O *depois* passa em tudo que é medido. Os vídeos e relatórios ficam em
`examples/synthetic/outputs/`.

### 7. Confira o seu vídeo

```powershell
.\.venv\Scripts\python -m pipecut_qc caminho\do\seu_video.mp4 --style style\example.style.yaml --format cut
```
```sh
.venv/bin/python -m pipecut_qc caminho/do/seu_video.mp4 --style style/example.style.yaml --format cut
```

- `--format cut`: corte de uma gravação mais longa (padrão: 90 a 175 s).
- `--format news`: vídeo de apresentador, como notícia ou tutorial (até 90 s, pausas de no máximo 0,2 s).

O portão imprime `PASS` ou `FAIL` e onde está o relatório. Código de saída: `0` = PASS, `1` = FAIL, `2` = erro.

### 8. Leia o relatório

O relatório fica numa pasta `<nome do vídeo>_qc` ao lado do vídeo (ou onde você indicar com `--out`):

```
FAIL  before_qc/report.md
 1 format         FAIL  608x1080 yuv444p untagged     expected 1080x1920, yuv420p, bt709
 6 ending_breath  FAIL  0.00 s                        expected 0.8–1.2 s after the last word
10 loudness       FAIL  -29.4 LUFS                    expected -14 ±0.5 LUFS, peak ≤ -1 dBTP
```

Cada linha traz o valor medido, a regra e, quando falha, o segundo exato no vídeo. Corrija no seu editor,
exporte de novo e rode o portão outra vez. `NOT_APPLICABLE` quer dizer que o item não foi medido: falta
informação ou o item precisa de olho humano. O motivo sempre aparece no relatório.

### 9. (Opcional) Dê mais informações para conferir mais itens

Algumas checagens precisam saber onde estão os cortes, as palavras e os textos. Passe um JSON com `--meta`
(modelo em [`templates/metadata.example.json`](templates/metadata.example.json)):

```json
{
  "cuts": [12.40, 25.03],
  "words": [{"start": 0.10, "end": 0.42, "text": "olá"}],
  "title": ["LINHA UM", "LINHA DOIS"],
  "cover_title": ["LINHA UM", "LINHA DOIS"],
  "folder_name": "LINHA UM LINHA DOIS",
  "text_boxes": [{"name": "legenda", "x0": 200, "y0": 1510, "x1": 880, "y1": 1650, "t": 3.0}],
  "cover_title_box": {"y0": 1180, "y1": 1320, "image_height": 1920}
}
```

```sh
.venv/bin/python -m pipecut_qc video.mp4 --style style/example.style.yaml --meta video.meta.json
```

Todas as chaves são opcionais. Os tempos são em segundos do vídeo pronto.

### 10. Para remover

```powershell
.\bootstrap.ps1 uninstall --dry-run   # mostra o que seria apagado
.\bootstrap.ps1 uninstall             # pergunta e apaga .venv e .pipecut
```
```sh
sh bootstrap.sh uninstall --dry-run
sh bootstrap.sh uninstall
```

Só `.venv/` e `.pipecut/` são apagados. Seus vídeos e relatórios ficam.

## O que o portão de qualidade confere

| # | Item | Precisa de | Regra (vem do guia de estilo) |
|---|---|---|---|
| 1 | Formato | - | 1080x1920, yuv420p, cor BT.709 |
| 2 | Duração | - | faixa por formato (corte: 90–175 s; apresentador: até 90 s) |
| 3 | Áudio e vídeo juntos | - | começam juntos (±1 quadro) e têm a mesma duração (±0,15 s) |
| 4 | Pontos de corte | `cuts` (+ `words` no corte) | corte no silêncio / nenhuma palavra atravessa um corte |
| 5 | Pausas | - | apresentador: nenhuma pausa maior que 0,2 s, exceto a final |
| 6 | Respiro no final | - (`words` deixa exato) | 0,8 a 1,2 s de imagem depois da última palavra |
| 7 | Título = capa = pasta | dois de `title`, `cover_title`, `folder_name` | mesmo texto |
| 8 | Área segura | `text_boxes` | texto longe das bordas e dos botões do aplicativo |
| 9 | Título da capa | `cover_title_box` | centro do título entre 58% e 72% da altura |
| 10 | Volume | - | −14 ±0,5 LUFS, pico ≤ −1 dBTP |
| 11 | Tela preta | - | nenhuma imagem preta de 0,05 s ou mais (o fim é liberado) |
| 12 | Imagem congelada | - | nenhuma imagem parada de 0,35 s ou mais (o fim é liberado) |
| 13 | História e lances | olho humano | toda reação aparece junto com o lance que a causou |
| 14 | Texto sobre o rosto | olho humano | nada sobre olhos e boca |
| 15 | Legenda certa | olho humano | a legenda bate com a fala |
| 16 | Expressão no final | olho humano | boca fechada e gesto parado no último quadro |

Os itens 13 a 16 sempre saem como `NOT_APPLICABLE`, com o motivo, e **nunca contam como aprovados**:
confira à mão. Detalhes e todas as opções: [skills/quality-gate/SKILL.md](skills/quality-gate/SKILL.md).

## Seu próprio guia de estilo

Copie `style/example.style.yaml`, mude os números e passe o arquivo com `--style`:

```yaml
loudness:
  integrated_lufs: -14.0       # alvo de volume
  tolerance_lu: 0.5
  true_peak_max_dbtp: -1.0
durations_s:
  cut: [90, 175]               # duração aceita para cortes
  news: [0, 90]                # duração aceita para apresentador
safe_area_px:
  top: 220
  bottom: 250
  right: 140                   # protege os botões do app na metade de baixo
```

Chave que falta usa o valor do exemplo. Erro de digitação dentro de uma seção do portão dá erro, para que
nenhuma regra seja desligada sem querer.

## Usando com um agente de IA

Abra a pasta no Claude Code (ou outro agente) e peça, por exemplo:

> "Siga o INSTALL.md e instale o PipeCut."
>
> "Rode o portão de qualidade em `meu_video.mp4` e me diga o que corrigir."

O agente lê o [`CLAUDE.md`](CLAUDE.md) e é obrigado a:

- mostrar o plano e as licenças e **esperar o seu "sim"** antes de instalar;
- nunca usar administrador nem mudar o PATH;
- nunca enviar seus arquivos para lugar nenhum;
- trabalhar **um vídeo por vez** e rodar o portão antes de qualquer entrega (`FAIL` bloqueia a exportação);
- nunca editar o relatório para passar: corrigir a causa e rodar de novo.

## Problemas comuns

| Mensagem | O que fazer |
|---|---|
| `Python 3.11 or newer was not found` | Instale o Python pelo python.org. No Windows, marque "Add python.exe to PATH" ou use o `py`. |
| PowerShell: "running scripts is disabled on this system" | Use `powershell -ExecutionPolicy Bypass -File .\bootstrap.ps1` (vale só para esse comando; nada é salvo). |
| `ffmpeg and ffprobe not found` | Windows: rode o instalador de novo. macOS/Linux: instale o FFmpeg, ou aponte com `PIPECUT_FFMPEG` e `PIPECUT_FFPROBE`. |
| `HTTP Error 503` ao baixar o FFmpeg | O site que distribui o FFmpeg está fora do ar. Espere alguns minutos e rode o instalador de novo: o que já foi feito é pulado. |
| `sha256 mismatch` | O download veio corrompido ou mudou na origem. Nada foi instalado e o arquivo foi apagado. Tente mais tarde; se repetir, abra uma issue. |
| `REFUSED: hash is TO_VERIFY` | Você pediu um componente planejado, que ainda não faz parte desta versão. Veja o [roteiro](docs/roadmap.md). |

## Compromissos

- **Só a pasta do projeto.** Tudo vai para `.venv/` e `.pipecut/` dentro da pasta do PipeCut.
  Sem administrador, sem `sudo`, sem mudar PATH, perfis do terminal ou configurações globais.
- **Fixado e conferido.** Downloads só dos endereços oficiais listados no `manifest.lock.json`, em versões fixadas,
  conferidos pelo sha256 antes do uso. Itens sem hash conferido são recusados, a não ser que você passe `--allow-unverified`.
- **Você vê tudo antes.** O plano, cada comando, endereço, pasta e licença aparecem antes de qualquer mudança.
- **Privado.** Sem telemetria, sem envio de arquivos, sem métricas. Nenhum script remoto é baixado e executado.
- **Fácil de remover.** `uninstall` apaga `.venv/` e `.pipecut/` e mais nada.

## Software de terceiros

Este repositório **não contém código, modelo nem binário de terceiros**. O instalador baixa cada ferramenta do
autor, na sua máquina, sob a licença do autor, e registra o seu aceite. Veja [LICENCAS.md](LICENCAS.md)
(licenças, com os pontos de atenção) e [CREDITOS.md](CREDITOS.md) (créditos).

## Documentação

| Assunto | Onde |
|---|---|
| Instalar, conferir, desfazer | [INSTALL.md](INSTALL.md) |
| Portão de qualidade: checagens, opções, metadados | [skills/quality-gate/SKILL.md](skills/quality-gate/SKILL.md) |
| Movimento: legenda, transições, replay, sons | [skills/motion/SKILL.md](skills/motion/SKILL.md) |
| Layout de react de clipe | [docs/layouts/clip-reaction.md](docs/layouts/clip-reaction.md) |
| Exemplo completo | [examples/README.md](examples/README.md) |
| Formato do guia de estilo | [style/example.style.yaml](style/example.style.yaml) |
| Como o instalador funciona | [docs/bootstrap.md](docs/bootstrap.md) |
| Regras para agentes de IA | [CLAUDE.md](CLAUDE.md) |
| Roteiro (o que vem na 0.2) | [docs/roadmap.md](docs/roadmap.md) |
| Contribuir, segurança, conduta | [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| Mudanças por versão | [CHANGELOG.md](CHANGELOG.md) |

## Licença

[PolyForm Noncommercial 1.0.0](LICENSE). Para uso comercial, veja [COMMERCIAL.md](COMMERCIAL.md).

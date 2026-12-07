# PipeCut

**Kit para vídeo vertical (9:16) conduzido por agente. Instale com segurança e confira cada vídeo antes de ele sair.**

[![CI](https://github.com/PHzeraH/PipeCut/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/PHzeraH/PipeCut/actions/workflows/ci.yml)
· Versão **0.1.0** · [English](README.md)

> **Código-fonte disponível, mas não é open source.** O PipeCut usa a
> [PolyForm Noncommercial License 1.0.0](LICENSE). Uso pessoal, hobby, pesquisa, educação e outros usos
> não comerciais são livres. Uso comercial precisa de autorização por escrito: veja [COMMERCIAL.md](COMMERCIAL.md) (em inglês).

## O que é o PipeCut

O PipeCut é um conjunto de regras, um instalador e ferramentas que um agente de IA (por exemplo o Claude Code)
ou uma pessoa segue para transformar gravações longas em vídeos verticais curtos, um vídeo por vez, e para
**medir** cada vídeo contra um guia de estilo escrito antes da entrega.

A versão 0.1 traz as peças em que todo o resto se apoia:

| Parte | O que faz |
|---|---|
| **Instalador** (`bootstrap.ps1`, `bootstrap.sh`) | Instala as ferramentas **só dentro da pasta do projeto**. Mostra o plano completo e cada licença antes, pergunta antes de mudar qualquer coisa, baixa só versões fixadas das fontes oficiais e confere o sha256 de cada uma. Tem `--dry-run`, `doctor` e `uninstall`. |
| **Portão de qualidade** (`skills/quality-gate`, `pipecut_qc`) | Confere qualquer vídeo vertical pronto e grava `report.md` + `report.json`: 12 checagens medidas (formato, duração, alinhamento de áudio e vídeo, pontos de corte, pausas, respiro no final, título = capa = pasta, área segura, faixa do título da capa, loudness, quadros pretos, quadros congelados) e 4 itens marcados para olho humano. Toda falha vem com o tempo exato. |
| **Exemplo completo** (`examples/synthetic`) | Da gravação bruta ao vídeo vertical conferido, com um *antes* (recorte ingênuo, reprova) e um *depois* (feito do jeito certo, passa). Mídia sintética gerada na sua máquina. |
| **Regras do agente** (`CLAUDE.md`) | O que um agente pode e não pode fazer na sua máquina: consentimento, arquivos, privacidade, um vídeo por vez. |

O que vem depois (transcrição, corte, legendas, títulos animados, escolha de trechos, painel local) está no
[roteiro](docs/roadmap.md). Nada neste repositório está pela metade: se está aqui, funciona e tem teste.

## Como começar

Guia completo, passo a passo (cada passo diz o que baixa, o que cria, como conferir e como desfazer):
**[INSTALL.md](INSTALL.md)** (em inglês).

Você precisa de **Python 3.11+** e **Git**. Também precisa do FFmpeg: no Windows o instalador pode baixar uma versão
fixada para dentro da pasta do projeto; no macOS e no Linux instale você mesmo (`brew install ffmpeg`, `sudo apt install ffmpeg`).

**Windows (PowerShell)**

```powershell
git clone https://github.com/PHzeraH/PipeCut.git
cd PipeCut
.\bootstrap.ps1 --dry-run        # mostra o plano; não muda nada
.\bootstrap.ps1                  # pergunta antes de instalar
.\.venv\Scripts\python examples\synthetic\run_example.py
.\.venv\Scripts\python -m pipecut_qc caminho\do\seu_video.mp4 --style style\example.style.yaml
```

**macOS / Linux**

```sh
git clone https://github.com/PHzeraH/PipeCut.git
cd PipeCut
sh bootstrap.sh --dry-run
sh bootstrap.sh
.venv/bin/python examples/synthetic/run_example.py
.venv/bin/python -m pipecut_qc caminho/do/seu_video.mp4 --style style/example.style.yaml
```

O portão imprime `PASS` ou `FAIL` e o caminho do relatório. Código de saída `0` = PASS, `1` = FAIL, `2` = erro.

### Com um agente de IA

Abra a pasta no Claude Code (ou outro agente) e peça para *"seguir o INSTALL.md"*. O agente lê o
[`CLAUDE.md`](CLAUDE.md): ele tem de mostrar o plano e as licenças e esperar o seu "sim" antes de instalar,
e nunca usa administrador, nunca muda o PATH e nunca envia seus arquivos para lugar nenhum.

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

## Licença

[PolyForm Noncommercial 1.0.0](LICENSE). Para uso comercial, veja [COMMERCIAL.md](COMMERCIAL.md).

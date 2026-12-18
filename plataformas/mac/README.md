# Horizonte — macOS

O app do Mac sai do mesmo código (`app/`, `companion/`, `main.py`). O que é só do Mac:

| O quê | Onde |
|---|---|
| Dependências | `requirements-macos*.txt` na raiz (núcleo, transcrição, MLX, locutores) |
| GPU Apple (MLX) | `app/asr_backends.py`, `app/mlx_worker.py` — usados só quando `sys.platform == 'darwin'` |
| Pacote `.app` / DMG | `tools/macos/` |
| Rodar em modo aberto (dev) | `Abrir Horizonte (dev).command` na pasta de trabalho do Mac (Python 3.12 do Homebrew + ambientes `runtimes/`) |

Os ambientes pesados (Python dos locutores, MLX, modelos) **não** ficam no Git: cada Mac monta os seus pelas listas de dependências.
Diferenças de comportamento entre Mac e Windows ficam registradas em `docs/MACOS_WINDOWS_PARITY.md`.

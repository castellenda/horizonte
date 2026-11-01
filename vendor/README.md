# vendor/ — dependências atualizadas só nesta candidata (r5)

| Pacote | Versão | Por quê |
|---|---|---|
| yt-dlp | 2026.10.26 (wheel oficial do PyPI, sem alterações) | A `.venv` compartilhada tem 2026.8.19. Atualizar a `.venv` mudaria todas as candidatas e a versão em uso; aqui a atualização fica isolada na r5. Compatível com `yt-dlp-ejs` 0.8.0 e `curl_cffi` 0.16.3 já instalados. |

`main.py` coloca esta pasta à frente do `sys.path` (inclusive nos processos de download e transcrição, que também partem de `main.py`). Para voltar à versão da `.venv`, basta apagar `vendor/yt_dlp*`. Licença do yt-dlp: Unlicense (`yt_dlp-2026.10.26.dist-info`).

# Checkpoint técnico da integração 0.9.5 — etapa 2

Base: 6194bc8 / v0.9.5-community1-poc-candidate. Branch feature/0.9.5-advanced-transcription, nova tag v0.9.5-stage2-integration-candidate; não substitui aprovação humana da interface/qualidade.

validation.json separa suíte local, execução fonte, dez cenários no EXE, reconferência final e limites. comparison.json conserva sete comparações com a PoC aprovada, sem texto de mídia. build.json relaciona fonte do EXE e SHA-256. artifacts.json identifica a candidata e recursos externos; CHECKPOINT.json da raiz sela as fontes e preserva hashes dos artefatos anteriores.

Dados/modelos/env/projetos e capturas são externos ao Git em data/integration-095 e data/diarization-095. A candidata depende do workspace/runtime existente. Restaurar apenas o Git não restaura os pesos nem transforma a candidata em distribuição independente.

Recuperar código usando a nova tag ou o bundle incremental de fonte em ../backups; conferir o bundle e executar tools/check_checkpoint.py --artifacts no checkout correspondente, sem reset destrutivo sobre alterações locais. Nenhum token, mídia, transcrição ou ambiente Python está no bundle. Instalador e Companion anteriores preservados.

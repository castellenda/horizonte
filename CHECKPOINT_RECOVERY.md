# Recuperação Git — 0.8.1 r2 candidata

Bundle incremental: `../backups/Git-checkpoint-0.8.1-r2/HorizonteDownloader-0.8.1-r2.bundle`. O relatório RECOVERY_VALIDATION.json nessa pasta registra commit, tag, SHA-256 e clone verificado. Os checkpoints 0.7/0.8/0.8.1 permanecem preservados.

O bundle contém fontes/documentos/manifestos; não contém modelos, venv, DLLs, instaladores ou dados pessoais. Está no mesmo C: e não protege contra perda física desse disco. Recursos externos precisam ser preservados separadamente.

Recuperar sempre em pasta nova, nunca sobrepor a instalação ou dados atuais:

```powershell
git bundle verify CAMINHO/HorizonteDownloader-0.8.1-r2.bundle
git clone CAMINHO/HorizonteDownloader-0.8.1-r2.bundle PASTA_NOVA
git -C PASTA_NOVA switch --detach v0.8.1-r2-candidate
python PASTA_NOVA/tools/check_checkpoint.py
```

Procedimento e limites: PROJECT_STATE.md, BUILD.md e TESTS.md. A candidata não implica aprovação do usuário, instalação/desinstalação ou redistribuição pública.

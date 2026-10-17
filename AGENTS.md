# Horizonte Downloader — continuidade obrigatória

## Início de toda atualização

1. Leia somente este arquivo, `PROJECT_STATE.md`, `BUILD.md` e `TESTS.md` inicialmente.
2. Confirme o diretório com `git rev-parse --show-toplevel`; consulte `git status --short --branch`, `git log -5 --oneline --decorate` e `git tag --list`.
3. Execute `.venv\Scripts\python.exe tools/check_checkpoint.py`. Se o Python local não estiver disponível, use outro Python 3.12+ para essa verificação (somente biblioteca padrão). Consulte `checkpoints/v0.8.1-youtube-test/validation.json` para a candidata atual e `checkpoints/v0.8.1-r2/validation.json` para a base visual.
4. Delimite a alteração pelo mapa de componentes. Consulte `git diff`, `git log -- <arquivo>` e apenas os módulos relacionados. Não releia indiscriminadamente o projeto, dependências ou logs antigos.

## Segurança e escopo

- A tag `v0.7-approved` preserva a base aprovada pelo usuário. O código atual é a candidata de diagnóstico 0.8.1, checkpoint `v0.8.1-youtube-test-candidate`, sobre a base visual r2. O bloqueio YouTube continua reproduzido, sem restauração demonstrada. Consulte CHECKPOINT.json e YOUTUBE-DIAGNOSTIC-0.8.1.md; não promova candidato a aprovado por conta própria. Os limites de validação técnica continuam descritos em PROJECT_STATE: aprovação do aplicativo não significa aprovação de instalação/desinstalação ou liberação de licenças.
- Não altere funcionalidades, dependências, modelos, CUDA, Python global, PATH global ou configurações de segurança sem necessidade autorizada. Não modifique as versões 0.5/0.6 nem experiências no E.
- Preserve arquivos e alterações do usuário. Um diretório Git sujo exige identificar a autoria/escopo antes de prosseguir; nunca use reset --hard, clean -fd, force-push ou checkout destrutivo como rotina.
- Nenhum cookie, sessão, credencial, download, transcrição, modelo, venv ou instalador entra no Git. Nunca execute `git add -f` para contornar exclusões sem justificativa revisada.
- Não crie outro repositório dentro deste. Sem envio a serviço remoto ou identidade pessoal presumida. Identidade técnica local foi configurada apenas neste repositório.

## Checkpoint e testes proporcionais

- Não faça backup integral repetitivo quando Git, tag, manifestos e bundle estiverem consistentes. Antes de editar, crie uma branch a partir da base confiável e faça commits pequenos/revisáveis. Dados externos que serão alterados exigem proteção própria e seletiva.
- Se houver divergência de hashes, tag ausente, arquivos não versionados necessários ou estado desatualizado, investigue a divergência com Git/manifestos. Faça verificações adicionais e backup seletivo do que Git não protege. Não descarte alterações para forçar uma aparente consistência.
- Use a matriz em TESTS.md; documentação não exige rodar modelos nem compilar instalador. Amplie os testes apenas por risco, falha, mudança de dependência ou evidência insuficiente.
- Antes de entregar: revise diff e exclusões, execute testes pertinentes, atualize PROJECT_STATE/BUILD/TESTS e registre o que foi ou não executado. Um teste não executado não é aprovado.
- Registre commit e tag anotada imutável após aprovação. Não mova/reutilize uma tag aprovada. Gere um novo bundle Git pequeno e verifique-o; mantenha artefatos pesados externos com hash e origem.
- Procedimento completo e recuperação: seção final de PROJECT_STATE.md. O Git protege o código; não substitui cópia externa dos modelos, binários e dados pessoais.

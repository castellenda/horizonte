# Política vigente — 31/10/2026

O fluxo atual está em [MACOS_ENVIRONMENT_POLICY.md](MACOS_ENVIRONMENT_POLICY.md). A regra anterior de snapshot integral de venv e poda automática foi substituída por pedido explícito do proprietário. As entradas create/finalize do script legado estão desativadas. Os backups r4 e original RC6 continuam protegidos. Os textos abaixo são históricos e servem como referência de restauração; não executar suas rotinas antigas de exclusão.

---

# Política de backup macOS — RC6

Aplicável a cada atualização desta cópia. Uma versão ativa em source/RC6-macos e um backup rotativo da revisão imediatamente anterior em backups-rotativos/. O backup original RC6 em backup/ e arquivos em Downloads nunca participam da rotação.

Antes de editar: inspecionar git status/autoria; executar `python3.12 tools/backup_macos.py create`. O comando inclui fonte, arquivos extras recuperados, configuração/documentação, venv, snapshot consistente SQLite/estado do aplicativo e bundle de todas as refs Git. Gera manifesto SHA-256 e testa CRC, extração de cada arquivo, hashes, restauração do Git/fsck e imports da venv restaurada. Ferramentas do sistema/Homebrew não são copiadas; sua instalação/versões devem permanecer registradas. O backup é local privado e não é um pacote distribuível. Não copiar tokens para distribuições ou para Git.

Somente após validação dos recursos alterados e regressão: criar commit e checkpoint incrementais, produzir logs/RC6_R2_FINAL_VALIDATION.json (ou relatório equivalente) com ok=true e head do commit, e executar `python3.12 tools/backup_macos.py finalize --backup CAMINHO_EXATO --validation RELATORIO`. O comando reconfere hashes e ancestralidade. Mantém o backup anterior selecionado; remove apenas diretórios mais antigos diretamente sob backups-rotativos/, com owner/manifesto conhecido, teste de restauração PASS, sucessor validado, hashes intactos, ancestralidade comprovada e nenhum arquivo adicional inesperado. Registra cada remoção em logs/BACKUP_ROTATION-<identificador>.json.

Se houver falha, não finalizar/prunar; preservar o backup e a versão funcional anterior. Entradas desconhecidas, alterações não preservadas, symlinks e divergências de hash não são removidas. Nunca usar exclusões genéricas. Não apagar arquivos pessoais, Downloads, dados vivos, backup original ou builds não identificados.

Backup desta atualização: `backups-rotativos/20261027T220001Z-aba42aa0/`, revisão anterior `aba42aa05605e904d7b9b10d09f315a333aeb99e`. Restauração testada em diretório temporário, 6154 entradas, ambiente virtual incluído; hashes constam em BACKUP.json. Nenhum rotativo anti-anterior existe nesta primeira rotação.

Recuperação: testar primeiro em diretório temporário; restaurar snapshot.zip respeitando symlinks/modos (sem extração sobre a versão ativa); verificar files.json; clonar history.bundle localmente; conferir o commit em BACKUP.json. Não sobrescrever dados atuais: SQLite/estado do snapshot são cópias pontuais e exigem conciliação explícita antes de restaurar sobre dados mais novos. O teste automático de create implementa esses passos de extração/verificação. Preservar o original RC6 independentemente da rotação.


## Atualização r3

Backup anterior a manter: backups-rotativos/20261028T023201Z-14f9d770 (r2, 39187 entradas restauradas/verificadas). O rotativo aba42aa é anti-anterior e só poderá ser removido por finalize após aprovação dos testes e do novo commit. O resultado e cada exclusão ficam em logs/BACKUP_ROTATION-20261028T023201Z-14f9d770.json. Backup original RC6 continua fora da rotação.

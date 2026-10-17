# Estado do Horizonte Downloader

Atualizado em 17/10/2026. Base aprovada pelo usuário: **0.7**, tag Git `v0.7-approved`. Este checkpoint configura continuidade; não altera o aplicativo nem recompila a entrega. Commit real: consulte `git rev-parse v0.7-approved^{commit}` (evita referência circular no próprio commit).

## Raiz e caminhos

Raiz atual: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7`.

- Executável: `dist/HorizonteDownloader-0.7/HorizonteDownloader-0.7.exe`.
- Setup: `distribuicao/HorizonteDownloader_Setup_0.7.exe` **mais os dois .bin**; total 2.992.934.739 bytes. Essas pastas não são versionadas.
- Desenvolvimento: `.venv/Scripts/python.exe` (Python 3.12.14), `bin`, `models/whisper-turbo`, `gpu-runtime`.
- Produção: Windows Known Folders Downloads + `Horizonte Downloader`; configurações, histórico e checkpoints continuam em `%LOCALAPPDATA%/Horizonte Downloader 0.6`, nome legado intencional para compatibilidade. Não renomear sem migração planejada.
- Desenvolvimento usa `data/`; `DOWNLOADER_DATA` permite isolar testes sem tocar nos dados reais.
- Backup completo 0.6 preservado: `../backups/HorizonteDownloader-0.6-before-0.7-20261017-115537/complete-deduplicated.zip`, 13.862.040.155 bytes, 18.323 arquivos, CRC e SHA-256 dos blobs verificados. `BASELINE-0.6.json` registra a origem e `RESTORE.py` fica ao lado do arquivo. Não repetir esta cópia integral por rotina.

## Arquitetura e mapa para leitura seletiva

| Componente | Arquivos principais | Responsabilidade |
|---|---|---|
| Entrada/processos | main.py, app/worker_stdio.py | GUI ou worker isolado, eventos JSON internos, execução sem console |
| Janela e páginas | app/ui.py, interface.py, visuals.py, theme.py | navegação, formulários, responsividade e identidade |
| Histórico/destino | app/history_view.py, storage.py, paths.py, desktop.py | SQLite, preferências, Windows Known Folders e ações de arquivo/pasta |
| Download/formatos | app/worker.py, catalog.py, presentation.py, progress.py, runtime.py | API yt-dlp, seleção automática/manual, progresso, ferramentas incluídas |
| Playlists | app/playlists.py, playlist_queue.py | extração leve, seleção individual, fila sequencial, cancelamento/retomada |
| Verificação/provedores | app/verification.py, vimeo.py, thumbnails.py | FFprobe/FFmpeg, regras de provedor e miniaturas |
| Transcrição | app/transcription_view.py, transcription.py | URL/arquivo local, QProcess, Whisper Turbo, blocos/checkpoints e exportação |
| Idiomas | app/i18n.py, translations/catalog.tsv, *.ts/*.qm | Qt Translator, PT-BR/EN/ES/DE, mudança ao vivo sem traduzir dados externos |
| Distribuição | tools/build_exe.py, build_code_update.py, build_installer.py; installer/ | PyInstaller, recursos auditados, Inno Setup e manifestos |

## Funcionalidades preservadas e limites

Download individual e playlists, vídeo/áudio, resoluções disponíveis inclusive 4K, MP4/MKV, áudio nos formatos existentes, modo avançado, destino persistente, abrir arquivo/pasta, cancelamento, retomada e verificação. Integrações anteriores YouTube, X, XVideos, Pornhub e política Vimeo foram preservadas; não assumir cobertura universal ou acesso autenticado/DRM.

Transcrição URL ou arquivo local: MP4/MKV/MOV/WEBM/AVI/MP3/WAV/M4A/FLAC/Opus com áudio decodificável. Whisper Large-v3 Turbo local, GPU/CPU/alternativa automática, blocos de 300 s e TXT/SRT. Arquivo local não passa pelo yt-dlp nem é modificado/copiado integralmente. Sem divisão Core/AI nesta base.

117 testes na validação 0.7: 116 aprovados, um skip específico de CPython. UI em quatro idiomas e três escalas Qt, pipeline real local/URL loopback, GPU/CPU e transcrição offline de fixture de duas horas. Detalhes em TESTS.md e `checkpoints/v0.7/validation.json`.

**Pendências que continuam abertas:** instalação de teste revertida por Erro 5 do ambiente ao criar atalhos e registro HKCU; reinstalação/desinstalação e Windows limpo não aprovados. Revisão de fontes correspondentes FFmpeg/Qt para redistribuição pública pendente, `installer/license-audit.json` registra ready_for_distribution=false. Instalador sem assinatura. Downloads públicos não foram reexecutados na 0.7; fixtures locais não comprovam todos os provedores. Não houve RTX 2060 ou medição formal de precisão.

## Checkpoint, integridade e recuperação

`CHECKPOINT.json` identifica tag, arquivos de entrada/build e hashes; `build-source-manifest.json` vincula o código ao EXE aprovado. `checkpoints/v0.7/artifacts.json` registra hashes dos três arquivos de setup. `checkpoints/v0.7/payload-manifest.json` registra a distribuição e permite conferir dependências externas sem colocá-las no Git. Modelos/GPU têm manifestos próprios. Hash comprova integridade, não substitui licença ou teste funcional.

O Git é local, sem remote. Não é proteção contra perda do disco. Há um bundle independente pequeno e testado na pasta de backup indicada em `CHECKPOINT_RECOVERY.md` (fora do repositório). O backup completo anterior e as distribuições existentes foram preservados. Recomenda-se copiar o bundle para outro disco/backup sob controle do usuário; nenhum upload foi feito.

Para recuperar, use **pasta nova/vazia**, nunca sobrescreva o projeto atual:

```powershell
git bundle verify 'CAMINHO\HorizonteDownloader-0.7.bundle'
git clone 'CAMINHO\HorizonteDownloader-0.7.bundle' 'C:\workspace\Horizonte-recuperado'
Set-Location 'C:\workspace\Horizonte-recuperado'
git switch --detach v0.7-approved
python tools/check_checkpoint.py
```

O bundle contém código, histórico, documentação, testes, ícones, catálogos e manifestos; **não** contém modelo, Python, DLLs, instaladores ou dados. Recupere recursos a partir das cópias preservadas e confira hashes antes de compilar. Para obter a entrega já pronta, use a distribuição preservada com todos os arquivos, conferindo o manifesto; não tente reconstruir DLLs a partir do Git.

## Procedimento em todas as próximas atualizações

1. Ler os quatro documentos iniciais, status/log/tag Git e verificação leve do checkpoint. Se divergente, investigar só os componentes afetados antes de editar.
2. Definir escopo e criar branch: `git switch -c update/0.8` (somente com base compreendida; não apagar mudanças). Não iniciar funcionalidades de roadmap sem pedido.
3. Inspecionar diff/histórico dos arquivos pertinentes, implementar incrementalmente e usar a matriz de testes. Proteger seletivamente dados externos se forem alterados; não copiar todo o projeto.
4. Atualizar documentos e evidências compactas. Conferir `git diff --check`, `git diff --stat`, `git diff --cached`, exclusões e ausência de segredos/arquivos grandes antes do commit. Não usar `git add .` sem prévia revisão.
5. Commit da alteração e documentação. Se houver nova entrega aprovada, atualizar versão/tag e manifestos com evidência real. Usar nova tag anotada, por exemplo `v0.8-approved`, sem mover `v0.7-approved`.
6. Criar bundle novo com `git bundle create 'DESTINO_NOVO.bundle' --all`; executar `git bundle verify`, clonar em pasta temporária nova, comparar commit/tag e validar arquivos. Não substituir o bundle anterior antes da validação.
7. Informar commit/tag, testes executados, limites e caminhos. Não recompilar nem rodar inferência quando a alteração é apenas documental. Conferências pesadas somente ao mudar recursos, migrar máquina, restaurar payload ou detectar inconsistência.

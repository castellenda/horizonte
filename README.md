# Horizonte Downloader 0.8

Atualização incremental da 0.7: Transcrever com origem segmentada compacta, Configurações com idioma proporcional e fila sequencial de links independentes dentro de Baixar. Tema, sidebar, modelo e dependências preservados.

## Usar a fila

Após analisar um vídeo e escolher as opções, use Adicionar à fila. Para vários vídeos, abra Adicionar links no painel da fila e cole um por linha. As opções atuais são copiadas para cada item; links ainda não analisados usam a melhor resolução compatível até o limite escolhido, sem aumentar a resolução da fonte. Formatos específicos selecionados no modo avançado são preservados ao enfileirar o vídeo analisado.

Você pode acrescentar links durante uma transferência. Remover aguardando tira somente o item ainda não iniciado. Cancelar interrompe o atual e a fila segue. Pausar fila impede o próximo início; cancele também o atual se quiser encerrar a operação imediatamente. Limpar finalizados remove registros da fila, sem apagar downloads ou histórico. Pendentes/interrompidos ficam salvos e exigem Iniciar fila ao reabrir. Até 100 links por inclusão e 500 registros. Para playlists, use a análise de playlist existente.

## Executar e instalar

EXE: dist/HorizonteDownloader-0.8/HorizonteDownloader-0.8.exe, mantendo toda a pasta _internal ao lado.

Setup: distribuicao-0.8/HorizonteDownloader_Setup_0.8.exe e os DOIS .bin da mesma pasta. Não misture partes de outra compilação. Inclui Python, Qt, yt-dlp, FFmpeg/FFprobe, modelo Whisper Turbo e bibliotecas GPU. CPU é alternativa; GPU requer driver NVIDIA compatível.

Transcrição continua por URL/arquivo local, com TXT/SRT, cancelamento/retomada, GPU/CPU e arquivos originais preservados. Idiomas PT-BR/EN/ES/DE aplicados imediatamente. Dados mantêm o nome legado AppData/Horizonte Downloader 0.6 para compatibilidade. O repositório mantém o nome físico 4k-downloader-0.7, com branch update/0.8; a distribuição 0.7 permanece preservada.

Consulte RELEASE-0.8.md para resultados e limitações reais. Pacote candidato, sem assinatura digital; ciclo completo do instalador em Windows limpo e revisão de fontes para redistribuição pública pendentes.

## Desenvolvimento

Antes de alterar: ler AGENTS.md, PROJECT_STATE.md, BUILD.md e TESTS.md; verificar Git e tools/check_checkpoint.py. Checkpoint atual v0.8-candidate, base aprovada v0.7-approved preservada. Use testes proporcionais e commits; não copie novamente modelos/venv ou redescubra toda a arquitetura por rotina. Procedimento e recuperação nos documentos.

# Horizonte Downloader 0.8.1 r2 — referências visuais

Revisão incremental da primeira entrega 0.8.1, com base em v0.8.1-candidate (3f4c7ca). As duas imagens recebidas foram preservadas em references/0.8.1. A estrutura e a hierarquia das referências foram aplicadas com os ícones, cores, logomarca e sidebar originais.

## Mudanças

- Baixar: título e subtítulo curtos; entrada e preferências no mesmo painel; colagem múltipla e análise opcional discretas; lista central sem cabeçalho de tabela; contagem de itens, filtros Todos/Em andamento/Concluídos, badges, ícones existentes em caixas compactas, progresso fino somente ativo e resumo de estados. Os filtros não alteram a fila salva nem interrompem downloads.
- Transcrever: percentuais alinhados à direita, três ações principais proporcionais, separadores horizontal/vertical e linha secundária compacta Abrir pasta/Detalhes da operação. Seletores superiores permanecem proporcionais ao conteúdo e à esquerda; URL/análise ocupam a linha completa em notebook. Painel pronto cabe inteiramente em 1366x768.

Arquivos principais: app/interface.py, app/queue_view.py, app/transcription_view.py, app/theme.py, app/ui.py e traduções. Sem alterações no motor, no pipeline de transcrição, modelo de fila, armazenamento, formatos, dependências, ícones ou arte. A primeira entrega 0.8.1 e seus artefatos permanecem preservados.

## Validação executada

138 testes: 137 aprovados e um ignorado. Layout em quatro idiomas/três tamanhos/três escalas Qt; 36 combinações com fila preenchida e item ativo. Baixar e Transcrever compilados correspondem por pixels ao código nos quatro idiomas, a 100/150%.

Vídeo e playlist RSS próprios por HTTP local: quatro workers compilados sem sobreposição, três arquivos no histórico e troca de filtros durante a transferência. Transcrição real compilada por arquivo e URL, TXT/SRT, cancelamento e retomada sem repetir bloco confirmado, original preservado e temporários limpos. A suíte extensa de 41 workers da primeira entrega não foi repetida nesta revisão visual: sua evidência permanece no checkpoint anterior.

Instalador extraído: EXE e catálogos conferidos por SHA-256; GUI extraída conferida nos quatro idiomas em 100/150%. 2.111 arquivos de recursos idênticos ao manifesto anterior e EXE antigo preservado por hash. Recursos imutáveis usam links NTFS para economizar espaço; catálogos são cópias independentes. Nenhum backup integral foi criado.

## Artefatos

Executável: `dist/HorizonteDownloader-0.8.1-r2/HorizonteDownloader-0.8.1.exe`, com _internal inteiro ao lado.

Instalador: `distribuicao-0.8.1-r2/HorizonteDownloader_Setup_0.8.1.exe` e os dois .bin dessa mesma pasta. Total: 2,992,976,749 bytes. A versão binária permanece 0.8.1.0; r2 identifica a revisão visual. Não misturar partes dos dois instaladores.

Prévias 1366x768: qa/0.8.1-r2/queue-ui/pt_BR-1-1366.png (itens de teste) e qa/0.8.1-r2/transcription-ready-1366.png. Capturas compiladas: qa/0.8.1-r2/frozen-ui.

Checkpoint novo: v0.8.1-r2-candidate; branch update/0.8.1-references. Bundle incremental: ../backups/Git-checkpoint-0.8.1-r2/HorizonteDownloader-0.8.1-r2.bundle, com relatório de recuperação ao lado. Bundle continua no C: e não inclui recursos pesados ou dados pessoais.

## Pendências

Mantidas as limitações já documentadas: provedores públicos, Windows limpo, ciclo completo de instalação/reinstalação/desinstalação, reprodução manual, WER formal e transcrição de várias horas. Escalas são emulação Qt; seleção de arquivo e despacho de pasta foram simulados, inferência e workers foram reais. Permanece a limitação do extrator genérico para a página HTML5 com vários vídeos. Pacote candidato sem assinatura e fontes correspondentes FFmpeg/Qt para redistribuição pública ainda pendentes. A aprovação visual final é do usuário; nenhuma tag aprovada foi movida.

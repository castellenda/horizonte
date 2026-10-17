# Testes e evidências — 0.8.1 r2 (referências visuais)

Base técnica v0.8.1-candidate (3f4c7ca), íntegra antes da revisão. Suíte atual: **138 testes, 137 aprovados e um ignorado** por compatibilidade de CPython. Os testes e artefatos da primeira entrega permanecem no checkpoint anterior; não os confundir com novas execuções.

## Executado nesta revisão

- `python -m unittest discover -s tests -v`: regressão e três casos novos para filtros por identidade, contagem global/idiomas e percentuais de transcrição conhecidos/indeterminados.
- `tools/validate_v081_ui.py`: quatro idiomas, 1366x768/1100x800/850x480, escalas Qt 100/125/150%, cinco páginas, entrada/preferências/início da fila visíveis em notebook, seletores sem corte.
- `tools/validate_v081_queue_ui.py`: 36 combinações com itens concluído, aguardando e ativo; barra discreta, títulos externos preservados, navegação URL/local e ausência de rolagem horizontal.
- `tools/validate_v081_frozen_ui.py`: telas Baixar/Transcrever do novo executável comparadas por pixels com o código nos quatro idiomas, 100/150%. Baixar integralmente; Transcrever nos primeiros 800 pixels lógicos.
- `tools/validate_v081_queue.py --playlist-only --frozen EXE`: vídeo e playlist RSS próprios via 127.0.0.1, quatro workers sem sobreposição, três arquivos no histórico; troca de filtros durante transferência sem alterar o processo ativo.
- `tools/validate_v081_local_ui.py --frozen EXE`: arquivo local, análise/inferência reais, TXT/SRT, original preservado, idioma e navegação durante operação, cópia da prévia e despacho de abertura de pasta.
- `tools/validate_v081_transcription_url.py --frozen --executable EXE`: URL HTTP própria, inferência, cancelamento após bloco salvo, retomada sem repetir bloco, limpeza de temporários e TXT/SRT.
- `tools/check_distribution_v081.py`: pacote sem Python/FFmpeg externos no PATH, ferramentas incluídas, encode/probe/decode, destino persistido e 38 alvos de impersonação.
- Preservação: 2.111 recursos idênticos ao manifesto anterior, somente código/catálogos alterados, EXE anterior preservado por hash, motores/modelo de fila/armazenamento/ícone/dependências idênticos ao checkpoint-base. Recursos imutáveis usam links NTFS; traduções são cópias independentes.
- Instalador: EXE/catálogos extraídos e comparados por SHA-256, GUI extraída nos quatro idiomas em 100/150% com pixels correspondentes ao build final. Ciclo completo de instalação pendente.

## Reprodução

Usar `.venv/Scripts/python.exe`, dados isolados por DOWNLOADER_DATA, TEMP/TMP em data/test-temp, QT_QPA_PLATFORM=offscreen e QT_QPA_FONTDIR=C:/Windows/Fonts. Passar o EXE de dist/HorizonteDownloader-0.8.1-r2. Resultados desta revisão ficam em qa/0.8.1-r2 e validation-v081-r2-*. O bloqueio de sockets locais do sandbox exige execução autorizada dos testes HTTP, sem alterar configurações de segurança.

## Limites

Filtros são apenas apresentação; os testes conferem que nem a fila salva nem o agendamento são alterados. Os 41 workers da suíte extensa anterior não foram repetidos para essa revisão visual; sua evidência permanece em checkpoints/v0.8.1/validation.json. As dependências e motores permanecem idênticos.

Escalas são emulação Qt. Seleção de arquivo e despacho de pasta foram simulados; workers/inferência/mídia foram reais. Permanecem pendentes Windows limpo, ciclo completo de instalação/reinstalação/desinstalação, provedores públicos, reprodução audiovisual manual, transcrição de várias horas e WER formal. Mantida a limitação documentada do extrator genérico para a página HTML5 com vários vídeos. Pacote sem assinatura e fontes correspondentes FFmpeg/Qt para redistribuição pública ainda pendentes.

As duas referências agora recebidas estão em references/0.8.1; o texto de rodapé dentro do mockup não é uma instrução para o aplicativo. Ícones existentes preservados. Não promover a candidata a aprovada pelo usuário automaticamente.

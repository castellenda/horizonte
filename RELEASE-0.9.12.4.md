# Horizonte Downloader 0.9.12.4 — candidata integrada

Data: 23/10/2026. Validação técnica concluída; aprovação humana pendente. Uma compilação do aplicativo; nenhum instalador ou publicação.

## Causa e correção

A 0.9.12.2-final não incluía `advanced-runtime.json`. A configuração da 0.9.12 antiga dependia diretamente do workspace. A 0.9.12.4 inclui configuração relativa à instalação e runtime offline próprio: dois Python independentes de venv, PyTorch/CUDA, Whisper Turbo, alinhamento, pyannote e tokenização NLTK. O primeiro teste real identificou a falta dos dados NLTK; eles foram incluídos a partir da cópia existente, sem download, mudança de modelo ou nova compilação.

A correção waveOut, o player, os motores e os arquivos visuais/lógicos do Companion 0.9.12.3 permanecem idênticos por hash. No Companion, somente a versão de integração e o destino Native Messaging foram atualizados para 0.9.12.4.

## Caminhos e combinação recomendada

| Componente | Caminho real |
|---|---|
| Aplicativo 0.9.12.4 | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-0.9.12.4\HorizonteDownloader-0.9.12.4.exe` |
| Companion 0.9.12.4, visual 0.9.12.3 | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-0.9.12.4\companion\extension` |
| Configuração do runtime | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-0.9.12.4\advanced-runtime.json` |
| Python, bibliotecas e modelos | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-0.9.12.4\advanced-runtime` |
| Manifesto Native Messaging | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-0.9.12.4\companion\com.horizonte.downloader.qa091224.json` |
| Dados QA separados | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-0.9.12.4\qa-state` |
| Evidências completas | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-0.9.12.4\validation` |

Host exclusivo: `com.horizonte.downloader.qa091224`. ID da extensão preservado: `mngcnjnknimoicjclmkmmkphgekjpepb`. Os 80 valores de registros anteriores conferidos permanecem iguais; os executáveis 0.9.12 e 0.9.12.2-final também mantêm seus hashes. O host binário compatível 0.9.10.3 foi reutilizado, sem recompilação.

## Testes no executável real

| Teste | Resultado |
|---|---|
| Whisper Turbo avançado GPU | Aprovado: 40,53 s; 2 locutores, 9 segmentos, 77 palavras alinhadas |
| Whisper Turbo avançado CPU | Aprovado: 55,91 s; 2 locutores, 9 segmentos, 77 palavras alinhadas |
| Whisper Turbo simples GPU/CPU | Aprovado nos dois dispositivos |
| Áudio waveOut | Aprovado com caminho longo/Unicode; começo, meio e fim; 1×, 1,5× e 2× |
| Revisão e timecodes | PCM conferido contra origem; contexto, continuidade, seek e waveform aprovados |
| Salvar/reabrir/exportar | Aprovado no EXE, em cópias: TXT, SRT, VTT, JSON; mídia ausente tratada |
| Downloads MP4/MKV/MP3/M4A | Downloads locais reais concluídos, streams conferidos e decodificação aprovada |
| Companion Brave | Cliques reais em Baixar/Transcrever, conexão aberto/oculto, início discreto com app fechado e restauração da janela aprovados |
| Concorrência | Workers distintos; download terminou com transcrição ainda ativa; popup fechado/reaberto sem interromper tarefas |
| Interface | Arquivos visuais preservados; capturas reais do EXE e popup, resultado concluído e menu; largura 380 CSS px |
| Independência do workspace | 14 processos do produto auditados, sem módulos/DLLs/caminhos do projeto ou Codex; acesso ao workspace bloqueado nos testes de inferência |

O runtime contém arquivos normais, sem junctions, com caminhos relativos e configuráveis no JSON. Os hardlinks NTFS reutilizam recursos imutáveis sem outra cópia física; uma cópia normal do pacote conserva os dados. Dependências do Windows e driver NVIDIA continuam sendo do sistema. Não editar DLLs/modelos compartilhados por hardlink no lugar.

## Pendências antes do instalador V1.0

- Validar pessoalmente a candidata e carregar a pasta nova do Companion no perfil habitual do Brave. Os testes usaram perfil isolado e não substituíram a extensão em uso.
- Preparar e testar o instalador em ambiente limpo, incluindo permissões das pastas de dados/cache/temp, driver GPU, requisitos de sistema, tamanho do pacote e instalação/atualização dos recursos offline.
- Testar downloads públicos reais dos provedores desejados; esta rodada utilizou mídia e HLS locais reais para manter os testes reprodutíveis.
- Posição/moldura externa do popup pertencem ao Brave; não houve simulação de deslocamento ou alteração de interface.

Nenhum arquivo do C:, versão antiga ou dado pessoal foi excluído. Nenhuma V1.0, upload para Drive ou publicação GitHub foi iniciada.

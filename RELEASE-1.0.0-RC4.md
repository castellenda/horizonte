# Horizonte Downloader 1.0.0 RC4 — avaliação local

Data: 23/10/2026. Base preservada: `v0.9.12.4-candidate`. Aplicativo e Companion: **1.0.0 RC4**, versão numérica **1.0.0.4**. Não é a V1.0 oficial e ainda **não está liberada para envio aos amigos**.

| Entrega | Caminho |
|---|---|
| Conjunto completo: Setup + cinco `.bin` | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\V1.0-Distribuicao\RC4` |
| Executável preservado para avaliação | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-1.0.0-rc4\HorizonteDownloader-1.0.0.4.exe` |
| Companion correspondente | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-1.0.0-rc4\companion\extension` |
| Projeto e checkpoint | `E:\Automações\Horizonte Downloader\Projeto-Atual`; tag `v1.0.0-rc4` |

O aplicativo foi instalado pelo Setup em `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Teste-RC4`, testado ali e depois desinstalado. Essa pasta de teste não deve ser usada como entrega. Após instalar pelo assistente, a extensão fica em `<pasta escolhida>\companion\extension`.

| Arquivo | Bytes | MiB |
|---|---:|---:|
| `HorizonteDownloader-1.0.0-RC4-Setup-1.bin` | 1,795,458,560 | 1712.28 |
| `HorizonteDownloader-1.0.0-RC4-Setup-2.bin` | 1,800,000,000 | 1716.61 |
| `HorizonteDownloader-1.0.0-RC4-Setup-3.bin` | 1,800,000,000 | 1716.61 |
| `HorizonteDownloader-1.0.0-RC4-Setup-4.bin` | 1,800,000,000 | 1716.61 |
| `HorizonteDownloader-1.0.0-RC4-Setup-5.bin` | 197,001,078 | 187.87 |
| `HorizonteDownloader-1.0.0-RC4-Setup.exe` | 4,541,156 | 4.33 |

Conjunto binário: **7,397,000,794 bytes / 6.889 GiB**. Payload instalado: **15,548,534,596 bytes / 14.481 GiB**, 25.625 arquivos. A pasta usa armazenamento lógico próprio após o Setup; os hardlinks de desenvolvimento não são uma dependência da instalação. Reserve aproximadamente 30 GB livres para conjunto e instalação. Todas as partes `.bin` precisam acompanhar o Setup.

| Verificação na RC4 | Resultado e limite |
|---|---|
| Instalação/desinstalação reais | Aprovadas, código 0, sem reinício. 320 arquivos de estado/resultados preservados por SHA-256; 86 valores Native Messaging preservados. Apenas a instalação nova de teste foi removida. |
| Reinstalar durante tarefas | Setup recusou com código 7 e executável intacto; não encerrou tarefas. Autostart desmarcado na receita; teste instalou sem tarefas opcionais. |
| MP4/MKV/MP3/M4A | Transferências reais locais e decodificação aprovadas. Repetir a saída preservou o MP4 anterior. |
| URL pública individual autorizada | `MBFf0B4cIh0`: “A parede assassina! - Dishonored”, 647 s; M4A de 15.497.809 bytes concluído pela fila via host instalado. |
| Mix público autorizado | `RDEMmH_-bTjGciVIiWf6odw9OA`: dois itens selecionados, dois MP4 verificados, zero falhas. |
| Playlist pública autorizada | `PL-Yk6AuaitGcx3Xc1YCp-bGOXG0wbw67z`: dois itens selecionados, dois MP4 verificados, zero falhas. |
| Limite das listas | Worker/FIFO existente do EXE instalado; seleção explícita de dois itens em 144p, sem baixar a lista inteira. O Mix enumerou até dez metadados, limite mínimo já existente; somente dois foram baixados. Isso não valida o envio de uma lista pelo popup. |
| Whisper simples e avançado | Transcrições reais em português na GPU e CPU aprovadas. Avançada GPU: dois locutores, nove segmentos, 77 palavras alinhadas. CPU avançada confirmada no resultado; fallback testado ocultando a GPU do processo. Não equivale a hardware sem NVIDIA. |
| Concorrência e ocultação | Ambas as ordens de início aprovadas, com estados “downloading” e “processing” simultâneos; IPC confirmou janela oculta e EXE correto. Reconexão por novos processos do host manteve a instância. |
| Reprodução waveOut empacotada | 18 casos aprovados em C:/E:, início/meio/fim, 1×/1,5×/2×, Unicode e caminhos de 385+ caracteres. Primeiro ensaio retornou waveOut 2/zero saídas; após o usuário confirmar a conexão, duas saídas foram detectadas e o reteste passou. Teste direto do backend instalado; gesto “Ouvir trecho” na janela permanece pendente. |
| Salvamento/exportação | Projeto salvo/reaberto com dados originais intactos; TXT/SRT/VTT/JSON aprovados no módulo instalado. Resultado também reaberto no EXE via comando `transcript_open`, sem nova inferência. Interação manual do editor/exportador pendente. |
| TLS | Certificado validado com CA explicitamente instalada no pacote, sem bundle Codex e sem desabilitar verificação. example.org respondeu HTTP 403 após TLS; YouTube analisou e baixou normalmente pelo EXE instalado. |
| Independência do runtime | Python standalone instalado, prefixo próprio, modelos e bibliotecas relativos. PATH e variáveis de desenvolvimento removidos nos testes; módulos observados em instalação/Windows, sem módulos do workspace/Codex. Confirmados 25.625 tamanhos, 213 hashes críticos e os cinco arquivos do manifesto Whisper. Computador limpo ainda pendente. |
| Companion em Brave novo | Service worker real carregado em perfil novo: ID `mngcnjnknimoicjclmkmmkphgekjpepb`, versão 1.0.0.4 e host `com.horizonte.downloader` confirmados. Sem abrir popup que acionaria o host antigo. |
| Native Messaging | Host instalado real por stdio + IPC passou em downloads/transcrições/início oculto. Registro limpo simulado: seis vistas, ID autorizado e proteção contra outro proprietário; três testes aprovados. Integração Windows/navegador completa em conta limpa pendente; registro atual não foi substituído. |
| Interface | CSS/HTML/JS do Companion idênticos por hash à base consolidada. Sem redesign. Captura/comparação interativa da RC4, fechamento pelo X/bandeja e reabertura do popup pendentes: controle de computador retornou “Computer Use app approval timed out”. |

Foram necessários ajustes de empacotamento: entrada de produção sem observadores QA, aceitação de módulos Python empacotados sem fontes, temporários/cache em dados graváveis do usuário e certificados próprios. Os testes encontraram consumo indevido de um MP4 anterior ao criar MKV; a preparação temporária agora é isolada e preserva entradas concluídas, mantendo yt-dlp/FFmpeg e seleção existentes. Não foram alterados modelos ou interfaces.

Tentativas técnicas anteriores permanecem preservadas: RC1 identificou importação de observador QA; RC2 revelou proteção de arquivo e bloqueio do próprio desinstalador; RC3 revelou temporário tornando o diretório avançado não vazio. Esses problemas estão corrigidos na RC4. Não usar os conjuntos RC1/RC2/RC3 como entrega. Nenhum número foi reutilizado para outro binário.

**Pendências antes de compartilhar:** obter os kits de fontes correspondentes de FFmpeg/componentes estáticos; concluir a conferência Qt/PySide6 e NVIDIA; completar sete registros de avisos ausentes nos metadados dos dois ambientes Python incluídos (CTranslate2, flatbuffers, tokenizers e primePy, contando ambientes). Foram coletados 138 registros de componentes, mas esse inventário não constitui liberação de redistribuição. Ver `checkpoints/v1.0.0-rc4/licenses.json`. Referências: [FFmpeg](https://www.ffmpeg.org/legal.html), [Qt/PySide6](https://doc.qt.io/qtforpython-6/licenses.html), [CUDA](https://docs.nvidia.com/cuda/eula/index.html), [cuDNN](https://docs.nvidia.com/deeplearning/cudnn/backend/latest/reference/eula.html).

Também faltam Windows limpo/VM, computador realmente sem NVIDIA, execução do pré-requisito VC++ quando ausente e Native Messaging completo nesse ambiente. O VC++ incluído tem assinatura Microsoft válida; nesta máquina ele já estava instalado. Captura e gestos interativos dependem de autorização do controle de computador. Não foi realizado upload, publicação, atualização automática ou promoção a 1.0.0 oficial.

O instalador permite escolher uma pasta curta (até 86 caracteres), usa recursos relativos e dados persistentes por usuário. Sob execução originada no aplicativo Codex, o Windows pode redirecionar dados para o LocalCache do pacote MSIX; isso não é um caminho de runtime gravado no produto. Confirmar o cenário sem esse redirecionamento no Windows limpo.

Evidências compactas: `E:\Automações\Horizonte Downloader\Projeto-Atual\checkpoints\v1.0.0-rc4\validation.json`. Dados/logs locais de teste preservados em `Projeto-Atual\data\rc4-installed-tests`; o pacote não os inclui. Checkpoint local `v1.0.0-rc4`; bundle incremental em `Backups\Git\Horizonte-v1.0.0-rc4.bundle`, dependente da base 0.9.12.4 preservada.

# Registro de paridade — macOS e Windows

Fonte de verdade do Windows: backup original RC6 preservado. Estado em 31/10/2026; nenhum teste ou build Windows foi executado nesta etapa. “Preservado” não significa aprovação nova de comportamento Windows.

| Alteração | macOS | Estado no Windows | Diferença técnica | Testes executados | Pendência |
|---|---|---|---|---|---|
| Aprovação ativa/candidata/recuperação | Ferramentas de ambiente 31/10; produto permanece 1.0.0 | Não implementado nesta etapa | Worktrees, caminhos macOS, clones APFS e assinatura ad hoc | Contratos em projetos temporários; promoção e rollback simulados | Avaliar fluxo próprio Windows, sem copiar caminhos/comandos macOS |
| Reutilização de dependências e modelos | Catálogo de hashes e três ambientes existentes reutilizados | Ambientes privados RC6 preservados, sem inspeção de instalação Windows atual | Links só no desenvolvimento; bundle macOS completo para destinatários | Rejeição de locks diferentes e independência de clones | Manifests próprios por plataforma e versão quando houver novas dependências |
| Eliminação das quatro cópias redundantes | Executada com aprovação explícita em 31/10 | Não aplicável | SSD/APFS; espaço físico medido separado do tamanho das pastas | Hash de todas as cópias antes da autorização; preservação dos pacotes e instalação | Nenhuma exclusão Windows autorizada |
| Empacotamento independente | v1.0.0, CPython/Qt e helpers ARM64 incluídos | RC6 original permanece como recebido | `.app`/DMG/ZIP versus executáveis e instalador Windows | Inicialização e recuperação no M5 Pro | Distribuição Windows e suas licenças exigem avaliação independente |
| Transcrição simples | Automático MLX prioritário, CPU alternativo; comportamento não alterado em 31/10 | CUDA/CPU conforme RC6 recebida; sem novo teste | Metal/MLX versus NVIDIA/CUDA | Inferência real CPU e MLX em 31/10 | Qualquer mudança de comportamento comum exige registro e validação Windows |
| Diarização/alinhamento | CPU; motores e pesos mantidos; FFmpeg7 LGPL no bundle v1.0 | Componentes RC6 preservados | Runtime avançado isolado ARM64; sem CUDA no Mac | Inferência avançada validada na entrega 28/10; arquivos continuam por hash, sem mudança em 31/10 | Repetir regressão avançada quando esse motor/dependências forem alterados |
| Companion e captura da aba | Correção r4 existente, identidade/protocolo mantidos | Incorporação da correção r4 na instalação Windows não verificada | Registro Native Messaging específico de cada sistema | Comunicação real com o host em 31/10; Brave ponta a ponta na entrega anterior | Revisar separadamente necessidade de levar a correção r4 ao Windows |
| Revisão de áudio | Backend CoreAudio existente, inalterado | Backend Windows de referência preservado | CoreAudio versus waveOut | Validação de reprodução/pausa/seek/velocidades na entrega 28/10 | Revalidar cada backend quando houver alteração compartilhada |

Nesta atualização de organização não houve alteração no comportamento compartilhado do downloader nem na interface. Atualizações futuras devem adicionar linhas com nome, versão macOS, estado Windows, diferenças, evidências e pendências; não assumir implementação automática em ambas as plataformas.

## Candidata experimental macOS v1.0.1-r1 — 31/10/2026

| Alteração | macOS | Windows | Evidência / pendência |
|---|---|---|---|
| Trecho de vídeo por Início/Fim | Implementado na candidata isolada; completo continua padrão | Pendente, não instalado nem testado | 720p/1080p no YouTube autorizado; 4K SDR local; registro em PARTIAL_DOWNLOAD_R1.md |
| UUID persistente, fila, retomada e histórico com intervalo | Implementado com schema aditivo | Pendente | Testes automatizados de colisão, retomada e cancelamento individual |
| Temporários e publicação exclusivos por tarefa | Implementado; cancelamento de grupo worker/FFmpeg próprio | Grupo de processos Windows exige validação própria | Teste real de dois workers concorrentes e retomada do cancelado |

A versão aprovada e instalada permanece 1.0.0. A candidata não foi promovida e não representa aprovação de paridade Windows. MLX, diarização, alinhamento e Companion não foram alterados.

## macOS v1.0.1-r2 — experimental

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Thumbnail HTTPS, cache e consumidores | Implementado com TLS Python e cache compartilhado | Implementação Windows pendente | HTTPS real na análise/fila/histórico; testar certificados, imagem e caminhos Windows antes de portar |
| Ficha independente da entrada e botão confirmado | Implementado no fonte r2 | Pendente | Dois cortes sem reanálise, estados por fingerprint, erros/sucesso de nova análise |
| Linha de quatro controles, pasta e ação sob thumbnail | Implementado sem redesign geral | Pendente | Qt real com tema em três larguras; revisar métricas/telas Windows |
| Playlists/lotes/temporários e motores | Fluxos preservados | Não modificado | Regressões, cancelamento/retomada reais; sem novo teste Windows/Whisper |

Módulos compartilháveis: analyzed_card.py, thumbnails.py, controles Qt e armazenamento existente. Dependências específicas: certificados/runtime Python de cada plataforma, métricas Qt, caminhos de estado e seletor nativo. Não copiar caminhos macOS para Windows. Nenhum arquivo da instalação ou backup Windows foi modificado.

from pathlib import Path
import json,subprocess,hashlib,os,time,shutil
R=Path(__file__).resolve().parents[4];D=R/'releases/Horizon-Downloader-macOS-v1.0';D.mkdir(parents=True,exist_ok=True);A=R/'builds/Horizon-v1.0-candidate-004/Horizon Downloader.app';stage=R/'builds/Horizon-v1.0-dmg-stage';stage.mkdir(exist_ok=True)
(D/'LEIA-ME.txt').write_text('''Horizon Downloader macOS v1.0

Requisitos: Mac Apple Silicon (ARM64), macOS 27.0.1 ou posterior.
Validado fisicamente em MacBook Pro M5 Pro com 24 GB e macOS 27.2. Macs M1–M4 e máquinas com 8 GB ainda não foram testados. A transcrição avançada exige memória adicional; não há redução automática do modelo.

Instalação
1. Abra o DMG e arraste Horizon Downloader para Applications (Aplicativos).
2. Abra o aplicativo pela pasta Aplicativos. Não execute de dentro do DMG.
3. Escolha a pasta de destino. Python, Homebrew, FFmpeg e modelos já estão incluídos.
4. Para o navegador, siga COMPANION.txt.

O ZIP é uma alternativa: extraia pelo Utilitário de Arquivo do macOS e mova Horizon Downloader.app para Aplicativos.

Este aplicativo tem assinatura ad hoc, sem Developer ID e sem notarização. Ao baixar pelo Google Drive, o Gatekeeper pode bloquear a abertura. Se você confia na origem, tente abrir e consulte Ajustes do Sistema > Privacidade e Segurança > Abrir Mesmo Assim, quando oferecido pelo macOS. Não desative proteções do sistema. Instruções oficiais: https://support.apple.com/pt-br/102445

Os testes locais não reproduzem um Mac limpo nem uma transferência com quarentena pelo Google Drive. Restrições adicionais de segurança ou da organização do destinatário podem impedir a autorização manual.

Downloads e transcrição por URL precisam de internet e dependem das regras e disponibilidade da plataforma. Transcrição de arquivos locais com MLX, CPU, diarização e alinhamento foi testada sem internet. Modelos e licenças incluídos.

Dados e preferências: ~/Library/Application Support/Horizonte Downloader/
Diagnóstico de inicialização: ~/Library/Logs/Horizonte Downloader/application.log
Os arquivos pessoais ficam nas pastas escolhidas no aplicativo, fora do bundle.

Fechar a janela mantém o aplicativo em segundo plano. Use Sair completamente no ícone da barra de menus para encerrá-lo. Para abrir novamente, use o ícone do aplicativo ou o Companion.

Conserve SHA256SUMS.txt para conferir os pacotes. Consulte TEST_REPORT.md e DEPENDENCIES.md para cobertura e limitações.
''')
(D/'COMPANION.txt').write_text('''Companion — Brave (preferencial)

1. Mova Horizon Downloader.app para Aplicativos e abra-o.
2. No Horizon, vá a Configurações > Instalar Companion.
3. O assistente prepara o host e copia a extensão para uma pasta permanente do usuário.
4. Abra brave://extensions, habilite Modo do desenvolvedor e clique Carregar sem compactação.
5. Escolha a pasta mostrada no assistente: ~/Library/Application Support/Horizonte Downloader/companion/extension
6. Fixe o Companion na barra, abra uma página de vídeo e confira a página atual e o status Conectado.

A extensão mantém o ID mngcnjnknimoicjclmkmmkphgekjpepb. Não use cópias antigas localizadas no código-fonte. Se a extensão com esse ID já existir, recarregue/substitua a origem pela pasta preparada, sem instalar uma segunda identidade.

Nenhuma senha, token ou edição de JSON é necessária. A ativação da extensão depende de uma ação explícita do usuário no navegador; o aplicativo não a instala silenciosamente.

Se mover o aplicativo, abra-o no novo local e repita Configurações > Instalar Companion para reparar o vínculo. Esse procedimento preserva os registros próprios anteriores e não sobrescreve hosts de terceiros.

No modo automático, transcrição simples prioriza GPU Apple (MLX), com CPU como alternativa. Diarização/alinhamento avançados continuam em CPU. O status Conectado confirma comunicação; a conclusão e os arquivos de saída confirmam que a tarefa terminou.

Brave foi validado de ponta a ponta. Caminhos por usuário para Chrome e Edge são preparados pelo mesmo assistente, mas esses navegadores não foram testados fisicamente nesta entrega.
''')
(D/'DEPENDENCIES.md').write_text('''# Dependências e licenças

O bundle inclui CPython 3.12.16, PySide6/Qt 6.12.0, yt-dlp 2026.8.19, yt-dlp-ejs 0.8.0, Node 24.22.1, FFmpeg/FFprobe 9.0.2, MLX Whisper 0.4.3, MLX 0.32.4, faster-whisper/CTranslate2, PyTorch 2.8, WhisperX, TorchCodec, modelos Whisper Turbo CPU/FP16 MLX, alinhamento português e Community-1.

A lista exata por runtime está em Horizon Downloader.app/Contents/Resources/Licenses/PYTHON_DEPENDENCIES.json. Avisos, model cards, atribuição, hashes dos modelos e fontes correspondentes de terceiros estão nessa pasta Licenses. O projeto privado Horizon, histórico Git, cookies, bancos de dados pessoais e ferramentas de desenvolvimento não acompanham o produto.

FFmpeg 7.1.5 usado pelo motor avançado foi recompilado como LGPL 2.1 ou posterior, sem componentes GPL/nonfree, mantendo a versão e ABI. PyAV e Qt conservam suas bibliotecas LGPL. FFmpeg/FFprobe 9.0.2 são executáveis GPL em processos separados; suas fontes e dependências correspondentes estão incluídas. A auditoria do grafo nativo confirmou que as bibliotecas GPL desses executáveis não são ligadas aos módulos Python/Qt do Horizon.

Qt/PySide são usados dinamicamente sob LGPLv3. São permitidas as substituições e a depuração necessárias para exercer os direitos dessas licenças. Alterações locais requerem nova assinatura ad hoc dos componentes alterados e do bundle. Leia os textos completos e receitas anexas, que prevalecem sobre este resumo.

Diarização Community-1: CC-BY-4.0; modelo obtido com acesso autorizado e fornecido pelo proprietário. Os pesos permanecem inalterados e a atribuição/model card estão incluídos. Alinhamento português: Apache-2.0. Whisper/MLX: MIT. Credenciais Hugging Face não acompanham a distribuição.
''')
(D/'TEST_REPORT.md').write_text('''# Validação — 28/10/2026

Base preservada: RC6 macOS r4, commit 280165923f24b468da061784f77d3875971af264. Nome público Horizon Downloader macOS v1.0; identificadores RC6/Companion e diretórios persistentes mantidos.

Equipamento real: MacBook Pro M5 Pro ARM64, 24 GB, macOS 27.2. Versão mínima exigida pelo conjunto binário: macOS 27.0.1. Somente ARM64; sem Rosetta. M1–M4, 8 GB e instalação realmente limpa não foram testados.

Testes executados no aplicativo empacotado:
- Diagnóstico dos runtimes e importações nativas com leitura de Homebrew e do projeto-fonte bloqueada.
- Downloads reais de mídia controlada em MP4, MKV, MP3 e M4A, verificação/decodificação, fila sequencial, pausa, cancelamento, erro 404/URL inválida, persistência de histórico/configurações.
- Playlist controlada de dois vídeos: downloads verificados e retomada sem regravar arquivos. A descoberta HTML5 também foi exercitada. O tratamento de multi_video genérico como itens de playlist é uma limitação já existente na RC6; não foi apresentado como suporte aprovado. Playlist pública do YouTube não foi baixada nesta entrega.
- Interface em português, inglês, espanhol e alemão, três tamanhos (12 layouts), navegação e textos de processamento.
- Arquivo local e URL: CPU, GPU MLX e Automático; português e detecção de idioma; TXT/SRT com tempos válidos; arquivo longo de 360 s; cancelamento durante inferência em aproximadamente 0,33 s, com término dos processos auxiliares verificado.
- Indisponibilidade controlada dos pesos MLX: Automático recorreu a CPU; GPU explícita apresentou erro claro. Pesos restaurados e hash conferido.
- Diarização e alinhamento: inferência real CPU, nove segmentos, alinhamento de palavras e dois locutores na mídia sintética de teste. Repetida com FFmpeg LGPL, sem internet, Homebrew, código-fonte ou Command Line Tools acessíveis (aproximadamente 52 s). Não é uma avaliação de precisão em áudio geral.
- Revisão de áudio em CoreAudio: reprodução, pausa, seek, contexto, caminhos Unicode e velocidades 1×/1,5×/2× com relógio real.
- Instalado em /Applications, Companion configurado pela interface, ID preservado, página real YouTube capturada no Brave, download MP3 concluído e transcrição concluída. Log real: Processamento: mlx / float16; não apenas a escolha solicitada. Resultados e recibos recebidos pelo aplicativo instalado.

Correções durante o empacotamento: inclusão de SDL3 carregada dinamicamente (causa do alerta fatal), configuração OpenSSL interna e encaminhamento correto das opções dos processos auxiliares Python. Também foi adaptada a restauração da janela ao evento de reabertura do Finder/Dock. FFmpeg LGPL é específico da distribuição; o ambiente Windows e os motores originais de desenvolvimento permanecem preservados.

Os testes com isolamento foram feitos neste mesmo Mac, sem remover instalações globais. A assinatura é ad hoc; não há Developer ID ou notarização. Gatekeeper após download e políticas de terceiros não foram validados em outro Mac. Chrome/Edge têm caminhos de registro previstos, sem validação física. Downloads externos podem falhar por autenticação, disponibilidade ou mudanças de plataforma.

Relatórios de integridade dos pacotes, tamanhos, arquitetura, assinaturas e reabertura são fornecidos em VALIDATION.json quando concluídos. As evidências detalhadas ficam no ambiente privado de desenvolvimento; dados pessoais e código-fonte não estão neste pacote.
''')
final=D/A.name
if not final.exists():subprocess.run(['/usr/bin/ditto',str(A),str(final)],check=True)
for p in D.glob('*.txt'):shutil.copy2(p,stage/p.name)
for p in D.glob('*.md'):shutil.copy2(p,stage/p.name)
link=stage/'Applications'
if not link.exists():link.symlink_to('/Applications')
if not (stage/A.name).exists():subprocess.run(['/usr/bin/ditto',str(final),str(stage/A.name)],check=True)
print('READY',D,flush=True)
dmg=D/'Horizon Downloader macOS v1.0.dmg';zipfile=D/'Horizon Downloader macOS v1.0.zip'
if not dmg.exists():subprocess.run(['/usr/bin/hdiutil','create','-srcfolder',str(stage),'-volname','Horizon Downloader macOS v1.0','-format','UDZO','-imagekey','zlib-level=6',str(dmg)],check=True)
if not zipfile.exists():subprocess.run(['/usr/bin/ditto','-c','-k','--sequesterRsrc','--keepParent',str(final),str(zipfile)],check=True)
for p in [dmg,zipfile]:subprocess.run(['/usr/bin/hdiutil','verify',str(p)] if p==dmg else ['/usr/bin/unzip','-tq',str(p)],check=True)
records=[]
for p in [dmg,zipfile]:
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 records.append(dict(name=p.name,bytes=p.stat().st_size,sha256=h.hexdigest()))
(D/'SHA256SUMS.txt').write_text(''.join(x['sha256']+'  '+x['name']+'\n' for x in records))
(R/'logs/MACOS_V1_PACKAGES.json').write_text(json.dumps(records,indent=2));print(json.dumps(records,indent=2),flush=True)

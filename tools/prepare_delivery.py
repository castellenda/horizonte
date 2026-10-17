"""Audit and prepare the 0.5 local validation candidate."""
import hashlib,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def read(name):return json.loads((ROOT/name).read_text(encoding="utf-8"))
def sha(path):
 h=hashlib.sha256()
 with path.open("rb") as f:
  for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
 return h.hexdigest()
exe=ROOT/"dist/HorizonteDownloader-0.5/HorizonteDownloader-0.5.exe"
setup=ROOT/"installer-output-test/HorizonteDownloader_Setup_0.5.exe"
payload=ROOT/"installer/payload"
assert sha(exe)==sha(payload/exe.name)
manifest=read("installer/payload-manifest.json")
private=[s.encode(e) for s in ("C:/Users/phcbr","C:/Users/phcbr".replace("/",chr(92))) for e in ("utf-8","utf-16-le")]
for entry in manifest:
 path=(payload/entry["file"]).resolve();assert path.is_relative_to(payload.resolve())
 assert path.stat().st_size==entry["bytes"] and sha(path)==entry["sha256"],entry["file"]
 with path.open("rb") as stream:
  tail=b""
  for chunk in iter(lambda:stream.read(1024*1024),b""):
   data=tail+chunk;assert not any(s in data for s in private),entry["file"];tail=data[-128:]
backup=sorted((ROOT.parent/"backups").glob("HorizonteDownloader-0.4-before-0.5-*"))[-1]
previous=json.loads((backup/"BACKUP.json").read_text(encoding="utf-8"));old=Path(previous["source"])
for name,digest in previous["verified_sha256"].items():assert sha(old/name)==digest,name
assert (backup/"project-complete.zip").stat().st_size==previous["bytes"]
core=["app/vimeo.py","app/playlists.py","app/playlist_queue.py","app/progress.py","app/runtime.py","app/paths.py","app/desktop.py","app/worker_stdio.py","requirements.lock.txt"]
for name in core:assert sha(ROOT/name)==sha(old/name),name
for path in (ROOT/"bin").iterdir():
 if path.is_file():assert sha(path)==sha(old/"bin"/path.name),path.name
changed=[]
for folder in ("app","assets","tools","tests","installer"):
 for path in (ROOT/folder).glob("*"):
  if path.is_file() and path.suffix in (".py",".ps1",".iss",".txt",".svg",".ico",".png"):
   prior=old/path.relative_to(ROOT)
   if not prior.exists() or sha(path)!=sha(prior):changed.append(path.relative_to(ROOT).as_posix())
for name in ("main.py","README.md","Abrir.cmd"):
 if sha(ROOT/name)!=sha(old/name):changed.append(name)
log=(ROOT/"tests-v05.log").read_text(encoding="utf-8-sig",errors="replace")
assert "OK (skipped=1)" in log and "FAILED (" not in log
count=int(re.search(r"Ran (\d+) tests",log)[1])
public=read("data/platform-check-0.5/report.json")
for i,result in enumerate(public):
 events=read(f"data/platform-check-0.5/events-{i}.json")
 result["diagnostic_tail"]=[e.get("message","") for e in events if e.get("event")=="log"][-3:]
reports={"package":"data/installer-package-check/result.json","windowed_worker":"data/windowed-worker-check/report.json","ui_and_history":"data/visual-validation/report.json","public_tiktok_download":"data/public-ui-report-0.5.json","local_single":"data/validation-0.5/report.json","local_playlists":"data/playlist-validation-0.5/report.json","local_compatibility":"data/compatibility-0.5/report.json","local_vimeo":"data/vimeo-validation/report.json","installer_lifecycle":"data/installer-lifecycle/20261016-230828/result.json","licenses":"installer/license-audit.json"}
report={key:read(value) for key,value in reports.items()}
destination=ROOT/"distribuicao";destination.mkdir(exist_ok=True);target=destination/setup.name
if target.exists():assert sha(target)==sha(setup),"Preserve previous delivery"
else:shutil.copy2(setup,target)
shutil.copytree(ROOT/"installer/licenses",destination/"licenses",dirs_exist_ok=True)
shutil.copy2(ROOT/"THIRD-PARTY.md",destination/"THIRD-PARTY.md")
readme="""Horizonte Downloader 0.5 — candidato para validação local

Execute HorizonteDownloader_Setup_0.5.exe. Instalação por usuário em LocalAppData,
menu Iniciar, atalho opcional e desinstalador configurados.
Python, Qt/PySide6, yt-dlp, curl_cffi, FFmpeg/FFprobe e Node estão incluídos.
Não envie somente o EXE da pasta dist: ele depende da pasta _internal.

O instalador não é assinado; SmartScreen poderá exibir aviso.
Não desative as proteções do Windows.

O teste executou Setup, mas falhou com Erro 5 no menu Iniciar e na chave HKCU
de desinstalação deste ambiente. A instalação foi revertida. Atalhos,
reinstalação e desinstalação não foram aprovados. Não houve Windows limpo.
A auditoria mantém textos LGPL-3.0/GPL-2.0 e fontes correspondentes pendentes.
Os avisos disponíveis estão incluídos. Não é uma liberação para distribuição pública.
"""
(destination/"LEIA-ME.txt").write_text(readme,encoding="utf-8")
report.update(version="0.5",candidate_only=True,project=str(ROOT),executable=str(exe),installer=str(target),installer_bytes=target.stat().st_size,installer_sha256=sha(target),executable_sha256=sha(exe),backup=str(backup/"project-complete.zip"),backup_bytes=previous["bytes"],original_04_preserved_and_hashes_unchanged=True,unchanged_core=core,dependencies_unchanged=True,new_original_geometric_icon=True,changed_files=sorted(changed),unit_tests=dict(total=count,passed=count-1,skipped=1,failed=0),public_extraction=public,installer_payload_files_verified=len(manifest),payload_private_path_scan_passed=True,installation_blocker="Setup exit 4 / Erro 5 no menu Iniciar e chave HKCU de desinstalação; rollback executado.",clean_windows_tested=False,perceptual_playback_tested=False,explorer_visually_tested=False,unsigned=True)
(ROOT/"release-report-0.5.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
text=f"""# Horizonte Downloader 0.5

Interface baseada na referência e histórico persistente implementados incrementalmente sobre a 0.4. Executável e instalador compilados. O instalador é candidato para validação local: instalação e auditoria de redistribuição ainda pendentes.

## Caminhos e preservação

- Projeto: `{ROOT}`.
- Executável: `{exe}`. Mantenha `_internal` junto dele.
- Pasta do instalador: `{destination}`.
- Instalador: `{target}`.
- Tamanho: {target.stat().st_size:,} bytes ({target.stat().st_size/1024/1024:.2f} MiB).
- SHA-256: `{sha(target)}`.
- Backup completo da 0.4: `{backup/'project-complete.zip'}` ({previous['bytes']:,} bytes).

Hashes do executável e instalador originais 0.4 iguais aos registrados no backup. Original e backup preservados. Dependências, binários de bin e módulos centrais de fila, rotas Vimeo, progresso, caminhos e integração de subprocessos permanecem iguais à 0.4. Lista completa de arquivos alterados no JSON.

## Alterações

`app/storage.py` mantém a tabela legada e cria histórico independente em SQLite. Só grava após verificação completa e arquivo final existente. Campos: ID, título, plataforma, URL original, data/hora, nome e caminho absoluto final, formato real, altura obtida do FFprobe, tamanho e tipo vídeo/áudio. Eventos repetidos não duplicam registros. Não importa nem varre downloads anteriores.

`app/ui.py` usa os novos módulos interface/theme/visuals/history_view/thumbnails/presentation. Navegação Baixar/Histórico/Configurações/Sobre mantém o processo de download ativo. Abrir arquivo/pasta usa o resultado final; arquivos movidos ou excluídos desabilitam essas ações. Baixar novamente reanalisa a URL original; remover exclui somente o registro e nunca a mídia. Configurações continuam no diretório de dados do usuário.

`catalog.py` acrescenta metadados de apresentação; `worker.py` os encaminha após sucesso; `verification.py` expõe a altura real. Seleção de formatos, FFmpeg e verificação existentes preservados. Prévia de miniatura opcional, assíncrona, limitada em bytes/tempo e com cache local; falha não impede download. Cartão de áudio reutiliza controles existentes; legendas e exportação de miniatura desativadas como Em breve. Opções avançadas e playlists preservadas.

## Capturas e comparação visual

São capturas reais de widgets Qt. O teste local usa conteúdo próprio de três segundos com cartela de teste e metadados de apresentação declarados pelo ensaio; extração, transferência, FFmpeg e worker compilado reais. As capturas públicas TikTok não usam fixture de metadados.

A referência 1448×1086 inclui aproximadamente 38 px de moldura superior; a captura do conteúdo usa 1448×1048. Comparação visual: navy/mint, hierarquia, sidebar e alinhamento dos cartões próximos à referência. Medidas reais: sidebar 258 px; prévia x=288/y=207/1121×385; progresso x=288/y=612/1121×254; outras opções em y=886. Permanecem diferenças de tipografia, moldura nativa, arte original da marca/montanha e pequenos espaçamentos. Os cartões futuros ficam acinzentados por requisito. Não se declara cópia pixel a pixel.

- [Baixar](qa/0.5/download-complete.png)
- [Histórico no executável compilado](qa/0.5/history-frozen-application.png)
- [Histórico vazio](qa/0.5/history-empty.png)
- [Arquivo ausente](qa/0.5/history-missing-file.png)
- [Configurações](qa/0.5/settings.png)
- [Download público TikTok](qa/0.5/public-tiktok-complete.png)
- [Histórico público](qa/0.5/public-history.png)
- [1280×900](qa/0.5/window-1280x900.png), [1000×740](qa/0.5/window-1000x740.png), [850×680](qa/0.5/window-850x680.png).

## Testes executados

- {count-1} testes aprovados; um não aplicável ao Python 3.12; nenhuma falha final. Histórico persistente, deduplicação, arquivo movido/ausente, remoção preservando mídia, título longo Unicode, navegação durante operação, erros, miniaturas opcionais com cache/timeout/limite.
- Transferências HTTP locais reais: 4K/1080p/720p, MP4/MKV, áudio original/MP3, merge/remux FFmpeg, decodificação completa e comparação dos pacotes de vídeo para detectar recodificação.
- Playlists locais: múltiplos vídeos/subconjunto/ordem/numeração/resoluções diferentes/indisponível/falha individual/cancelamento/retomada/arquivo verificado não repetido. Fixtures X/Pornhub e Vimeo exercitam regressões existentes e não equivalem a novos downloads públicos desses sites.
- Worker compilado real via QProcess, subsistema Windows GUI, progresso/erro/cancelamento sem falso sucesso, histórico reaberto pelo EXE. Navegação durante transferência não interrompe o processo. Três tamanhos menores sem overflow horizontal; ações acessíveis por rolagem quando necessário.
- TikTok público: download completo pelo worker compilado, MP4 HEVC+AAC, altura real 1920, 1.949.118 bytes, decodificação sem erros, timestamps iniciais iguais e registro persistente da URL original. Miniatura externa não carregou; fallback funcionou. O erro de console ao imprimir título Unicode ocorreu no relatório do ensaio, após salvar resultado e capturas; não na aplicação. Impressão do ensaio corrigida sem repetir o download já aprovado.
- Análises públicas aprovadas: Vimeo (até1080), TikTok (até1920) e Instagram Reels (até1280). Tentativas não aprovadas: YouTube, vídeo indisponível; X, amostra antiga com HTTP500 Domain Not Found; XVideos, HTTP404; Pornhub, vídeo desativado. Somente TikTok teve novo download público completo nesta sessão. Resultados/URLs no JSON; não foram alterados extratores para contornar essas falhas.
- Pacote com PATH somente System32: GUI, worker, FFmpeg/FFprobe/Node incluídos e destino persistente aprovados. Impersonação nativa disponível,38 alvos; não é teste de rede de todos eles. {len(manifest)} arquivos do payload conferidos por tamanho/SHA-256 e ausência dos caminhos privados procurados. 246 objetos de código compilado sem co_filename privado.

## Instalador e limitações

Inno Setup compilou o instalador em português brasileiro, por usuário em LocalAppData, menu Iniciar, atalho opcional e desinstalador. Setup foi executado no diretório de teste e copiou o payload, mas falhou com exit4 / Erro5 criando o menu Iniciar e a chave HKCU de desinstalação. Houve rollback automático. A mensagem de remoção bem-sucedida no log pertence ao rollback, não ao teste do desinstalador. Atalhos, reinstalação e desinstalação não foram aprovados. Nenhuma permissão ou proteção foi alterada.

Dependências incluídas e mantidas da 0.4: Python3.12.14, PySide6/Qt/Shiboken6.12.0, yt-dlp2026.8.19, curl_cffi0.16.3/CFFI2.1.1, Node24.19.0/yt-dlp-ejs0.8.0, FFmpeg/FFprobe N-127564-g3c92f003c7-20261015, certifi, requests, urllib3, idna, charset-normalizer, Mutagen e Cryptodomex. Build com PyInstaller6.22.3 e Inno Setup6.7.3. Não requer Python ou FFmpeg externos.

Não houve Windows limpo, reprodução perceptiva de sincronismo nem abertura visual em reprodutor/Explorer; testes verificam caminhos e estados dos botões. Instalador sem assinatura digital; SmartScreen poderá mostrar aviso de aplicativo não reconhecido.

Auditoria de redistribuição ainda aponta textos LGPL-3.0/GPL-2.0 e fontes correspondentes de FFmpeg/bibliotecas estáticas/Qt pendentes. Avisos disponíveis acompanham o candidato. Não é liberação para redistribuição pública. Consulte release-report-0.5.json para resultados completos.
"""
(ROOT/"RELEASE-0.5.md").write_text(text,encoding="utf-8")
print(json.dumps({k:report[k] for k in ("installer","installer_bytes","installer_sha256","backup","unit_tests")},ensure_ascii=True,indent=2))

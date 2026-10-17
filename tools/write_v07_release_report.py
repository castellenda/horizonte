"""Collect recorded evidence without promoting unexecuted tests to passes."""
import datetime,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
build=read('build-source-manifest.json');package=read('distribuicao/BUILD.json')
assert build['exe_sha256']==package['compiled_exe_sha256']
for name,digest in build['source_files'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
preservation=read('qa/0.7/preservation.json')
evidence=[
 'qa/0.7/ui/report-1.json','qa/0.7/ui/report-1.25.json','qa/0.7/ui/report-1.5.json',
 'qa/0.7/frozen-ui/report-1.json','qa/0.7/frozen-ui/report-1.25.json','qa/0.7/frozen-ui/report-1.5.json',
 'validation-v07-local-source.json','validation-v07-local-frozen.json',
 'data/v07-local-ui-source/report.json','data/v07-local-ui-frozen/report.json',
 'data/validation-0.7/report.json','data/playlist-validation-0.7/report.json',
 'data/compatibility-0.7/report.json','data/vimeo-validation/report.json',
 'transcription-validation-frozen.json','transcription-ui-frozen.json',
 'data/windowed-worker-check/report.json','data/visual-validation/report.json',
 'data/installer-package-check/result.json','data/final-installer-content/report.json',
]
results={name:read(name) for name in evidence}
lifecycles=sorted((ROOT/'data/installer-lifecycle').glob('*/result.json'))
lifecycle=read(lifecycles[-1].relative_to(ROOT).as_posix()) if lifecycles else {'installation':False,'reason':'No completed installer lifecycle report.'}
unitlog=(ROOT/'tests-v07-final.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'Ran 117 tests' in unitlog and 'OK (skipped=1)' in unitlog
limits=[
 'No clean Windows machine or RTX 2060 was available. Tests ran on Windows with RTX 4090; CPU inference and automatic CPU fallback were also executed.',
 'DPI checks used real Qt rendering with QT_SCALE_FACTOR, not changes to the Windows global display setting.',
 'The two-hour recording fixture repeats studio speech; this is not a two-hour unique recording or a formal word-error-rate evaluation.',
 'Public provider regression downloads were not re-executed in 0.7. Provider fixtures used real local HTTP transfers; URL transcription used yt-dlp over loopback.',
 'The native local-file dialog function was exercised with a mocked selection. Explorer/file-opening dispatch was tested without interactive playback or Explorer inspection.',
 'The installer is unsigned. Corresponding-source review for redistribution of FFmpeg/Qt dependencies is still pending in the inherited license audit.',
 'Persistent data intentionally retains the legacy AppData folder name Horizonte Downloader 0.6 for compatibility. Installer registration and shortcuts are separate.',
 'Extracted installer EXE rendering reuses canonical bundled resources and is distinct from a complete installed-environment test.',
]
report=dict(version='0.7',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 executable=build['executable'],installer=str(ROOT/'distribuicao/HorizonteDownloader_Setup_0.7.exe'),
 executable_sha256=build['exe_sha256'],installer_parts=package['parts'],installer_total_bytes=package['total_bytes'],
 unit_tests=dict(total=117,passed=116,skipped=1,skip_reason='CPython-specific compatibility test does not apply to this interpreter.'),
 changes=['Local-file transcription through the existing Whisper Turbo pipeline','Four live interface languages using Qt catalogs','Responsive sidebar and controls, waveform action icon, preserved mountains background, removed slogan','Canonical Horizonte name and version 0.7','Source-hash-verified canonical installer packaging'],
 dependencies_changed=False,python='3.12.14',dependencies=['PySide6/Qt 6.12.0','yt-dlp 2026.8.19','curl_cffi 0.16.3','FFmpeg and FFprobe N-127564-g3c92f003c7-20261015','Node 24.19.0','faster-whisper 1.2.1','CTranslate2 4.8.3','PyAV 17.1.0','NumPy 2.5.4','Whisper Large-v3 Turbo model (pinned revision)','cuBLAS/cuDNN/NVRTC runtime DLLs'],
 preservation=preservation,evidence=results,installer_lifecycle=lifecycle,limitations=limits,
 license_audit=read('installer/license-audit.json'))
(ROOT/'release-report-0.7.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
status='Instalação executada com sucesso.' if lifecycle.get('installation') else ('Instalação completa bloqueada pelas restrições deste ambiente: Erro 5 ao criar os atalhos e registrar a desinstalação em HKCU. O instalador reverteu a tentativa, removeu o executável de teste e preservou o arquivo de download usado como sentinela.' if lifecycle.get('blocked_by_environment') else 'Instalação completa não aprovada neste ambiente: '+lifecycle.get('error',lifecycle.get('reason','não concluída')))
md='''# Horizonte Downloader 0.7 — entrega de validação

Atualização incremental da 0.6: origem URL/arquivo local na transcrição, quatro idiomas de interface e ajustes pontuais de responsividade. Whisper Turbo, downloader, playlists, tema, logo e bibliotecas foram preservados. Não há edições Core/AI nesta versão.

## Validação executada

- 117 testes unitários: 116 aprovados, um ignorado por não se aplicar à versão do CPython.
- Quatro idiomas, cinco páginas e três tamanhos de janela, em escalas Qt 100%, 125% e 150%. Executável final comparado ao código-fonte por pixels.
- Dez formatos locais: MP4, MKV, MOV, WEBM, AVI, MP3, WAV, M4A, FLAC e Opus. GPU FP16, CPU int8 e alternativa automática de CPU. Arquivos originais preservados por SHA-256.
- Cancelamento, retomada de blocos confirmados, TXT/SRT, nomes Unicode, arquivos inválidos/sem áudio e origem alterada. Transcrição offline e áudio de duas horas (fixture repetida), concluído em aproximadamente 131 segundos nesta RTX 4090.
- Interface responsiva com QProcess real: arquivo local e URL servida por HTTP local, cancelamento/retomada e troca de idioma durante a operação. Títulos, caminhos e transcrições não são traduzidos.
- Regressões locais de downloads, 4K/1080p/720p, MP4/MKV/áudio, FFmpeg, verificação, playlists e histórico. Não equivalem a novos testes públicos de cada provedor.
- Python e FFmpeg externos removidos do PATH dos testes do pacote; executável, ferramentas de mídia, 38 alvos de impersonação e persistência do destino verificados.
- Executável e catálogos extraídos do instalador final e comparados por hash ao build atual; interface do executável extraído conferida em quatro idiomas a 100% e 150%.

## Instalação e limites

'''+status+'''

Consulte `installer_lifecycle` no relatório JSON para o resultado exato. Não se declara instalação, atalhos ou desinstalação aprovados quando bloqueados pelo ambiente. Não foi disponibilizado Windows limpo nem RTX 2060. Seleção nativa de arquivo e abertura de pasta tiveram despacho automatizado; não houve avaliação manual de reprodução audiovisual ou medição formal de precisão.

O instalador é candidato para validação local, sem assinatura digital. A revisão de fontes correspondentes de FFmpeg/Qt para redistribuição pública permanece pendente, como na auditoria herdada. Não desative as proteções do Windows.

## Preservação e arquivos

Backup completo da 0.6: 18.323 arquivos, arquivo deduplicado de 13.862.040.155 bytes, CRC e SHA-256 de todos os blobs verificados. Código, executável aprovado e cinco partes dos instaladores da 0.6 novamente conferidos por hash. A 0.5 e as experiências no E não foram alteradas.

As seis alterações de módulos existentes concentram-se em `history_view.py`, `interface.py`, `transcription.py`, `transcription_view.py`, `ui.py` e `visuals.py`. Novo `i18n.py`, catálogos Qt e testes específicos. Ferramentas de compilação e validação foram adaptadas para 0.7. A lista completa comparada à base está no JSON. Componentes de download, seleção, fila, verificação, armazenamento e runtime mantêm os hashes da base.

O diretório de dados conserva o nome legado `Horizonte Downloader 0.6` para aproveitar preferências, histórico e checkpoints. Instalação 0.7 e seus atalhos têm identificação separada. Downloads e dados não são alvos de exclusão pelo desinstalador.

Pasta do instalador: `'''+str(ROOT/'distribuicao')+'''`

Executável: `'''+build['executable']+'''`

Mantenha o setup .exe e os dois .bin juntos. Para uso portátil, mantenha o executável ao lado de toda a pasta `_internal`. Tamanhos e hashes estão em `release-report-0.7.json` e `distribuicao/BUILD.json`.
'''
(ROOT/'RELEASE-0.7.md').write_text(md,encoding='utf-8')
output=ROOT/'distribuicao'
shutil.copytree(ROOT/'installer/licenses',output/'licenses',dirs_exist_ok=True)
shutil.copy2(ROOT/'THIRD-PARTY.md',output/'THIRD-PARTY.md')
(output/'LEIA-ME.txt').write_text('Horizonte Downloader 0.7 — candidato para validação local\n\nMantenha o setup .exe e TODOS os arquivos .bin juntos. Execute HorizonteDownloader_Setup_0.7.exe.\nInstalação por usuário; Python, FFmpeg e modelo Whisper Turbo estão incluídos.\nNão exclui downloads ao desinstalar. Não inclui cookies ou credenciais.\n\nSem assinatura digital; o Windows pode mostrar um aviso de aplicativo não reconhecido.\nRevisão de fontes correspondentes para redistribuição pública ainda pendente.\nConsulte THIRD-PARTY.md e licenses para os avisos dos componentes.\n',encoding='utf-8')
print(json.dumps(dict(installer_bytes=package['total_bytes'],lifecycle=lifecycle,report=str(ROOT/'release-report-0.7.json')),ensure_ascii=False))

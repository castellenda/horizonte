"""Collect 0.8 evidence and refresh continuity without touching application inputs."""
import datetime,hashlib,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args])

build=read('build-source-manifest.json');package=read('distribuicao-0.8/BUILD.json')
assert build['exe_sha256']==package['compiled_exe_sha256']
for name,digest in build['source_files'].items():assert sha(ROOT/name)==digest,name
evidence_names=[
    'validation-v08-queue-source.json','validation-v08-queue-frozen.json',
    'data/validation-0.8/report.json','data/playlist-validation-0.8/report.json',
    'data/v08-local-ui-frozen/report.json','transcription-ui-v08-frozen.json',
    'data/installer-package-check-0.8/result.json','data/final-installer-content-0.8/report.json',
]
for scale in ('1','1.25','1.5'):
    evidence_names += [f'qa/0.8/ui/report-{scale}.json',f'qa/0.8/queue-ui/report-{scale}.json',f'qa/0.8/frozen-ui/report-{scale}.json']
evidence={name:read(name) for name in evidence_names}
assert evidence['validation-v08-queue-frozen.json']['passed']
assert evidence['data/final-installer-content-0.8/report.json']['passed']
for name,result in evidence.items():
    if 'passed' in result:assert result['passed'],name
units=(ROOT/'tests-v08-final.log').read_text(encoding='utf-8-sig')
assert 'Ran 128 tests' in units and 'OK (skipped=1)' in units
old_build=read('checkpoints/v0.7/build-source-manifest.json')
assert sha(ROOT/'dist/HorizonteDownloader-0.7/HorizonteDownloader-0.7.exe')==old_build['exe_sha256']
old_package=read('checkpoints/v0.7/artifacts.json')
for row in old_package['parts']:assert sha(ROOT/'distribuicao'/row['file'])==row['sha256']
core=['app/transcription.py','app/catalog.py','app/playlists.py','app/playlist_queue.py','app/runtime.py',
      'app/verification.py','app/storage.py','app/paths.py','app/desktop.py','app/history_view.py',
      'app/visuals.py','requirements.lock.txt','models/model-manifest.json','gpu-runtime/provenance.json']
for name in core:assert (ROOT/name).read_bytes()==git('show','v0.7-approved:'+name),name
limits=[
    'Tests used owned media and loopback HTTP/HLS; public provider downloads were not re-executed. Native yt-dlp extraction was used for the independent-queue HLS cases.',
    'DPI validation used Qt scaling at 100/125/150 percent; Windows global display settings were not changed.',
    'No clean Windows machine was available. Full 0.8 installation/reinstallation/uninstallation were not executed: the restricted environment already blocks shortcuts/HKCU, and only about 2 GB remained after preserving both distributions.',
    'Installer EXE and catalogs were actually extracted and rendered; this reused canonical bundled resources and does not equal a full installed-environment test.',
    'Local-file chooser selection and Explorer dispatch were automated/mocked. No manual audiovisual playback, formal WER test, or new multi-hour inference run was performed.',
    'The package is unsigned and candidate-only; inherited FFmpeg/Qt corresponding-source review for public redistribution is still pending.',
    'Raw queue input accepts individual videos; playlist-only or multi-video containers use the existing playlist analysis. Interrupted pending work requires explicitly starting the queue after reopening.',
]
report=dict(version='0.8',status='candidate for user validation',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    base_tag='v0.7-approved',branch='update/0.8',executable=build['executable'],executable_sha256=build['exe_sha256'],
    installer=str(ROOT/'distribuicao-0.8/HorizonteDownloader_Setup_0.8.exe'),installer_parts=package['parts'],installer_total_bytes=package['total_bytes'],
    unit_tests=dict(total=128,passed=127,skipped=1),dependencies_changed=False,
    unchanged_core_files=core,previous_07_executable_and_installer_preserved=True,full_backup_repeated=False,
    changes=['Compact segmented transcription source selector','Proportional settings language selector','Independent persistent sequential download queue with immutable per-item options','Existing worker, format selection, FFmpeg verification and history reused'],
    main_files=['app/segmented.py','app/transcription_view.py','app/interface.py','app/download_queue.py','app/queue_view.py','app/ui.py','app/worker.py','app/i18n.py','app/theme.py','translations/','tests/test_v08.py','installer/HorizonteDownloader.iss','tools/build_code_update.py','tools/build_installer.py'],
    fixed_during_validation=['External queue titles excluded from localization','Active item automatically shown in queue','Queue pauses on persistence failure instead of an immediate retry loop','Previous playlist progress hidden when an independent item starts','Current history metadata only falls back to a matching analyzed URL'],
    evidence=evidence,limitations=limits,license_audit=read('installer/license-audit.json'))
(ROOT/'release-report-0.8.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
checkpoint_dir=ROOT/'checkpoints/v0.8';checkpoint_dir.mkdir(parents=True,exist_ok=True)
summary={key:report[key] for key in ('version','status','created_utc','base_tag','unit_tests','changes','main_files','fixed_during_validation','dependencies_changed','unchanged_core_files','previous_07_executable_and_installer_preserved','limitations')}
summary['evidence_origins']=evidence_names
summary['queue_validation']=evidence['validation-v08-queue-frozen.json']
summary['installer_content']=evidence['data/final-installer-content-0.8/report.json']
(checkpoint_dir/'validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copy2(ROOT/'distribuicao-0.8/BUILD.json',checkpoint_dir/'artifacts.json')
shutil.copy2(ROOT/'installer/payload-manifest.json',checkpoint_dir/'payload-manifest.json')
shutil.copy2(ROOT/'build-source-manifest.json',checkpoint_dir/'build-source-manifest.json')
output=ROOT/'distribuicao-0.8'
shutil.copytree(ROOT/'installer/licenses',output/'licenses',dirs_exist_ok=True)
shutil.copy2(ROOT/'THIRD-PARTY.md',output/'THIRD-PARTY.md')
(output/'LEIA-ME.txt').write_text('''Horizonte Downloader 0.8 — candidato para validação local

Mantenha HorizonteDownloader_Setup_0.8.exe e OS DOIS arquivos .bin juntos.
O EXE pequeno inicia a instalação; o conteúdo completo está nos .bin.
Instalação por usuário, sem exigir Python/FFmpeg/CUDA externos.

0.8: topo compacto em Transcrever, Configurações refinadas e fila de vários links.
A fila aceita um link por linha, guarda as opções de cada item e baixa um por vez.
Cancelar encerra o item atual; os próximos continuam. Para parar o avanço, pause a fila.
Remover aguardando/Limpar finalizados não apagam os arquivos baixados.

Instalador sem assinatura digital; SmartScreen pode mostrar aplicativo não reconhecido.
Revisão de fontes correspondentes para redistribuição pública ainda pendente.
Consulte THIRD-PARTY.md e licenses. Não desative proteções do Windows.
''',encoding='utf-8')
(ROOT/'RELEASE-0.8.md').write_text(f'''# Horizonte Downloader 0.8 — entrega para validação

Atualização incremental da 0.7 aprovada, na branch update/0.8. O código e os artefatos anteriores são recuperáveis pelo checkpoint v0.7-approved e bundle preservado. Não foi repetido backup integral nem instalada/atualizada dependência.

## Mudanças

- Transcrever: seletor segmentado compacto Link de vídeo/Arquivo local; exibe somente o campo do modo ativo, sem os três rótulos redundantes. Demais opções, pipeline e exportação preservados.
- Configurações: dropdown de idioma limitado a 260 px, card proporcional e linha de destino responsiva. Idioma imediato, pasta e ilustração da sidebar preservados.
- Baixar: Adicionar à fila após análise e painel Adicionar links (um por linha), sem nova aba. Fila sequencial, status/progresso por item, opções copiadas por item, inclusão durante transferência, remoção antes de iniciar, cancelamento com avanço, erro com continuidade, pausa e limpeza de registros finalizados.
- Filas pendentes são preservadas localmente; ao reabrir, precisam de Iniciar fila. Até 100 links por inclusão e 500 registros. Resolução de links ainda não analisados é um teto por vídeo, sem upscale. Formato manual de um vídeo analisado é preservado.

## Testes executados

128 testes: 127 aprovados e um ignorado por versão de CPython não afetada. Layouts em quatro idiomas, cinco páginas e três tamanhos, com escalas Qt 100/125/150%; fila preenchida também conferida em 36 combinações.

Fila real com Qt, QProcess, yt-dlp e mídia HLS própria por HTTP local: 2/3/4 links, adição durante transferência, botão de remoção do item aguardando, botão de cancelamento, próximo automático, erro HTTP seguido de sucesso, pausa/continuação, MP4, MKV e MP3. O teste com EXE compilado iniciou 21 workers sem sobreposição e registrou 17 arquivos verificados no histórico.

Regressões reais locais de download individual, playlist, 4K/1080p/720p, seleção automática/manual, áudio, combinação FFmpeg e decodificação. Transcrição local e URL em worker compilado, TXT/SRT, navegação/troca de idioma durante operação, cancelamento e retomada sem repetir bloco confirmado.

Pacote verificado sem Python/FFmpeg externos no PATH, ferramentas incluídas e 38 alvos de impersonação. EXE e catálogos extraídos do setup final foram comparados por hash e a interface extraída conferida nos quatro idiomas a 100/150%. Versão binária 0.8.0.0.

## Limitações e pendências

Não foram reexecutados downloads públicos dos provedores, teste em Windows limpo, reprodução audiovisual manual ou precisão formal de transcrição. Testes de DPI são renderização Qt. Escolha nativa de arquivo/Explorer tiveram seleção ou despacho simulado. O modelo e o backend de transcrição não mudaram; não repetimos inferência de várias horas.

Instalação/reinstalação/desinstalação completa da 0.8 não foram executadas: este ambiente restringe atalhos/HKCU (Erro 5 já registrado na 0.7) e o espaço restante é insuficiente para outra instalação completa. A extração e execução do conteúdo do instalador passaram; isso não equivale a aprovar seu ciclo completo em outro Windows. Pacote sem assinatura e auditoria de fontes correspondentes FFmpeg/Qt para redistribuição pública ainda pendente.

## Arquivos e caminhos

Principais: app/segmented.py, transcription_view.py, interface.py, download_queue.py, queue_view.py, ui.py, worker.py, i18n.py, theme.py; catálogos Qt, testes específicos e configuração de compilação/instalador. O relatório JSON contém detalhes e evidências. Downloader legado, playlist, verificação, histórico, modelos e runtime foram preservados nos componentes não relacionados.

Executável: `{build['executable']}`

Instalador: `{output/'HorizonteDownloader_Setup_0.8.exe'}`

Tamanho dos três arquivos: {package['total_bytes']:,} bytes (~2,99 GB). Mantenha EXE e dois .bin juntos. Para executar sem instalar, mantenha toda a pasta _internal ao lado do EXE. O repositório continua na pasta 4k-downloader-0.7 por continuidade; os novos artefatos são 0.8 e não substituem os da 0.7.

Checkpoint de entrega: v0.8-candidate. A tag v0.7-approved não foi movida. Consulte PROJECT_STATE.md, BUILD.md e TESTS.md antes da próxima atualização.
''',encoding='utf-8')
print(json.dumps(dict(installer_total_bytes=package['total_bytes'],report=str(ROOT/'release-report-0.8.json'),previous_07_preserved=True),ensure_ascii=False))

from pathlib import Path
import shutil,json,tarfile,hashlib,urllib.request,subprocess
R=Path(__import__('os').environ.get('HORIZONTE_PROJECT_ROOT',str(Path(__file__).resolve().parents[4]))).resolve();A=Path(__import__('os').environ['HORIZONTE_APP_BUNDLE']);assert A.resolve().is_relative_to((R/'candidates').resolve()) or A.resolve().is_relative_to((R/'builds').resolve()),'Do not modify an installed/released application';L=A/'Contents/Resources/Licenses';L.mkdir(exist_ok=True);S=R/'builds/third-party-sources'
shutil.copytree(S,L/'ThirdPartySources',dirs_exist_ok=True)
N=L/'Notices'
if N.exists():shutil.rmtree(N)
N.mkdir(exist_ok=True)
for archive in S.rglob('*'):
 if not archive.is_file() or not any(archive.name.endswith(x) for x in ['.tar.gz','.tgz','.tar.xz','.tar.bz2']):continue
 try:
  with tarfile.open(archive) as t:
   for member in t.getmembers():
    p=Path(member.name)
    if member.isfile() and len(p.parts)<=3 and member.size<4000000 and any(p.name.upper().startswith(x) for x in ['LICENSE','LICENCE','COPYING','COPYRIGHT','NOTICE','AUTHORS']):
     out=N/archive.parent.name/p;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(t.extractfile(member).read())
 except tarfile.TarError:pass
M=L/'Models';M.mkdir(exist_ok=True)
urls={'Whisper-MIT.txt':'https://raw.githubusercontent.com/openai/whisper/main/LICENSE','MLX-Whisper-MIT.txt':'https://raw.githubusercontent.com/ml-explore/mlx-examples/main/LICENSE','Apache-2.0.txt':'https://www.apache.org/licenses/LICENSE-2.0.txt','CC-BY-4.0.html':'https://raw.githubusercontent.com/creativecommons/cc-legal-tools-data/main/docs/licenses/by/4.0/legalcode.en.html'}
for name,url in urls.items():
 out=M/name
 if not out.exists():
  with urllib.request.urlopen(url,timeout=40) as response:out.write_bytes(response.read())
for name,relative in [('Community-1-README.md','data/diarization-095/models/community-1/README.md'),('Alignment-Portuguese-README.md','data/diarization-095/models/alignment/README.md')]:shutil.copy2(A/'Contents/Resources/app'/relative,M/name)
models=[]
for directory in [A/'Contents/Resources/app/models',A/'Contents/Resources/app/data/diarization-095/models']:
 for p in sorted(directory.rglob('*')):
  if p.is_file() and not p.is_symlink():
   h=hashlib.sha256()
   with p.open('rb') as f:
    for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
   models.append(dict(path=str(p.relative_to(A)),bytes=p.stat().st_size,sha256=h.hexdigest()))
(M/'MANIFEST.json').write_text(json.dumps(models,indent=2))
(M/'ATTRIBUTION.md').write_text('''# Modelos incluídos

Whisper large-v3-turbo: OpenAI, licença MIT. Conversão CPU por mobiuslabsgmbh/faster-whisper-large-v3-turbo (revisão 0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf); conversão MLX por mlx-community/whisper-large-v3-turbo (revisão a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb). Sem alteração dos pesos recebidos.

Alinhamento: JonatasGrosman/wav2vec2-large-xlsr-53-portuguese, Apache-2.0; model card e licença anexos. Os pesos originais são preservados.

Diarização: pyannote/speaker-diarization-community-1, revisão 3533c8cf8e369892e6b79ff1bf80f7b0286a54ee, CC-BY-4.0, autores pyannote. Pesos obtidos e fornecidos pelo proprietário com acesso autorizado; redistribuição dos pesos inalterados conforme a licença indicada no model card. A licença não transfere credenciais ou uma conta Hugging Face. Leia o model card para limitações, usos, atribuição e referência científica.

Os arquivos MANIFEST.json registram hashes e tamanhos. Nenhuma autenticação, cookie ou token é incluído.
''')
custom=L/'ThirdPartySources/ffmpeg-7-lgpl-build';custom.mkdir(exist_ok=True)
shutil.copy2(R/'builds/ffmpeg7-lgpl/ffmpeg-7.1.5/ffbuild/config.mak',custom/'config.mak')
config=(R/'builds/ffmpeg7-lgpl/configure.log').read_text();(custom/'configure-summary.txt').write_text(config)
recipe='''# Run from the verified FFmpeg 7.1.5 source archive included in ../ffmpeg-7.
./configure --prefix="$PWD/../install" --install-name-dir=@loader_path --enable-shared --disable-static --enable-pic --disable-debug --disable-doc --disable-programs --disable-gpl --disable-nonfree --disable-autodetect --arch=arm64 --target-os=darwin --cc=/usr/bin/clang --extra-cflags='-arch arm64 -mmacosx-version-min=27.0' --extra-ldflags='-arch arm64 -mmacosx-version-min=27.0'
make -j8
make install
''';(custom/'BUILD.sh').write_text(recipe)
# Remove developer paths from build metadata only; source archives are unchanged.
for p in custom.iterdir():
 if p.suffix!='.xz':p.write_text(p.read_text().replace(str(R/'builds/ffmpeg7-lgpl'),'<BUILD_ROOT>'))
(L/'README.md').write_text('''# Componentes de terceiros — Horizon Downloader macOS v1.0

Os avisos e licenças originais das bibliotecas Python estão nos respectivos diretórios `.dist-info` e em Notices. PYTHON_DEPENDENCIES.json contém nomes e versões. ThirdPartySources contém fontes oficiais correspondentes, receitas disponíveis e verificações SHA-256; estes são componentes de terceiros, não o projeto privado Horizon.

Python: licença PSF; PySide6/Qt e Shiboken: LGPLv3 (componentes dinamicamente carregados); MLX e Whisper: MIT; PyTorch, torchaudio e CTranslate2: licenças indicadas nas distribuições; modelos: Models/ATTRIBUTION.md e model cards.

FFmpeg 7.1.5 usado em processo pelo motor avançado foi recompilado como LGPL 2.1 ou posterior, sem GPL/nonfree e sem bibliotecas externas autodetectadas. PyAV conserva suas bibliotecas LGPL das wheels originais. Qt conserva suas bibliotecas LGPL. Os programas independentes ffmpeg/ffprobe 9.0.2 e suas dependências possuem componentes GPLv3; executam como processos separados, por argumentos/arquivos, e não são vinculados ao código privado do Horizon. Suas fontes e licenças são fornecidas em ThirdPartySources/ffmpeg e demais componentes.

As alterações dos binários pré-compilados se limitam a seleção ARM64, caminhos de bibliotecas relativos, inclusão da SDL3 carregada dinamicamente e assinatura ad hoc. O código algorítmico desses componentes não foi modificado. A receita específica de FFmpeg LGPL está em ThirdPartySources/ffmpeg-7-lgpl-build.

Os componentes LGPL são bibliotecas compartilhadas substituíveis dentro de Contents/Resources/runtime, Contents/Resources/app/lib/ffmpeg7 e Contents/Frameworks. É permitido substituir/reconectar esses componentes e depurá-los para esse fim, conforme suas licenças. Uma modificação invalida a assinatura ad hoc: re-assine os componentes alterados e o bundle para execução ARM64; não desative as proteções do macOS. A licença do código privado não restringe os direitos concedidos pelas licenças de terceiros.

As licenças e avisos específicos prevalecem sobre este resumo. Nenhum componente é apresentado como propriedade exclusiva do Horizon. Leia as fontes e licenças antes de redistribuir componentes modificados.
''')
subprocess.run(['/usr/bin/codesign','--force','--sign','-','--timestamp=none',str(A)],capture_output=True,check=True)
subprocess.run(['/usr/bin/codesign','--verify','--deep','--strict',str(A)],capture_output=True,check=True)
print('License resources ready',len(models),'model files')

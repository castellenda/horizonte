"""User-run setup after accepting the official Community-1 conditions.

Never run by the app. No saved login, token file, CLI token argument, browser
credentials, cloud inference or automatic acceptance of model conditions.
"""
import argparse
import getpass
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from experiments.diarization095.storage import atomic,sha

REPOSITORY='pyannote/speaker-diarization-community-1'
REVISION='3533c8cf8e369892e6b79ff1bf80f7b0286a54ee'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--conditions-already-accepted',action='store_true')
    args=parser.parse_args()
    if not args.conditions_already_accepted:
        parser.error('First review and accept https://huggingface.co/'+REPOSITORY+' using your own account.')
    if not sys.stdin.isatty():
        parser.error('Use an interactive local terminal; do not supply a token in commands or files.')
    base=ROOT/'data/diarization-095'
    os.environ.update(HF_HOME=str(base/'cache/huggingface'),HF_HUB_DISABLE_IMPLICIT_TOKEN='1',
                      HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_XET='1',HF_TOKEN='',
                      HUGGING_FACE_HUB_TOKEN='',DO_NOT_TRACK='1')
    from huggingface_hub import snapshot_download
    token=getpass.getpass('Hugging Face read token (hidden, not saved): ')
    if not token:return 2
    try:
        directory=Path(snapshot_download(REPOSITORY,revision=REVISION,token=token,
                           local_dir=base/'models/community-1',max_workers=2,
                           allow_patterns=['config.yaml','README.md','embedding/*','segmentation/*','plda/*']))
    except Exception:
        # Exceptions can contain signed transport URLs; never persist them.
        print('Download failed. Check model access, token permission and network. No login was saved.',file=sys.stderr)
        return 1
    finally:
        token=None
    files={str(p.relative_to(directory)):dict(bytes=p.stat().st_size,sha256=sha(p))
           for p in directory.rglob('*') if p.is_file() and '.cache' not in p.relative_to(directory).parts}
    atomic(directory/'provenance.json',dict(repository=REPOSITORY,revision=REVISION,
                                           license='CC-BY-4.0',files=files,credentials_saved=False))
    print(str(directory))
    return 0


if __name__=='__main__':sys.exit(main())

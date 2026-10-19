"""Explicit anonymous download of ungated models only; never user credentials."""
import argparse
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from experiments.diarization095.storage import atomic,sha


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--with-embeddings',action='store_true')
    parser.add_argument('--models-only',action='store_true');args=parser.parse_args()
    base=ROOT/'data/diarization-095'
    os.environ.update(HF_HOME=str(base/'cache/huggingface'),HF_HUB_DISABLE_IMPLICIT_TOKEN='1',
                      HF_HUB_DISABLE_TELEMETRY='1',HF_TOKEN='',HUGGING_FACE_HUB_TOKEN='',
                      HF_HUB_DISABLE_XET='1',DO_NOT_TRACK='1')
    from huggingface_hub import HfApi,snapshot_download
    models=[('alignment','jonatasgrosman/wav2vec2-large-xlsr-53-portuguese',
             ['config.json','preprocessor_config.json','tokenizer_config.json','special_tokens_map.json',
              'vocab.json','pytorch_model.bin','README.md','.gitattributes'])]
    if args.with_embeddings:
        models.append(('embedding','pyannote/wespeaker-voxceleb-resnet34-LM',
                       ['pytorch_model.bin','config.yaml','README.md']))
    records={}
    for label,repository,patterns in models:
        info=HfApi(token=False).model_info(repository,token=False,files_metadata=True)
        # Gating must be handled by the user. Never attempt a mirror or bypass.
        if info.gated:raise RuntimeError('Model requires user acceptance; no download attempted: '+repository)
        path=snapshot_download(repository,revision=info.sha,allow_patterns=patterns,
                               local_dir=base/'models'/label,token=False,max_workers=2)
        files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in Path(path).iterdir() if p.is_file()}
        records[label]=dict(repository=repository,revision=info.sha,files=files,
                            license=(info.card_data or {}).get('license'),token_used=False)
        atomic(base/'models/provenance.json',records)
        print(label,info.sha,sum(x['bytes'] for x in files.values()),flush=True)
    if not args.models_only:
        import nltk
        nltk.download('punkt_tab',download_dir=str(base/'cache/nltk'),raise_on_error=True)
    atomic(base/'models/provenance.json',records)


if __name__=='__main__':main()

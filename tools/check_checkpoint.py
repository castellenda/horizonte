"""Read-only, stdlib-only checkpoint check; heavyweight hashes are opt-in."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def git(*args):
    result = subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True,
                            text=True, encoding='utf-8', errors='replace')
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def within(relative):
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('Manifest path escapes repository: ' + relative)
    path = (ROOT / rel).resolve()
    if path.is_relative_to(ROOT):
        return path
    # Migration stores heavy resources in sibling directories owned by this project.
    # Only explicitly mapped junctions inside the owned storage root are accepted.
    marker = ROOT / '.horizonte-layout.json'
    if marker.is_file():
        layout = json.loads(marker.read_text(encoding='utf-8'))
        storage = (ROOT / layout['storage_root']).resolve()
        if storage == ROOT.parent:
            for link, target in layout['junctions'].items():
                prefix = Path(link)
                expected = (ROOT / target).resolve()
                if (rel == prefix or prefix in rel.parents) and expected.is_relative_to(storage):
                    if (ROOT / prefix).resolve() == expected and path.is_relative_to(expected):
                        return path
    raise ValueError('Manifest path escapes repository: ' + relative)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', action='store_true',
                        help='Also hash existing EXE and installer (~3 GB).')
    args = parser.parse_args()
    errors = []
    checkpoint = json.loads((ROOT / 'CHECKPOINT.json').read_text(encoding='utf-8'))
    tag = checkpoint['baseline_tag']
    assert Path(git('rev-parse', '--show-toplevel')).resolve() == ROOT
    approved = git('rev-parse', tag + '^{commit}')
    head = git('rev-parse', 'HEAD')
    if head != approved:
        errors.append('HEAD differs from the approved checkpoint; inspect the log/diff, do not reset blindly.')
    # Prevent a locally replaced manifest from claiming that altered files passed.
    recorded = json.loads(git('show', tag + ':CHECKPOINT.json'))
    if checkpoint != recorded:
        errors.append('CHECKPOINT.json differs from the immutable tagged copy.')
    for name, digest in recorded['source_files'].items():
        path = within(name)
        if not path.is_file() or sha(path) != digest:
            errors.append('Source/build fingerprint mismatch: ' + name)
    status = git('status', '--porcelain', '--untracked-files=normal')
    if status:
        errors.append('Working tree has changes; inspect authorship and scope before proceeding.')
    checked = []
    if args.artifacts:
        manifest = json.loads((ROOT / recorded['artifacts_manifest']).read_text(encoding='utf-8'))
        paths = [(recorded['executable'], recorded['executable_sha256'])]
        paths += list(recorded.get('additional_artifacts',{}).items())
        paths += [(recorded.get('installer_directory', 'distribuicao') + '/' + row['file'], row['sha256'])
                  for row in manifest['parts']]
        for name, digest in paths:
            path = within(name)
            if not path.is_file() or sha(path) != digest:
                errors.append('External artifact missing or changed: ' + name)
            else:
                checked.append(name)
    print(json.dumps(dict(ok=not errors, tag=tag, approved_commit=approved,
                          head=head, small_files_checked=len(recorded['source_files']),
                          artifacts_checked=checked, git_status=status, errors=errors),
                     ensure_ascii=True, indent=2))
    return 1 if errors else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps(dict(ok=False, error=str(exc)), ensure_ascii=True))
        sys.exit(1)

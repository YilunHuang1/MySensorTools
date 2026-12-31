"""Check the source-tree launcher and standalone copy contract without installing the package."""
from html import unescape
import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

from tools import ROOT, load_catalog, sync_copies


def invoke(cwd, *arguments):
    return subprocess.run([sys.executable, '-S', str(ROOT / 'tools.py'), *arguments],
                          cwd=cwd, capture_output=True, text=True, timeout=15)


def test_catalog_covers_standalone_folders_and_mirrors(tmp_path):
    commands, copies = load_catalog(ROOT)
    folders = json.loads((ROOT / 'tools.json').read_text())
    tracked = subprocess.check_output(['git', 'ls-files', '*/STANDALONE.md'], cwd=ROOT, text=True)
    docs = {Path(f['folder']) / 'STANDALONE.md' for f in folders}
    assert len(docs) == len(folders)
    assert docs | {p for p in copies if p.name == 'STANDALONE.md'} == set(map(Path, tracked.splitlines()))
    assert all((ROOT / path).is_file() and desc for path, desc in commands.values())
    result = invoke(tmp_path, 'list')
    assert result.returncode == 0
    assert {line.split()[0] for line in result.stdout.splitlines()} == set(commands)
    assert invoke(tmp_path, 'sync').returncode == 0
    assert 'uwb-truth' in invoke(tmp_path, 'list', '真值').stdout
    assert 'lidar-check' in invoke(tmp_path, 'list', '雷达').stdout
    assert invoke(tmp_path, 'run', 'missing').returncode == 2


def test_offline_guide_matches_catalog_and_manual(tmp_path):
    result = subprocess.run([sys.executable, '-S', str(ROOT / 'docs/build_guide.py'), '--check'],
                            cwd=tmp_path, capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    page = (ROOT / 'docs/TOOLS_GUIDE.html').read_text(encoding='utf-8')
    commands, _ = load_catalog(ROOT)
    assert set(re.findall(r'<article id="([^"]+)"', page)) == set(commands)

    # A copy button must never combine two commands or truncate a continuation.
    manual = (ROOT / 'docs/TOOLS_GUIDE.md').read_text(encoding='utf-8')
    expected = []
    for language, block in re.findall(r'```(\w+)\n(.*?)\n```', manual, re.S):
        if language != 'bash':
            expected.append(block)
            continue
        line = ''
        for part in block.splitlines(keepends=True):
            line += part
            if not part.endswith('\\\n'):
                expected.append(line.rstrip('\n'))
                line = ''
        assert not line
    examples = re.findall(r'<pre [^>]*><code>(.*?)</code></pre>', page, re.S)
    assert [unescape(code) for code in examples] == expected


def test_launcher_preserves_arguments_working_directory_and_status(tmp_path):
    (tmp_path / 'old file.json').write_text('{"data":[true,2]}')
    (tmp_path / 'new.json').write_text('{"data":[1,2,3]}')
    args = ('run', 'isp-diff', 'old file.json', 'new.json', '--limit', '1')
    result = invoke(tmp_path, *args)
    assert result.returncode == 0
    assert 'MODIFIED: data[0]' in result.stdout and 'ADDED=1' in result.stdout
    assert 'ADDED: data[2]' not in result.stdout
    (tmp_path / 'new.json').unlink()
    assert invoke(tmp_path, *args).returncode == 1


def test_no_arguments_show_device_help_without_connecting(tmp_path):
    result = invoke(tmp_path, 'run', 'uwb-ble')
    assert result.returncode == 0 and '--allow-device-control' in result.stdout
    assert not list(tmp_path.iterdir())


def test_sync_is_read_only_by_default_and_only_updates_declared_files(tmp_path):
    source = Path('source.py')
    target = Path('tool/module.py')
    mapping = {target: source}
    (tmp_path / source).write_text('first')
    assert sync_copies(tmp_path, mapping) == 1
    assert not (tmp_path / target).exists()
    assert sync_copies(tmp_path, mapping, write=True) == 0
    unrelated = tmp_path / 'tool/user.txt'
    unrelated.write_text('keep')
    (tmp_path / source).write_text('second')
    assert sync_copies(tmp_path, mapping) == 1
    assert (tmp_path / target).read_text() == 'first'
    assert sync_copies(tmp_path, mapping, write=True) == 0
    assert (tmp_path / target).read_text() == 'second'
    assert sync_copies(tmp_path, mapping) == 0
    assert unrelated.read_text() == 'keep'


def test_sync_refuses_symlink_outside_tree(tmp_path):
    project = tmp_path / 'project'
    project.mkdir()
    (project / 'source').write_text('new')
    (project / 'other').symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError, match='unsafe'):
        sync_copies(project, {Path('other/file'): Path('source')}, write=True)
    assert not (tmp_path / 'file').exists()

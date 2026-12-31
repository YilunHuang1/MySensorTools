#!/usr/bin/env python3
"""在源码目录列出和启动工具，检查可独立复制的运行文件。仅依赖 Python 标准库。"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent
CATEGORIES = {'lidar': '激光雷达 点云', 'imu': '惯性测量单元 惯导', 'uwb': '超宽带 测距',
              'camera': '相机 摄像头', 'infrared': '红外', 'common': '通用'}


def load_catalog(root):
    folders = json.loads((root / 'tools.json').read_text(encoding='utf-8'))
    commands = {}
    copies = {}
    for tool in folders:
        folder = Path(tool['folder'])
        for name, entry in tool['commands'].items():
            if name in commands:
                raise ValueError(f'duplicate command: {name}')
            commands[name] = (folder / entry['script'], entry['description'])
        if tool['modules']:
            for module in ['__init__', *tool['modules']]:
                source = Path('sensor_tools') / f'{module}.py'
                copies[folder / source] = source
        for target, source in tool.get('copies', {}).items():
            copies[folder / target] = Path(source)
    return commands, copies


def sync_copies(root, copies, write=False):
    """Only refresh declared copies. Never prune other files in a tool folder."""
    root = root.resolve()
    changed = 0
    for target, source in copies.items():
        original, local = root / source, root / target
        if not original.resolve().is_relative_to(root) or not original.is_file():
            raise ValueError(f'invalid copy source: {source}')
        if not local.resolve().is_relative_to(root) or local.is_symlink() or local.is_dir():
            raise ValueError(f'unsafe copy destination: {target}')
        if local.is_file() and local.read_bytes() == original.read_bytes():
            continue
        changed += 1
        print(f'{target} <- {source}')
        if write:
            local.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(original, local)
    if changed and not write:
        print('副本有差异。请确认源文件后运行 python3 tools.py sync --write。', file=sys.stderr)
        return 1
    print(f'已检查 {len(copies)} 个副本，更新 {changed} 个。')
    return 0


def main():
    commands, copies = load_catalog(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    listing = actions.add_parser('list', help='按名称、用途或路径查找')
    listing.add_argument('keyword', nargs='?', default='')
    run = actions.add_parser('run', help='启动工具，原样传递后续参数')
    run.add_argument('name', metavar='NAME')
    run.add_argument('arguments', nargs=argparse.REMAINDER)
    sync = actions.add_parser('sync', help='检查独立目录内置副本，默认只读')
    sync.add_argument('--write', action='store_true', help='从维护源更新有差异的副本')
    args = parser.parse_args()
    if args.action == 'sync':
        return sync_copies(ROOT, copies, args.write)
    if args.action == 'list':
        matches = 0
        for name, (script, description) in commands.items():
            category = CATEGORIES.get(script.parts[0], '')
            if args.keyword.casefold() in f'{category} {name} {description} {script}'.casefold():
                print(f'{name:20} {description}  [{script}]')
                matches += 1
        if not matches:
            parser.error(f'找不到匹配的工具 {args.keyword!r}')
        return 0
    if args.name not in commands:
        parser.error(f'未知工具 {args.name!r}，请运行 python3 tools.py list')
    script = ROOT / commands[args.name][0]
    # Preserve the caller's working directory, signals, interpreter and exit status.
    # A name alone always shows help, even when the original tool defaults to live capture.
    os.execv(sys.executable, [sys.executable, str(script), *(args.arguments or ['--help'])])


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        raise SystemExit(f'error: {error}')

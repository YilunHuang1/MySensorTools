"""Refresh just the generated chapters in the self-contained offline handbook."""
import argparse
from html import escape
import json
from pathlib import Path
import re


DOCS = Path(__file__).resolve().parent
PAGE = DOCS / 'TOOLS_GUIDE.html'
START = '<!-- BEGIN generated guide -->'
END = '<!-- END generated guide -->'
# A tool may be usable in two environments. Serial access always needs isolation.
LOCATIONS = {
    '本地电脑': 'local',
    '机器人在线': 'robot',
    '本地电脑或机器人在线': 'local robot',
    '机器人在线或隔离台架': 'robot bench',
    '隔离的 Linux 台架或机器人': 'bench',
    '连接模组的隔离台架或机器人': 'bench',
    '本地电脑发起，写入远端': 'remote',
}


def inline(text):
    """Only allow the guide's inline formatting and internal tool references."""
    text = escape(text)
    text = re.sub(r'\[`([\w-]+)`\]\(#[^)]*\)', r'<a href="#\1"><code>\1</code></a>', text)
    # Keep repository references readable when the HTML is copied on its own.
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1（`\2`）', text)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)


def blocks(markdown, places=()):
    """Keep line continuations intact, split independent shell commands only."""
    parts = re.split(r'^```(\w+)\n(.*?)\n```$', markdown, flags=re.M | re.S)
    html = []
    # On multi-mode tools keep each instruction with its own examples.
    mode_heads = {'**本地': 'local', '**机器人': 'robot', '**仅用于隔离台架': 'bench'}
    mode = None
    seen = set()
    for i in range(0, len(parts), 3):
        if i:
            language, code = parts[i - 2:i]
            if len(places) > 1 and mode not in places:
                raise ValueError(f'Missing location heading for {code}')
            seen.add(mode)
            attr = f' data-mode="{mode}"' if mode else ''
            lines = re.split(r'(?<!\\)\n', code) if language == 'bash' else [code]
            for line in lines:
                html.append(f'<pre data-lang="{escape(language)}"{attr}><code>{escape(line)}</code></pre>')
        for line in parts[i].splitlines():
            if not line.strip():
                continue
            if line.startswith('```'):
                raise ValueError(f'Unrecognized code fence: {line}')
            attr = ''
            if len(places) > 1:
                group = next((v for k, v in mode_heads.items() if line.startswith(k)), None)
                if group:
                    mode = group
                if group or line.startswith('只复制 '):
                    attr = f' data-mode="{mode}"'
            if line.startswith('### '):
                html.append(f'<h3>{inline(line[4:])}</h3>')
            elif line.startswith(('> ', '**仅用于隔离台架', '**会启动广播')):
                html.append(f'<p class="caution"{attr}>{inline(line.removeprefix("> "))}</p>')
            else:
                html.append(f'<p{attr}>{inline(line.removeprefix("- "))}</p>')
    if len(places) > 1 and seen != set(places):
        raise ValueError(f'Expected commands for {places}, found {seen}')
    return '\n'.join(html)


def chapter(name, title, sensor, body, entry):
    path, summary = entry
    match = re.fullmatch(
        r'\*\*([^*]+)\*\* · \[`([^`]+)`\]\(\.\./\2\) · \[回到索引\]\(#[^)]+\)\n\n'
        r'- \*\*功能与场景\*\*\s+([^\n]+)\n- \*\*输入\*\*\s+([^\n]+)\n'
        r'- \*\*输出\*\*\s+([^\n]+)\n\n(.+)', body, flags=re.S)
    if not match:
        raise ValueError(f'{name}: expected location, script, usage, input, output and examples')
    location, script, usage, inputs, outputs, examples = match.groups()
    if script != path or not re.search(rf'^python3 tools\.py run {re.escape(name)} ', examples, re.M):
        raise ValueError(f'{name}: check script path and example against tools.json')
    return f'''<article id="{name}" data-sensor="{escape(sensor)}" data-places="{LOCATIONS[location]}" data-summary="{escape(summary)}" hidden>
<header class="intro">
<div class="meta"><span>{escape(sensor)}</span> / <code>{name}</code></div>
<h1>{escape(title)}</h1>
<span class="location">{escape(location)}</span>
<p>{inline(usage)}</p>
</header>
<div class="body">
<h2><svg><use href="#terminal"/></svg>运行命令</h2>
{blocks(examples, LOCATIONS[location].split())}
<dl>
<dt><svg><use href="#input"/></svg>输入</dt><dd>{inline(inputs)}</dd>
<dt><svg><use href="#output"/></svg>输出</dt><dd>{inline(outputs)}</dd>
</dl>
<footer><svg><use href="#source"/></svg>入口脚本 <code>{escape(script)}</code></footer>
</div>
</article>'''


def generate():
    guide = (DOCS / 'TOOLS_GUIDE.md').read_text(encoding='utf-8')
    catalog = json.loads((DOCS.parent / 'tools.json').read_text(encoding='utf-8'))
    entries = {name: (folder['folder'] + '/' + cmd['script'], cmd['description'])
               for folder in catalog for name, cmd in folder['commands'].items()}
    articles = []
    sections = re.split('^## ', guide, flags=re.M)
    setup = next(s for s in sections if s.startswith('先选运行位置\n'))
    tips = [setup[setup.index('### '):]]
    for section in sections:
        if section.startswith('相关资料\n'):
            tips.append('### ' + section.split('[回到索引]')[0])
            continue
        chunks = re.split(r'^### (?=[a-z])', section, flags=re.M)
        if len(chunks) == 1:
            continue
        sensor, _, preface = chunks[0].strip().partition('\n')
        if preface:
            tips.append('### ' + sensor + '\n' + preface)
        for chunk in chunks[1:]:
            heading, body = chunk.strip().split('\n\n', 1)
            name, title = heading.split(' ', 1)
            if not re.fullmatch('[a-z][a-z0-9-]*', name) or name not in entries:
                raise ValueError(f'Unknown or duplicate tool: {name}')
            articles.append(chapter(name, title, sensor, body, entries.pop(name)))
    if entries:
        raise ValueError(f'Missing guide entries: {", ".join(entries)}')
    help_text = blocks('\n\n'.join(tips))
    return '\n'.join([f'<div id="instructions" hidden>\n{help_text}\n</div>', *articles])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the offline page is outdated')
    args = parser.parse_args()
    page = PAGE.read_text(encoding='utf-8')
    if page.count(START) != 1 or page.count(END) != 1 or page.index(START) > page.index(END):
        parser.error('Missing or ambiguous generated guide markers')
    result = '\n'.join([page.split(START)[0] + START, generate(), END + page.split(END)[1]])
    if result == page:
        print('Offline guide is up to date.')
    elif args.check:
        parser.error('Run python3 docs/build_guide.py to refresh docs/TOOLS_GUIDE.html')
    else:
        PAGE.write_text(result, encoding='utf-8')
        print(f'Updated {PAGE.name}')


if __name__ == '__main__':
    main()

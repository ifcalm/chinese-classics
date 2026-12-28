#!/usr/bin/env python3
"""三处一致性：base-data（源）↔ dist-content（构建产物）↔ 线上 R2。

1. 本地：按章节 ID 核对源路径、篇题和正文，并检查目录、引用和孤立产物。
2. 线上（--live N）：随机抽 N 部书各一篇，外加 manifest 与各门类 catalog，
   从线上取回与本地构建产物逐字节比对。只读，带节流。

用法:
    python3 scripts/audit/check-build.py              # 只做本地
    python3 scripts/audit/check-build.py --dist /tmp/review/dist-content
    python3 scripts/audit/check-build.py --live 150   # 加线上抽样
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baseline import BASE, BASELINE, FM, ROOT, book_files  # noqa: E402

SITE = 'https://www.chinese-classics.org/content/'
BATCH = re.compile(r'[0-9]+-[0-9]+')
# 与构建器的 JS trim()/\s 一致，保留原文其余控制字符及换行。
WHITESPACE = '\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff'


def source_fields(path):
    raw = path.read_bytes().decode('utf-8')
    match = FM.match(raw)
    if not match:
        return {}, raw
    fields = {}
    for line in match[1].split('\n'):
        key, sep, value = line.partition(':')
        if sep and re.fullmatch(r'[a-zA-Z_]+', key):
            value = value.lstrip(WHITESPACE)
            fields[key] = re.sub(r"""^["']|["']$""", '', value).strip(WHITESPACE)
    body = raw[match.end():].lstrip('\n').rstrip(WHITESPACE) + '\n'
    return fields, body


def chapter_id(bid, book_path, file_path):
    if book_path == file_path:
        return bid
    parts = file_path.relative_to(book_path).with_suffix('').parts
    dirs = parts[:-1]
    # 构建器只折叠分批目录的直系正文。
    if dirs and BATCH.fullmatch(dirs[-1]):
        dirs = dirs[:-1]
    return '/'.join((bid, *dirs, parts[-1]))


def chapter_nodes(nodes, parents=()):
    for node in nodes:
        if node['type'] == 'text':
            yield node, parents
        else:
            yield from chapter_nodes(node['children'], (*parents, node['title']))


def nodes_of_type(nodes, kind):
    for n in nodes:
        if n.get('type') == kind:
            yield n
        else:
            yield from nodes_of_type(n.get('children') or [], kind)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def local(dist, base):
    bad = []
    catalog = {}
    manifest = load(dist / 'manifest.json')
    for category in manifest['categories']:
        cat = category['id']
        books = list(nodes_of_type(load(dist / 'catalog' / (cat + '.json'))['tree'], 'book'))
        if category['bookCount'] != len(books):
            bad.append((cat, 'manifest 的书目计数有误'))
        for book in books:
            bid = book['id']
            if bid in catalog:
                bad.append((bid, '目录重复引用此书'))
            if bid.split('/')[0] != cat:
                bad.append((bid, '书目归入了其他门类'))
            catalog[bid] = book
    for bid in sorted(base.keys() ^ catalog.keys()):
        bad.append((bid, '书目基线与构建目录的收录范围不一致'))

    book_files_expected = set()
    text_files_expected = set()
    folder_titles = {}
    for bid, b in sorted(base.items()):
        expected = {}
        for f in book_files(b['path']):
            file_path = Path(f)
            if file_path.name == '_index.md':
                continue
            cid = chapter_id(bid, Path(b['path']), file_path)
            if cid in expected or 'text/' + cid + '.md' in text_files_expected:
                bad.append((cid, f'源文件折叠后 ID 冲突: {f}'))
            expected[cid] = file_path
            text_files_expected.add('text/' + cid + '.md')

        rel = 'book/' + bid + '.json'
        book_files_expected.add(rel)
        bj = dist / rel
        if not bj.is_file():
            bad.append((bid, '构建产物缺 book JSON'))
            continue
        book = load(bj)
        index = Path(BASE) / b['path']
        is_single_file = index.is_file()
        title_path = index if is_single_file else index / '_index.md'
        fields, _ = source_fields(title_path) if title_path.is_file() else ({}, '')
        title = fields.get('title') or (index.stem if is_single_file else index.name)
        if book['id'] != bid or book['title'] != title or catalog.get(bid, {}).get('title') != title:
            bad.append((bid, '源书题、书目节点或 book JSON 的 ID / 题名不一致'))
        leaves = list(chapter_nodes(book['nodes']))
        if catalog.get(bid, {}).get('chapterCount') != len(leaves):
            bad.append((bid, '书目中的篇数与章节树不一致'))
        for n, parents in leaves:
            cid = n['id']
            file_path = expected.pop(cid, None)
            if file_path is None:
                bad.append((cid, f'{bid} 的章节树引用了意外或重复章节'))
                continue
            source_parents = []
            if not is_single_file:
                parts = file_path.parent.relative_to(b['path']).parts
                if parts and BATCH.fullmatch(parts[-1]):
                    parts = parts[:-1]
                folder = index
                for part in parts:
                    folder /= part
                    if folder not in folder_titles:
                        title_path = folder / '_index.md'
                        fields, _ = source_fields(title_path) if title_path.is_file() else ({}, '')
                        folder_titles[folder] = fields.get('title') or part
                    source_parents.append(folder_titles[folder])
            if tuple(source_parents) != parents:
                bad.append((cid, f'章节所属的卷或分组不一致: {file_path}'))
            src = 'text/' + cid + '.md'
            if n['src'] != src:
                bad.append((cid, f'正文引用应为 {src}，实际为 {n["src"]}'))
                continue
            p = dist / src
            if not p.is_file():
                bad.append((cid, '找不到章节正文产物'))
                continue
            fields, body = source_fields(Path(BASE) / file_path)
            if n['title'] != (fields.get('title') or file_path.stem):
                bad.append((cid, f'篇题不一致: {file_path}'))
            if p.read_bytes() != body.encode('utf-8'):
                bad.append((cid, f'正文不一致: {file_path}'))
        for cid, file_path in expected.items():
            bad.append((cid, f'源文件未进入章节树: {file_path}'))

    for kind, suffix, expected in (('book', 'json', book_files_expected), ('text', 'md', text_files_expected)):
        for file_path in (dist / kind).rglob('*.' + suffix):
            rel = file_path.relative_to(dist).as_posix()
            if rel not in expected:
                bad.append((rel, '产物无对应源文件'))
    print('本地：%d 部 · %d 篇，目录引用、源路径、篇题和正文%s' % (
        len(base), len(text_files_expected), '逐 ID 一致 ✓' if not bad else '有 %d 处不一致 ✗' % len(bad)))
    for bid, msg in bad[:40]:
        print('  ✗ %s  %s' % (bid, msg))
    return bad


def fetch(rel):
    url = SITE + urllib.parse.quote(rel)
    r = subprocess.run(['curl', '-4', '-sS', '--compressed', '--max-time', '30', '-w', '\n%{http_code}',
                        '-H', 'User-Agent: chinese-classics-audit/1.0', url], capture_output=True)
    out = r.stdout
    i = out.rfind(b'\n')
    return out[i + 1:].decode() or '000', out[:i]


def live(dist, base, n):
    random.seed(20261111)
    targets = ['manifest.json'] + ['catalog/' + p.name for p in sorted((dist / 'catalog').glob('*.json'))]
    for bid in random.sample(sorted(base), min(n, len(base))):
        book_path = 'book/' + bid + '.json'
        leaves = list(nodes_of_type(load(dist / book_path)['nodes'], 'text'))
        targets.append(book_path)
        targets.append(random.choice(leaves)['src'])
    bad = []
    for i, rel in enumerate(targets):
        code, data = fetch(rel)
        want = (dist / rel).read_bytes()
        if code != '200':
            bad.append((rel, 'HTTP ' + code))
        elif data != want:
            bad.append((rel, '内容不同（线上 %d 字节 / 本地 %d 字节）' % (len(data), len(want))))
        if i % 25 == 0:
            print('  %d/%d' % (i, len(targets)), file=sys.stderr)
        time.sleep(0.15)
    print('线上：抽 %d 个文件，与本地构建产物%s' % (
        len(targets), '逐字节一致 ✓' if not bad else '有 %d 个不一致 ✗' % len(bad)))
    for rel, msg in bad[:40]:
        print('  ✗ %s  %s' % (rel, msg))
    return bad


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dist', type=Path, default=Path(ROOT) / 'dist-content')
    parser.add_argument('--live', type=int, metavar='N')
    args = parser.parse_args()
    if args.live is not None and args.live < 0:
        parser.error('--live N 需要非负整数')
    base = load(Path(BASELINE))['books']
    bad = local(args.dist, base)
    if not bad and args.live is not None:
        bad += live(args.dist, base, args.live)
    sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""核对《大般若经》和《元曲》。对照文件及版本见 docs/audit/pilot-2026-11-15.md。"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from baseline import BASE, is_hanzi, split_md

TEI = '{http://www.tei-c.org/ns/1.0}'
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
APPARATUS = {'head', 'juan', 'jhead', 'mulu', 'note', 'fw', 'gloss', 'rdg'}


def hanzi(text):
    return ''.join(char for char in text if is_hanzi(char))


def grams(text):
    return {text[i:i + 10] for i in range(len(text) - 9)}


def compare_bore(source):
    books = Path(BASE, 'buddha/jingzang/bore/da-bore')
    local = {}
    for path in sorted(books.rglob('bore-*.md')):
        raw = path.read_text(encoding='utf-8')
        volume = int(path.stem.rsplit('-', 1)[1])
        weight = re.search(r'^weight:\s*([0-9]+)$', raw, re.M)
        if volume in local or not weight or int(weight[1]) != volume:
            raise ValueError(f'卷号重复或与 weight 不一致: {path}')
        local[volume] = hanzi(split_md(raw)[1])
    if sorted(local) != list(range(1, 601)):
        raise ValueError('站内卷号未覆盖 1–600')

    volumes = defaultdict(list)
    verses = []
    markers = []
    for edition in ('T05', 'T06', 'T07'):
        path = source / f'{edition}n0220.xml'
        body = ET.parse(path).find('.//' + TEI + 'body')
        if body is None:
            raise ValueError(f'找不到经文主体: {path}')
        volume = None

        def walk(node):
            nonlocal volume
            tag = node.tag.rsplit('}', 1)[-1]
            if tag in APPARATUS:
                return ''
            if tag == 'milestone' and node.get('unit') == 'juan':
                volume = int(node.attrib['n'])
                markers.append(volume)
            parts = [node.text or '']
            if volume:
                volumes[volume].append(parts[0])
            for child in node:
                rendered = walk(child)
                tail = child.tail or ''
                parts.extend((rendered, tail))
                if volume:
                    volumes[volume].append(tail)
            if tag == 'lg':
                verses.append((volume, node.attrib[XML_ID], hanzi(''.join(parts))))
            return ''.join(parts)

        walk(body)
    if markers != list(range(1, 601)):
        raise ValueError('CBETA XML 经文卷标未按序覆盖 1–600')

    rows = []
    for volume, text in sorted(local.items()):
        witness = hanzi(''.join(volumes[volume]))
        local_grams, witness_grams = grams(text), grams(witness)
        shared = len(local_grams & witness_grams)
        if not local_grams or not witness_grams:
            raise ValueError(f'第 {volume} 卷缺少可比较的正文')
        rows.append({
            'volume': volume, 'localHanzi': len(text), 'sourceHanzi': len(witness),
            'localOverlap': shared / len(local_grams), 'sourceOverlap': shared / len(witness_grams),
            'equalHanzi': text == witness,
        })
    return {
        'volumes': rows,
        'verses': [
            {'volume': vol, 'sourceId': key, 'hanzi': len(text),
             'matchingTenGrams': len(grams(text) & grams(local[vol]))}
            for vol, key, text in verses
        ],
    }


def compare_yuan(path):
    raw = json.loads(path.read_text(encoding='utf-8'))
    source = Counter()
    for item in raw:
        body = ''.join(item['paragraphs'])
        if body.strip():
            title = item['title'].replace('・', '·')
            source[item['author'], title, hanzi(body)] += 1
    local = Counter()
    authors = set()
    for folder in sorted(Path(BASE, 'literature/yuan-qu').iterdir()):
        if not folder.is_dir():
            continue
        author, _ = split_md((folder / '_index.md').read_text(encoding='utf-8'))
        authors.add(author)
        for path in sorted(folder.glob('[0-9]*.md')):
            title, body = split_md(path.read_text(encoding='utf-8'))
            local[author, title, hanzi(body)] += 1
    return {
        'localGroups': len(authors),
        'sourceGroups': len({item['author'] for item in raw}),
        'sourceEntries': len(raw),
        'sourceBlankEntries': len(raw) - source.total(),
        'localEntries': local.total(),
        'matchedTitleAndHanzi': (local & source).total(),
        'localOnly': [(*key, count) for key, count in sorted((local - source).items())],
        'sourceOnlyNonblank': [(*key, count) for key, count in sorted((source - local).items())],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='存有指定版本的三册 CBETA XML 和 yuanqu.json 的目录')
    args = parser.parse_args()
    report = {'bore': compare_bore(args.source), 'yuan': compare_yuan(args.source / 'yuanqu.json')}
    print(json.dumps(report, ensure_ascii=False, indent=2))

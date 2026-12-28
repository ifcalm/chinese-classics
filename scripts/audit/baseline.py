#!/usr/bin/env python3
"""全站汉字流基线：逐书冻结「正文汉字流 / 篇题与结构 / 原始字节」三枚指纹。

check-integrity.py 只锁《三命通会》十二卷；其余十一万篇此前没有任何冻结基线，
复核期间若有误改无从发现。本脚本把同一判据推到全站，以书为单位。

三枚指纹各管一件事：
  hanzi   正文汉字流（剥标点、空白、标记后只剩汉字）。断句、改标点不动它；
          它变即「改了字 / 增删了内容」，必须是有据的校勘决定。
  titles  每个文件的相对路径与 frontmatter title。它变即篇题、卷题或文件结构变了
          （零改字校验对 frontmatter 无感，见 verification-blindspots #8）。
  raw     原始字节。任何改动都会动它，仅作「这本书被碰过」的提示，不算错误。

用法:
    python3 scripts/audit/baseline.py            # 对照基线检查；hanzi/titles 变动则非零退出
    python3 scripts/audit/baseline.py --build    # 重建基线（书目取自 dist-content/catalog，须先 npm run content:build）
    python3 scripts/audit/baseline.py --json     # 检查并把差异以 JSON 打到 stdout

检查模式只依赖 base-data 与基线文件，不需要 dist-content，可直接进 CI。
"""
import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(ROOT, 'base-data')
CATALOG = os.path.join(ROOT, 'dist-content', 'catalog')
BASELINE = os.path.join(ROOT, 'scripts', 'audit', 'hanzi-baseline.json')

FM = re.compile(r'\A---\n(.*?)\n---\n?', re.S)
TITLE = re.compile(r'^title:\s*(.*)$', re.M)


def is_hanzi(c):
    """CJK 表意字（含扩展区、兼容区）与「〇」。标点、假名、拉丁、占位符都不算。"""
    o = ord(c)
    return (0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF or 0x20000 <= o <= 0x3FFFF
            or 0xF900 <= o <= 0xFAFF or o == 0x3007)


def split_md(raw):
    """返回 (title, body)。与 build-content.mjs 的 parseMd 同一切法。"""
    m = FM.match(raw)
    if not m:
        return '', raw
    t = TITLE.search(m.group(1))
    title = t.group(1).strip() if t else ''
    if len(title) >= 2 and title[0] == title[-1] and title[0] in '"\'':
        title = title[1:-1]
    return title, raw[m.end():]


def book_files(rel):
    """一部书名下的全部 .md（相对 base-data，已排序）。rel 是目录或单文件。"""
    p = os.path.join(BASE, rel)
    if os.path.isfile(p):
        return [rel]
    out = []
    for d, _, fs in os.walk(p):
        for f in fs:
            if f.endswith('.md'):
                out.append(os.path.relpath(os.path.join(d, f), BASE))
    return sorted(out)


def fingerprint(rel):
    h_hanzi, h_titles, h_raw = hashlib.sha256(), hashlib.sha256(), hashlib.sha256()
    n_files = n_hanzi = n_empty = 0
    for f in book_files(rel):
        with open(os.path.join(BASE, f), 'rb') as fh:
            data = fh.read()
        h_raw.update(f.encode() + b'\0' + data)
        title, body = split_md(data.decode('utf-8'))
        h_titles.update(('%s\t%s\n' % (f, title)).encode())
        if os.path.basename(f) == '_index.md':
            continue  # 书/卷的索引页：只有元数据，构建时不取其正文
        hz = ''.join(c for c in body if is_hanzi(c))
        h_hanzi.update(hz.encode())
        n_files += 1
        n_hanzi += len(hz)
        if not hz:
            n_empty += 1
    return {
        'files': n_files, 'hanzi': n_hanzi, 'emptyFiles': n_empty,
        'hanziHash': h_hanzi.hexdigest()[:32],
        'titlesHash': h_titles.hexdigest()[:32],
        'rawHash': h_raw.hexdigest()[:32],
    }


def catalog_books():
    """书目以 catalog 的 type=='book' 节点为准（verification-blindspots #4）。"""
    files = sorted(glob.glob(os.path.join(CATALOG, '*.json')))
    if not files:
        sys.exit('找不到 dist-content/catalog/*.json —— 先跑 npm run content:build')
    books = []

    def walk(nodes):
        for n in nodes:
            if n.get('type') == 'book':
                bid = n['id']
                if os.path.isdir(os.path.join(BASE, bid)):
                    books.append((bid, bid))
                elif os.path.isfile(os.path.join(BASE, bid + '.md')):
                    books.append((bid, bid + '.md'))
                else:
                    sys.exit('catalog 里的书在 base-data 找不到: ' + bid)
            else:
                walk(n.get('children') or [])

    for f in files:
        with open(f, encoding='utf-8') as fh:
            walk(json.load(fh)['tree'])
    return books


def orphans(paths):
    """base-data 下不属于任何一部书的正文文件（_index.md 是门类/分组索引，不算）。"""
    owned = set()
    for rel in paths:
        owned.update(book_files(rel))
    out = []
    for d, _, fs in os.walk(BASE):
        for f in fs:
            if f.endswith('.md') and f != '_index.md':
                r = os.path.relpath(os.path.join(d, f), BASE)
                if r not in owned:
                    out.append(r)
    return sorted(out)


def build():
    books = catalog_books()
    out = {'schemaVersion': 1, 'books': {}}
    for i, (bid, rel) in enumerate(books):
        fp = fingerprint(rel)
        fp['path'] = rel
        out['books'][bid] = fp
        if i % 100 == 0:
            print('  %d/%d' % (i, len(books)), file=sys.stderr)
    orph = orphans([b['path'] for b in out['books'].values()])
    if orph:
        sys.exit('有 %d 个正文文件不属于任何书（前五个）: %s' % (len(orph), orph[:5]))
    out['totals'] = {
        'books': len(out['books']),
        'files': sum(b['files'] for b in out['books'].values()),
        'hanzi': sum(b['hanzi'] for b in out['books'].values()),
    }
    with open(BASELINE, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write('\n')
    print('基线已写入 %s：%d 部 · %d 篇 · %d 汉字' % (
        os.path.relpath(BASELINE, ROOT), out['totals']['books'], out['totals']['files'], out['totals']['hanzi']))


def check(as_json):
    with open(BASELINE, encoding='utf-8') as fh:
        base = json.load(fh)['books']
    diffs = {'hanzi': [], 'titles': [], 'raw': [], 'missing': [], 'orphans': []}
    for bid, b in base.items():
        if not os.path.exists(os.path.join(BASE, b['path'])):
            diffs['missing'].append(bid)
            continue
        now = fingerprint(b['path'])
        if now['hanziHash'] != b['hanziHash']:
            diffs['hanzi'].append({'id': bid, 'was': b['hanzi'], 'now': now['hanzi'],
                                   'filesWas': b['files'], 'filesNow': now['files']})
        elif now['titlesHash'] != b['titlesHash']:
            diffs['titles'].append({'id': bid, 'filesWas': b['files'], 'filesNow': now['files']})
        elif now['rawHash'] != b['rawHash']:
            diffs['raw'].append(bid)
    diffs['orphans'] = orphans([b['path'] for b in base.values()])
    hard = diffs['hanzi'] or diffs['titles'] or diffs['missing'] or diffs['orphans']
    if as_json:
        print(json.dumps(diffs, ensure_ascii=False, indent=1))
        return 1 if hard else 0
    for d in diffs['hanzi']:
        print('✗ 汉字流变动  %s  %d → %d 字（%+d），%d → %d 篇' % (
            d['id'], d['was'], d['now'], d['now'] - d['was'], d['filesWas'], d['filesNow']))
    for d in diffs['titles']:
        print('✗ 篇题/结构变动  %s  %d → %d 篇' % (d['id'], d['filesWas'], d['filesNow']))
    for bid in diffs['missing']:
        print('✗ 基线里的书不见了  ' + bid)
    for r in diffs['orphans'][:20]:
        print('✗ 基线外的正文文件（新书未入基线？）  ' + r)
    if len(diffs['orphans']) > 20:
        print('  …另有 %d 个' % (len(diffs['orphans']) - 20))
    if diffs['raw']:
        print('· 仅标点/格式变动（汉字流与篇题未变）%d 部: %s%s' % (
            len(diffs['raw']), '、'.join(diffs['raw'][:8]), ' …' if len(diffs['raw']) > 8 else ''))
    if hard:
        print('\n以上变动若是有据的校勘或新收录：记入 docs/collation-log.md 后跑 --build 重建基线。')
        return 1
    print('✓ 全站基线一致：%d 部' % len(base))
    return 0


if __name__ == '__main__':
    if '--build' in sys.argv:
        build()
    else:
        sys.exit(check('--json' in sys.argv))

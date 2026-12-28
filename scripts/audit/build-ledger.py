#!/usr/bin/env python3
"""逐书复核台账：891 部一书一行，汇总「底本 / 收录批次 / 校验等级 / 已知挂账 / 风险层」。

机器能得的字段全部由本脚本推出；推不出的留 null，不猜。人工结论写在
docs/audit/annotations.json（按书 id 覆盖同名字段），重跑时并入，不会被冲掉。

输入：dist-content/catalog（书目）、scripts/audit/hanzi-baseline.json（规模）、
      base-data（占位符计数）、scripts/**（管线归属）、docs/known-issues.md、
      docs/source-risk-audit.md、docs/audit/annotations.json
输出：docs/audit/ledger.json（全量）、docs/audit/ledger-summary.md（汇总，机器生成勿手改）

用法:  python3 scripts/audit/build-ledger.py
"""
import collections
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baseline import BASE, BASELINE, CATALOG, ROOT, book_files  # noqa: E402

OUT_DIR = os.path.join(ROOT, 'docs', 'audit')
ANNOT = os.path.join(OUT_DIR, 'annotations.json')

CATEGORY_ORDER = ['confucius', 'mengxue', 'butterfly', 'history', 'masters', 'biji', 'xiaoshuo',
                  'mythology', 'medicine', 'shushu', 'keji', 'yishu', 'xiaoxue', 'literature',
                  'taoism', 'buddha']

# 根目录下「解析脚本 ↔ 校验脚本」成对的管线；子目录管线只要目录里有 *verify* 即算带校验器
ROOT_VERIFIED = {'parse-zhaji.py', 'parse-shushu-dzg.py', 'check-integrity.py'}
# 通用工具，提到书名不代表它是这本书的收录管线
NOT_PIPELINE = {'build-content.mjs', 'gen-readme.mjs', 'gen-sitemap.mjs', 'upload-r2-s3.mjs',
                'sync-quotes-d1.mjs', 'verify-zhaji.py', 'verify-shushu-dzg.py'}

# 管线只读一种底本的，可据管线定底本（依据记作 pipeline，仍须在复核该书时确认）
PIPELINE_SOURCE = {
    'keji': '维基文库', 'xiaoxue': '维基文库', 'yishu': '维基文库', 'huangji': '维基文库',
    'shibu': '维基文库', 'zhuzi': '维基文库', 'ouyang': '维基文库', 'wenxuan': '维基文库',
    'yuefu': '维基文库', 'quanzhen': '维基文库·正统道藏整理本',
    'songci': 'chinese-poetry·全宋词', 'songji': 'chinese-poetry·全宋诗', 'tangji': 'chinese-poetry·全唐诗',
    'parse-cbeta.mjs': 'CBETA（大正藏）', 'parse-zhaji.py': '殆知阁', 'parse-shushu-dzg.py': '殆知阁',
}

# 扫描探针里算「待处理线索」的；同目录重名、引号、□、数字、半角标点、卷次重号只作参考，不计
ACTIONABLE = ['empty-body', 'title-bad', 'title-long', 'file-dup', 'seq-gap', 'render-junk', 'markup',
              'heading-mark', 'url', 'noteref', 'bracket', 'no-punct', 'fffd', 'kt', 'kana', 'geta', 'pua',
              'radical', 'component', 'ctrl', 'latin', 'mixed-variant', 'overconv', 'twterm', 'modern', 'siku']

KANA = re.compile(r'[ぁ-んァ-ヶ]')


def load_catalog():
    books = []
    names = {}
    with open(os.path.join(ROOT, 'dist-content', 'manifest.json'), encoding='utf-8') as fh:
        for c in json.load(fh)['categories']:
            names[c['id']] = c['name']

    def walk(nodes, trail):
        for n in nodes:
            if n.get('type') == 'book':
                books.append((n, trail))
            else:
                walk(n.get('children') or [], trail + [n.get('title')])

    for f in sorted(glob.glob(os.path.join(CATALOG, '*.json'))):
        with open(f, encoding='utf-8') as fh:
            walk(json.load(fh)['tree'], [])
    return books, names


def load_scripts():
    """{相对路径: 文本}，只取解析/校验脚本，不含底本缓存与本目录。"""
    out = {}
    for p in glob.glob(os.path.join(ROOT, 'scripts', '**', '*'), recursive=True):
        rel = os.path.relpath(p, os.path.join(ROOT, 'scripts'))
        if not os.path.isfile(p) or not p.endswith(('.py', '.mjs')):
            continue
        if rel.split(os.sep)[0] in ('dzg', 'cbeta', 'audit') or os.path.basename(p) in NOT_PIPELINE:
            continue
        with open(p, encoding='utf-8', errors='ignore') as fh:
            out[rel] = fh.read()
    return out


def pipeline_of(slug, scripts):
    """返回 (管线列表, 是否带仓内校验器)。按 slug 精确成词匹配，避免短 slug 误中。"""
    pat = re.compile(r'(?<![a-z0-9-])' + re.escape(slug) + r'(?![a-z0-9-])')
    hits = sorted({(os.path.dirname(rel) or rel) for rel, text in scripts.items() if pat.search(text)})
    verified = False
    for h in hits:
        if h in ROOT_VERIFIED:
            verified = True
        elif not h.endswith(('.py', '.mjs')):
            d = os.path.join(ROOT, 'scripts', h)
            if any('verify' in f for f in os.listdir(d)):
                verified = True
    return hits, verified


def infer_source(summary, cat, created, pipes):
    """(底本, 依据)。依据：summary=提要自述；pipeline=据收录管线所读的源推定；
    batch=按收录批次推定；None=不详。后两种都待复核该书时确认。"""
    s = summary or ''
    if 'CBETA' in s or '大正藏' in s:
        return 'CBETA（大正藏）', 'summary'
    if '殆知阁' in s:
        return '殆知阁', 'summary'
    if '维基文库' in s:
        if '道藏' in s:
            return '维基文库·正统道藏整理本', 'summary'
        if '四库' in s:
            return '维基文库·四库全书本', 'summary'
        return '维基文库', 'summary'
    for k in ('全唐诗', '全宋诗', '全宋词'):
        if '《%s》辑录' % k in s:
            return 'chinese-poetry·' + k, 'summary'
    if 'chinese-poetry' in s:
        return 'chinese-poetry', 'summary'
    cands = {PIPELINE_SOURCE[p] for p in pipes if p in PIPELINE_SOURCE}
    if len(cands) == 1:
        return cands.pop(), 'pipeline'
    day = created[:10]
    if cat == 'medicine' and day == '2026-07-01':
        return '殆知阁', 'batch'          # 医家批量收录法：殆知阁医藏
    if cat == 'mengxue' and day == '2026-06-30':
        return 'chinese-poetry', 'batch'  # 蒙学全套
    if cat == 'xiaoshuo' and day in ('2026-07-17', '2026-07-18'):
        return '维基文库', 'batch'        # 维基小说 wikitext 批
    return None, None


def scan_placeholders(rel):
    fffd = kt = kana = 0
    for f in book_files(rel):
        if os.path.basename(f) == '_index.md':
            continue
        with open(os.path.join(BASE, f), encoding='utf-8') as fh:
            t = fh.read()
        fffd += t.count('�')
        kt += t.count('KT')
        kana += len(KANA.findall(t))
    return {k: v for k, v in (('fffd', fffd), ('kt', kt), ('kana', kana)) if v}


def known_issue_sections():
    """[(节号, 标题行集合, 全文)]，按 `## N.` 切。"""
    with open(os.path.join(ROOT, 'docs', 'known-issues.md'), encoding='utf-8') as fh:
        text = fh.read()
    out = []
    parts = re.split(r'^(?=## )', text, flags=re.M)
    for p in parts:
        m = re.match(r'## (\d+[a-z]?)\.', p)
        if not m:
            continue
        heads = '\n'.join(l for l in p.split('\n') if l.startswith('#'))
        out.append((m.group(1), heads, p))
    return out


def era_of(created):
    d = created[:10]
    if d <= '2026-06-29':
        return 'legacy'   # 首批导入（原 Hugo 站数据），无脚本、无底本记录
    if d < '2026-07-26':
        return 'early'    # 零改字校验法确立之前：靠汉字总数守恒把关
    return 'late'         # 零改字校验法确立之后


def tier_of(row):
    """初始风险层，纯按可机判的证据定；复核中据实调整（写进 annotations.json）。"""
    f = set(row['flags'])
    if row['source'] == 'CBETA（大正藏）' and not f & {'空正文', '占位符'}:
        return 'C'
    if row['verify'] == 'verified' and row['source'] and not f & {
            '殆知阁', '机器繁化', '四库本', '底本风险清单', '空正文', '占位符', '非全本', '点校本注码', '不可见字符'}:
        return 'B'
    return 'A'


def main():
    books, cat_names = load_catalog()
    with open(BASELINE, encoding='utf-8') as fh:
        base = json.load(fh)['books']
    if set(base) != {n['id'] for n, _ in books}:
        sys.exit('基线与 catalog 的书目不一致 —— 先跑 scripts/audit/baseline.py --build')
    scripts = load_scripts()
    sections = known_issue_sections()
    with open(os.path.join(ROOT, 'docs', 'source-risk-audit.md'), encoding='utf-8') as fh:
        risk_rows = [l for l in fh.read().split('\n') if l.startswith('|')]
    annot = {}
    if os.path.exists(ANNOT):
        with open(ANNOT, encoding='utf-8') as fh:
            annot = json.load(fh)
    scan = {}
    sp = os.path.join(OUT_DIR, 'scan.json')
    if os.path.exists(sp):
        with open(sp, encoding='utf-8') as fh:
            scan = json.load(fh)['books']
    unknown_annot = set(annot) - set(base) - {'_readme'}
    if unknown_annot:
        sys.exit('annotations.json 里有台账不认识的书 id: %s' % sorted(unknown_annot))

    rows = []
    for i, (n, trail) in enumerate(books):
        bid, title, summary = n['id'], n['title'], n.get('summary', '')
        cat, slug = bid.split('/')[0], bid.split('/')[-1]
        b = base[bid]
        pipes, verified = pipeline_of(slug, scripts)
        era = era_of(n['createdAt'])
        if era == 'legacy':
            # 首批导入的书被后来的脚本提到，只是事后修补或拿来作参照，不是它的收录管线
            pipes, verified = [], False
        source, basis = infer_source(summary, cat, n['createdAt'], pipes)
        if annot.get(bid, {}).get('source'):
            source, basis = annot[bid]['source'], annot[bid].get('sourceBasis', 'log')
        ph = scan_placeholders(b['path'])
        hits = {k: v for k, v in scan.get(bid, {}).get('counts', {}).items() if k in ACTIONABLE}
        if hits.get('pua'):
            ph['pua'] = hits['pua']
        if hits.get('geta'):
            ph['geta'] = hits['geta']
        quoted = '《%s》' % title
        issues = [num for num, heads, body in sections
                  if quoted in body or (len(title) >= 2 and re.search(r'(?m)^#+ .*' + re.escape(title), heads))]
        in_risk = any(('| %s |' % title) in r or quoted in r for r in risk_rows)

        flags = []
        if source == '殆知阁':
            flags.append('殆知阁')
        if source == '维基文库·正统道藏整理本':
            flags.append('机器繁化')
        if re.search(r'四库(全书)?本', summary) or '四库' in (source or ''):
            flags.append('四库本')
        if '简体' in summary:
            flags.append('简体录文')
        if '辑录' in summary and (source or '').startswith('chinese-poetry'):
            flags.append('辑录')
        if in_risk:
            flags.append('底本风险清单')
        if ph:
            flags.append('占位符')
        if b['emptyFiles']:
            flags.append('空正文')
        if hits.get('noteref', 0) >= 20:
            flags.append('点校本注码')
        if hits.get('ctrl'):
            flags.append('不可见字符')

        row = {
            'id': bid, 'title': title, 'category': cat, 'group': trail, 'path': b['path'],
            'author': n.get('author'), 'dynasty': n.get('dynasty'), 'variant': n.get('variant'),
            'files': b['files'], 'hanzi': b['hanzi'],
            'createdAt': n['createdAt'][:10], 'updatedAt': n['updatedAt'][:10], 'era': era,
            'source': source, 'sourceBasis': basis,
            'pipeline': pipes,
            'verify': 'verified' if verified else ('scripted' if pipes else 'none'),
            'secondWitness': None,   # 第二证人：复核时填
            'scope': None,           # 全本 / 非全本 / 辑录 / 传世残本：阶段 2 填
            'knownIssues': issues, 'placeholders': ph, 'scanHits': hits, 'flags': flags,
            'auditStatus': 'pending', 'notes': None,
        }
        if '辑录' in flags:
            row['scope'] = '辑录'
        row.update({k: v for k, v in annot.get(bid, {}).items()})
        if row.get('scope') == '非全本' and '非全本' not in row['flags']:
            row['flags'].append('非全本')
        row['tier'] = annot.get(bid, {}).get('tier') or tier_of(row)
        rows.append(row)
        if i % 100 == 0:
            print('  %d/%d' % (i, len(books)), file=sys.stderr)

    rows.sort(key=lambda r: (CATEGORY_ORDER.index(r['category']), r['id']))
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, 'ledger.json'), 'w', encoding='utf-8') as fh:
        json.dump({'schemaVersion': 1, 'books': rows}, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    write_summary(rows, cat_names)
    print('台账已写入 docs/audit/ledger.json：%d 部' % len(rows))


def write_summary(rows, cat_names):
    L = []
    w = L.append
    tot_h = sum(r['hanzi'] for r in rows)

    def table(title, key, order=None, label=None):
        w('\n## %s\n' % title)
        w('| %s | 部 | 篇 | 汉字 | 字数占比 |' % (label or ''))
        w('|---|---:|---:|---:|---:|')
        g = collections.defaultdict(list)
        for r in rows:
            g[key(r)].append(r)
        keys = order or sorted(g, key=lambda k: -sum(r['hanzi'] for r in g[k]))
        for k in keys:
            rs = g.get(k, [])
            h = sum(r['hanzi'] for r in rs)
            w('| %s | %d | %s | %s | %.1f%% |' % (k, len(rs), format(sum(r['files'] for r in rs), ','),
                                                 format(h, ','), 100 * h / tot_h))

    w('# 复核台账汇总\n')
    w('> 由 `scripts/audit/build-ledger.py` 生成，勿手改。全量数据在 [ledger.json](ledger.json)，'
      '人工结论写 [annotations.json](annotations.json)。\n')
    w('全站 **%d 部 · %s 篇 · %s 汉字**（正文汉字流，不含标点与篇题）。' % (
        len(rows), format(sum(r['files'] for r in rows), ','), format(tot_h, ',')))

    w('\n## 风险层 × 门类\n')
    w('| 门类 | 部 | 汉字 | A 层 | B 层 | C 层 | 已复核 |')
    w('|---|---:|---:|---:|---:|---:|---:|')
    for c in CATEGORY_ORDER:
        rs = [r for r in rows if r['category'] == c]
        t = collections.Counter(r['tier'] for r in rs)
        w('| %s | %d | %s | %d | %d | %d | %d |' % (
            cat_names.get(c, c), len(rs), format(sum(r['hanzi'] for r in rs), ','),
            t['A'], t['B'], t['C'], sum(r['auditStatus'] == 'done' for r in rs)))
    t = collections.Counter(r['tier'] for r in rows)
    w('| **合计** | **%d** | **%s** | **%d** | **%d** | **%d** | **%d** |' % (
        len(rows), format(tot_h, ','), t['A'], t['B'], t['C'], sum(r['auditStatus'] == 'done' for r in rows)))
    w('\n- **A 层**：底本不详、殆知阁、机器繁化的道藏本、四库本、列入底本风险清单、无仓内校验器、'
      '或带占位符 / 空正文 / 非全本标记。全量补验。')
    w('- **B 层**：底本明确、管线带可复跑的零改字校验器、无上述标记。抽样对第二证人。')
    w('- **C 层**：CBETA 大正藏来源且无占位符。只抽读（解析脚本在仓内，但当时的校验器没有留下）。')
    w('\n分层只决定人工对校的力度；阶段 1 的全量机器扫描三层都跑。')

    table('底本来源', lambda r: r['source'] or '不详', label='底本')
    n_batch = sum(r['sourceBasis'] == 'batch' for r in rows)
    n_pipe = sum(r['sourceBasis'] == 'pipeline' for r in rows)
    w('\n底本依据：提要自述 %d 部；据收录管线推定 %d 部（`sourceBasis: pipeline`）；按收录批次推定 %d 部'
      '（`batch`）。后两种须在复核该书时确认。' % (
          sum(r['sourceBasis'] == 'summary' for r in rows), n_pipe, n_batch))
    w('另有 %d 部据校勘日志与收录记录所载（`log`），非本轮查实。' % sum(r['sourceBasis'] == 'log' for r in rows))
    table('校验等级', lambda r: r['verify'], order=['verified', 'scripted', 'none'], label='等级')
    w('\n- `verified`：收录管线在仓内，且带可复跑的零改字校验脚本。')
    w('- `scripted`：解析脚本在仓内，但没有配套校验器（当时的校验若做过，也已不可复跑）。')
    w('- `none`：仓内找不到这本书的任何脚本。')
    table('收录时期', lambda r: r['era'], order=['legacy', 'early', 'late'], label='时期')
    w('\n- `legacy`：2026-06-28/29 首批导入的原 Hugo 站数据。')
    w('- `early`：2026-06-30 至 07-25，零改字校验法确立之前。')
    w('- `late`：2026-07-26 起。')

    w('\n## 标记\n')
    w('| 标记 | 部 |')
    w('|---|---:|')
    fc = collections.Counter(f for r in rows for f in r['flags'])
    for k, v in fc.most_common():
        w('| %s | %d |' % (k, v))
    ph = collections.Counter()
    for r in rows:
        ph.update(r['placeholders'])
    w('\n占位符合计：`�` %d 处、`KT` %d 处、假名 %d 处、私用区字符 %d 处、`〓` %d 处。' % (
        ph['fffd'], ph['kt'], ph['kana'], ph['pua'], ph['geta']))
    n_clean = sum(1 for r in rows if not r['scanHits'])
    w('\n全量扫描（[scan-summary.md](scan-summary.md)）里没有任何待处理线索的书：%d 部；有线索的 %d 部。' % (
        n_clean, len(rows) - n_clean))
    empty = [r for r in rows if '空正文' in r['flags']]
    if empty:
        w('\n空正文：' + '、'.join('《%s》' % r['title'] for r in empty) + '。')

    w('\n## 字段缺口\n')
    w('| 字段 | 已有 | 缺 |')
    w('|---|---:|---:|')
    for k, name in (('source', '底本'), ('author', '作者'), ('dynasty', '朝代'),
                    ('secondWitness', '第二证人'), ('scope', '收录范围')):
        have = sum(bool(r.get(k)) for r in rows)
        w('| %s | %d | %d |' % (name, have, len(rows) - have))

    w('\n## A 层里字数最多的三十部\n')
    w('| 书 | 门类 | 汉字 | 底本 | 校验 | 时期 | 标记 |')
    w('|---|---|---:|---|---|---|---|')
    for r in sorted((r for r in rows if r['tier'] == 'A'), key=lambda r: -r['hanzi'])[:30]:
        w('| %s | %s | %s | %s | %s | %s | %s |' % (
            r['title'], cat_names.get(r['category'], r['category']), format(r['hanzi'], ','),
            r['source'] or '不详', r['verify'], r['era'], '、'.join(r['flags']) or '—'))

    with open(os.path.join(OUT_DIR, 'ledger-summary.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()

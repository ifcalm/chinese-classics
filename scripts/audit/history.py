"""史部专项复扫。python3 -B scripts/audit/history.py /tmp/history-new
只写新建输出目录下的 scan.json 与 inventory.md，不覆盖既有报告。"""
import bisect
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

import baseline
import scan

ROOT = Path(baseline.ROOT)
BASE = ROOT / 'base-data' / 'history'
BATCH = re.compile(r'(\d+)-(\d+)')
VOL = scan.RE_SEQ[0][1]
HAN = re.compile('[^〇㐀-䶿一-鿿豈-﫿\U00020000-\U0003ffff]')
EXTRA = {
    'missing-table': (r'(?i)\[not included\]?|（(?:以下)?表略）|（見?書[0-9－-]+頁有表）', '缺表标记'),
    'code': (r'(?<![A-Za-z0-9])[23][0-9a-fA-F]{4}(?![A-Za-z0-9])', '疑似码位'),
    'inline-edit': (r'\*\([^*\n]{1,12}\)\*\*\[[^*\n]{1,12}\]\*', '行内校改'),
    'toc': (r'(?m)^\d+(?:\.\d+)*\t[^\t\n]{1,45}$', '疑似目录行'),
    'english': (r'[a-zA-Z]{3,}(?: [a-zA-ZüÜ]{2,})+', '英文词组'),
    'pipe': (r'(?m)^\|[^\n]*\|', '竖线表格行'),
    'tabs': (r'(?m)^[^\n\t]*(?:\t[^\n\t]*){2,}$', '多制表符行'),
    'blank': (r'\n{4,}', '连续三空行'),
    'punct': (r'([，。；：、])\1+', '重复标点'),
    'explicit-gap': (r'（缺[。]?）|【\?】|\[缺字\]', '显式缺字'),
    'page': (r'上一[頁页]|下一[頁页]|返回目[录錄]|[编編][辑輯]本段|外部[链鏈]接', '网页导航'),
}
EXTRA_RX = {k: re.compile(v[0]) for k, v in EXTRA.items()}
CHAR = {'fffd': re.compile('�'), 'pua': scan.RE_PUA, 'ctrl': scan.RE_CTRL,
        'geta': re.compile('〓'), 'kana': scan.RE_KANA, 'square': re.compile('□'),
        'radical': scan.RE_RADICAL}
MARK = {'heading-mark': scan.RE_HEADMARK, 'noteref': scan.RE_NOTEREF,
        'halfwidth': scan.RE_HALF, 'url': scan.RE_URL, 'twterm': scan.RE_TWTERM,
        'markup': scan.RE_MARKUP, 'latin': scan.RE_LATIN, **EXTRA_RX}
LABELS = {k: name for k, name, _ in scan.CHECKS}
LABELS.update({k: v[1] for k, v in EXTRA.items()})
LABELS.update({'bare': '仅重复篇题', 'short': '短篇', 'repeat': '长段重现',
               'vol-title': '卷号重复出现', 'style': '旧式卷题', 'tail': '疑似断尾',
               'meta': '元数据缺项', 'structure': '结构需查', 'first-volume': '卷首卷号不符'})
def intervals(nums):
    ranges = []
    for n in sorted(set(nums)):
        if not ranges or n != ranges[-1][1] + 1:
            ranges.append([n, n])
        else:
            ranges[-1][1] = n
    return '、'.join(str(a) if a == b else f'{a}–{b}' for a, b in ranges)


def overlap(files):
    """同书内抽样连续 26 汉字，捕捉小异文和重排后的重复。"""
    postings = collections.defaultdict(list)
    shared = collections.Counter()
    lengths = {}
    rows = []
    for file, hz in files.items():
        if len(hz) < 200:
            continue
        counts = collections.Counter(
            m[1] for m in re.finditer('(?=([之以而其於于有為为不年者一帝].{25}))', hz))
        total = sum(counts.values())
        dup = total - len(counts)
        if dup >= 12 and dup / total >= 0.07:
            rows.append([file, file, dup, total])
        lengths[file] = len(counts)
        for sample in counts:
            for prior in postings[sample]:
                shared[prior, file] += 1
            postings[sample].append(file)
    for (a, b), count in shared.items():
        den = min(lengths[a], lengths[b])
        if count >= 12 and count / den >= 0.07:
            rows.append([a, b, count, den])
    return rows


def inspect_book(folder, previous, oldscan, ctx, entries):
    bid = 'history/' + folder.name
    fp = baseline.fingerprint(bid)
    hits, stats = scan.scan_book(bid, bid, ctx)
    by_file = {}
    weights = {}
    titles = {}
    bodies, paras, texts = {}, {}, {}
    units, other = [], []
    index_count = 0
    book = {}
    for path in sorted(folder.rglob('*.md')):
        file = path.relative_to(BASE).as_posix()
        raw = path.read_text(encoding='utf-8')
        title, body = baseline.split_md(raw)
        fm = baseline.FM.match(raw)
        fields = dict(re.findall(r'^([A-Za-z_]+):[ \t]*(.*?)$', fm[1], re.M)) if fm else {}
        start = len(raw)-len(body)
        newlines = [i for i, c in enumerate(raw) if c == '\n']
        title_at = raw.find('title:') if fm else 0
        def note(rule, pos, detail):
            line = bisect.bisect_left(newlines, pos)
            col = pos - (newlines[line-1] if line else -1)
            where = by_file.setdefault(file, {}).setdefault(rule, [])
            where.append([line+1, col] if rule in {'pipe','tabs','markup','toc','noteref','style'} else [line+1, col, detail])
        def collect(rule, rx, text, offset):
            for match in rx.finditer(text):
                i = match.start()
                s = text[max(0,i-12):i+25].replace('\n','↵')
                if rule in CHAR:
                    s = f'U+{ord(match[0]):04X} ' + s
                note(rule, offset+i, s)
        if not fm or not title or not fields.get('weight','').isdigit() or len(fields) != len(fm[1].splitlines()):
            note('structure', 0, '头部语法、标题、权重或键数')
        w = int(fields.get('weight','0')) if fields.get('weight','').isdigit() else 0
        is_idx = path.name == '_index.md'
        batch = BATCH.fullmatch(path.parent.name)
        parent = path.parent.parent if is_idx or batch else path.parent
        if not (is_idx and batch):
            key = parent, w
            if key in weights:
                note('structure', title_at, '同级排序冲突 '+weights[key])
            weights[key] = file
        if is_idx:
            index_count += 1
            if body.strip():
                note('structure',start,'索引有正文')
            if path.parent == folder:
                book = dict(title=title, weight=w)
                book['missing'] = [f for f in ('author','dynasty','summary','source') if not fields.get(f)]
                if book['missing']:
                    note('meta',title_at, ', '.join(book['missing']))
            elif batch:
                seq = sorted(int(p.stem.split('-')[-1]) for p in path.parent.glob('*.md') if p.name!='_index.md')
                if seq != list(range(int(batch[1]),int(batch[2])+1)):
                    note('structure',title_at,'分批范围不符')
            else:
                m = VOL.search(title)
                if m:
                    units.append((w,scan.cn2int(m[1])))
                else:
                    other.append(title)
            continue
        hz = HAN.sub('',body)
        texts[file] = hz
        first = start+len(body)-len(body.lstrip())
        if batch or path.parent == folder:
            m = VOL.search(title)
            if m:
                vol = scan.cn2int(m[1])
                units.append((w,vol))
                suffix = re.search(r'(\d+)$',path.stem)
                if suffix and int(suffix[1]) != vol:
                    note('structure',title_at,'文件号与题名卷号不同')
                if not re.search(r'-卷第[一二三四五六七八九十百千]+', title):
                    note('style',title_at,title)
                if len(VOL.findall(title)) > 1:
                    note('vol-title',title_at,title)
                inside = re.match(r'^(?:#+\s*)?[一-鿿]{0,8}?[卷巻](?:第|之)?'+scan._N,body.lstrip())
                if inside and scan.cn2int(inside[1]) != vol:
                    note('first-volume',first,inside[0])
            else:
                other.append(title)
        for rule,rx in CHAR.items():
            collect(rule,rx,body,start)
            collect(rule,rx,title,raw.find(title,title_at))
        for rule,rx in MARK.items():
            collect(rule,rx,body,start)
        if re.search(r'[{}\[\]<>|=]',title):
            note('title-bad',title_at,title)
        if (parent,title) in titles:
            note('title-dup',title_at,titles[parent,title])
        titles[parent,title] = file
        if len(hz) >= 30:
            key = hashlib.sha256(hz.encode()).digest()
            if key in bodies:
                old, equality = bodies[key]
                note('file-dup',first,old+(' 正文逐字节相同' if equality==body else ' 汉字流相同'))
            bodies[key] = (file,body)
        if body.strip() == title:
            note('bare',first,title)
        if len(hz)<20 or (batch and len(hz)<500):
            note('short',first,f'{len(hz)} 字 '+body.strip()[:26])
        if body.rstrip().endswith(('，','、','：','；','「','（','《')):
            note('tail',len(raw.rstrip())-1,body.rstrip()[-35:])
        for p in re.finditer(r'[^\n]{120,}',body):
            letters = HAN.sub('',p[0])
            if len(letters)<120:
                continue
            k = hashlib.sha256(letters.encode()).digest()
            if k in paras:
                note('repeat',start+p.start(),f'{len(letters)} 字同 '+paras[k])
            paras[k] = file+'#L'+str(bisect.bisect_left(newlines,start+p.start())+1)
        s = sum(c in scan.SIMP for c in hz)
        t = sum(c in scan.TRAD for c in hz)
        if s+t>=40 and min(s,t)>=5 and min(s,t)*50>=s+t:
            note('mixed-variant',first,f'简 {s} / 繁 {t}')
        if len(hz)>=200 and len(scan.RE_PUNCT.findall(body))*40<len(hz):
            note('no-punct',first,f'{len(hz)} 字')
        for rule,pairs in [('bracket',scan.BRACKETS),('quote',scan.QUOTES)]:
            for a,b in pairs:
                if body.count(a)!=body.count(b):
                    note(rule,first,f'{a}{b} {body.count(a)}/{body.count(b)}')
    nums = [n for _,n in sorted(units)]
    counts = collections.Counter()
    for file, d in by_file.items():
        for rule, rows in d.items():
            counts[rule]+=len(rows)
    entries.update(by_file)
    book.update(id=bid, fingerprint=fp, indexes=index_count, volumes=nums,
                others=other, ordered=nums==sorted(set(nums)),
                unchanged=all(previous.get(bid,{}).get(k)==v for k,v in fp.items()),
                probes=hits.counts, overlap=overlap(texts),
                stats=stats, located=counts)
    old = oldscan.get(bid,{}).get('counts',{})
    book['delta']={k:hits.counts[k]-old.get(k,0) for k in scan.CHECK_IDS if hits.counts[k]!=old.get(k,0)}
    return book

def main(out):
    out.mkdir(parents=True, exist_ok=False)
    prev = json.loads(Path(baseline.BASELINE).read_text())['books']
    oldscan = json.loads((ROOT/'docs/audit/scan.json').read_text())['books']
    ctx = {'freq':{}, 'sents':{}}
    entries = {}
    books = [inspect_book(f,prev,oldscan,ctx,entries) for f in sorted(BASE.iterdir()) if f.is_dir()]
    books.sort(key=lambda b:b['weight'])
    missing = [str(f.relative_to(BASE)) for f in [BASE,*BASE.rglob('*')] if f.is_dir() and not (f/'_index.md').exists()]
    data = {'root':'base-data/history', 'missingIndex':sorted(missing),
            'crossBookOverlap':scan.cross_book(ctx['sents'],{b['id']:b['title'] for b in books}),
            'labels':LABELS, 'books':books,'locations':entries}
    with (out/'scan.json').open('x',encoding='utf-8') as stream:
        for i,(key,value) in enumerate(data.items()):
            stream.write(('{' if not i else ',') + json.dumps(key) + ':')
            if key != 'locations':
                json.dump(value,stream,ensure_ascii=False,separators=(',',':'))
            else:
                stream.write('{')
                for j,(file,detail) in enumerate(value.items()):
                    stream.write(('' if j==0 else ',')+'\n'+json.dumps(file)+':')
                    json.dump(detail,stream,ensure_ascii=False,separators=(',',':'))
                stream.write('}')
            stream.write('\n')
        stream.write('}')
        stream.write('\n')
    lines = ['# 史部逐书清单', '', '按书目权重排列。卷号取自目录题或单卷文件题，分批目录不计卷。卷号连续只说明编号连续。「另列」包括卷首、序和按篇阅读的条目。缺表仅统计明确标记，另行对照发现的缺文见专项报告。', '',
             '| 书名 | 正文数 | 汉字数 | 卷号 | 另列 | 缺表标记 | � | 私用字 | □ | 〓 | 假名 | 注码及校改 | 同题 | 旧式卷题 |',
             '|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for b in books:
        f = b['fingerprint']
        seq = intervals(b['volumes']) or '按篇'
        c = b['located']
        nums = ' | '.join(str(c[k]) for k in ['missing-table','fffd','pua','square','geta','kana','noteref','title-dup','style'])
        lines.append(f"| [{b['title']}](../../../base-data/{b['id']}/_index.md) | {f['files']} | {f['hanzi']:,} | {seq} | {len(b['others'])} | {nums} |")
    (out/'inventory.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(len(books),sum(b['fingerprint']['files'] for b in books),len(entries))
if __name__=='__main__':
    main(Path(sys.argv[1]))

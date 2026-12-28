#!/usr/bin/env python3
"""底本鉴别：拿站内样卷去对维基文库同卷的原始 wikitext，看是不是从那里来的。

判据是汉字十连字的包含度，两个方向都算：
  站内→维基  站内这一卷的十连字有多少也在维基页里。接近 100% 即文本同源。
  维基→站内  维基页的十连字有多少也在站内。明显偏低说明站内比维基少东西（或维基页另有附文）。
同时记下维基页里有没有校勘记、<ref>、[n] 注码，用来解释站内那些今人记号的来历。

只读维基文库 API，带 User-Agent 与节流，取回的页落 .ws-cache/（已 gitignore），重跑零请求。

用法:  python3 scripts/audit/identify-source.py [书 slug ...]     # 不给 slug 则跑内置的全部
       python3 scripts/audit/identify-source.py --history        # 现行版对不上的样卷，回溯历史版本
输出:  docs/audit/source-id.json
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baseline import BASE, ROOT, book_files, is_hanzi, split_md  # noqa: E402
from scan import cn2int  # noqa: E402

CACHE = os.path.join(ROOT, '.ws-cache')
OUT = os.path.join(ROOT, 'docs', 'audit', 'source-id.json')
API = 'https://zh.wikisource.org/w/api.php'
# 维基媒体的 robot policy 要求 UA 带联系方式，否则 403；这里给本站网址
UA = 'chinese-classics-audit/1.0 (https://www.chinese-classics.org; source verification, low volume)'

# 站内书 id → 维基文库书名
BOOKS = {
    'history/shi-ji': '史記', 'history/han-shu': '漢書', 'history/hou-han-shu': '後漢書',
    'history/san-guo-zhi': '三國志', 'history/jin-shu': '晉書', 'history/song-shu': '宋書',
    'history/nan-qi-shu': '南齊書', 'history/liang-shu': '梁書', 'history/chen-shu': '陳書',
    'history/wei-shu': '魏書', 'history/bei-qi-shu': '北齊書', 'history/zhou-shu': '周書',
    'history/sui-shu': '隋書', 'history/nan-shi': '南史', 'history/bei-shi': '北史',
    'history/jiu-tang-shu': '舊唐書', 'history/xin-tang-shu': '新唐書',
    'history/jiu-wu-dai-shi': '舊五代史', 'history/xin-wu-dai-shi': '新五代史',
    'history/song-shi': '宋史', 'history/liao-shi': '遼史', 'history/jin-shi': '金史',
    'history/yuan-shi': '元史', 'history/ming-shi': '明史', 'history/zi-zhi-tong-jian': '資治通鑑',
}

_last = [0.0]


def api(params, cache_key):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, 'audit-' + re.sub(r'[/\\ ]', '_', cache_key) + '.json')
    if os.path.exists(p):
        with open(p, encoding='utf-8') as fh:
            return json.load(fh)
    wait = 1.6 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    args = ['curl', '-4', '-sS', '--compressed', '--max-time', '60', '-H', 'User-Agent: ' + UA, '-G', API]
    for k, v in dict(params, format='json').items():
        args += ['--data-urlencode', '%s=%s' % (k, v)]
    text = ''
    for attempt in range(4):   # 偶有空响应或限流页，退避重试
        r = subprocess.run(args, capture_output=True)
        _last[0] = time.time()
        text = r.stdout.decode('utf-8', 'replace')
        if text.lstrip().startswith('{'):
            break
        time.sleep(5 * (attempt + 1))
    else:
        raise RuntimeError('维基 API 未返回 JSON：' + re.sub(r'<[^>]+>|\s+', ' ', text)[:160])
    data = json.loads(text)
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False)
    return data


def subpages(name):
    out, cont = [], None
    for i in range(8):
        params = {'action': 'query', 'list': 'allpages', 'apprefix': name + '/', 'apnamespace': '0',
                  'aplimit': '500', 'apfilterredir': 'nonredirects'}
        if cont:
            params['apcontinue'] = cont
        d = api(params, 'list-%s-%d' % (name, i))
        out += [p['title'] for p in d['query']['allpages']]
        cont = d.get('continue', {}).get('apcontinue')
        if not cont:
            break
    return out


def wikitext(title):
    d = api({'action': 'parse', 'page': title, 'prop': 'wikitext'}, 'wt-' + title)
    return d.get('parse', {}).get('wikitext', {}).get('*', '')


def hanzi(s):
    return ''.join(c for c in s if is_hanzi(c))


def grams(hz, stride):
    return {hz[i:i + 10] for i in range(0, max(0, len(hz) - 10), stride)}


def page_number(title, name):
    """子页名里的卷号：卷1 / 卷001 / 卷一 / 卷1上 → 1；认不出返回 None。"""
    m = re.match(re.escape(name) + r'/[卷巻]?(?:第)?([0-9]+|[〇零一二三四五六七八九十百]+)', title)
    return cn2int(m.group(1)) if m else None


def site_volumes(bid):
    """[(卷号, 相对路径)]，卷号取自文件名末尾的数字。"""
    out = []
    for f in book_files(bid):
        m = re.search(r'(\d+)\.md$', f)
        if m and not f.endswith('_index.md'):
            out.append((int(m.group(1)), f))
    return sorted(out)


def identify(bid, name):
    vols = site_volumes(bid)
    pages = subpages(name)
    by_num = {}
    for t in pages:
        n = page_number(t, name)
        if n is not None:
            by_num.setdefault(n, []).append(t)
    picks = sorted({vols[1][0], vols[len(vols) // 2][0], vols[-2][0]}) if len(vols) >= 4 else [v for v, _ in vols]
    res = {'wikiName': name, 'wikiSubpages': len(pages), 'siteVolumes': len(vols), 'samples': []}
    for k in picks:
        f = dict(vols)[k]
        with open(os.path.join(BASE, f), encoding='utf-8') as fh:
            _, body = split_md(fh.read())
        s_hz = hanzi(body)
        # 站内文件序号未必等于维基卷号（卷一分上下、序目另占一号），前后各看两号，取最像的那页
        best = None
        s_g, s_all = grams(s_hz, 7), grams(s_hz, 1)
        for kk in (k, k - 1, k + 1, k - 2, k + 2):
            for t in by_num.get(kk, [])[:4]:
                wt_c = wikitext(t)
                w_c = hanzi(wt_c)
                w_all = grams(w_c, 1)
                f_c = sum(1 for g in s_g if g in w_all) / len(s_g) if s_g and w_c else 0
                if best is None or f_c > best[0]:
                    best = (f_c, t, wt_c, w_c)
            if best and best[0] >= 0.9:
                break
        fwd, title, wt, w_hz = best or (0, None, '', '')
        titles = [title] if title else []
        w_g = grams(w_hz, 7)
        back = sum(1 for g in w_g if g in s_all) / len(w_g) if w_g else 0
        res['samples'].append({
            'volume': k, 'file': f, 'wikiPages': titles[:6],
            'siteHanzi': len(s_hz), 'wikiHanzi': len(w_hz),
            'siteInWiki': round(fwd, 4), 'wikiInSite': round(back, 4),
            'site': markers(body), 'wiki': markers(wt),
        })
    ok = [s for s in res['samples'] if s['wikiHanzi']]
    res['meanSiteInWiki'] = round(sum(s['siteInWiki'] for s in ok) / len(ok), 4) if ok else None
    res['meanWikiInSite'] = round(sum(s['wikiInSite'] for s in ok) / len(ok), 4) if ok else None
    return res


SNAPSHOTS = ['2025-01-01', '2023-01-01', '2021-01-01', '2019-01-01', '2017-01-01', '2015-01-01', '2013-01-01']


def old_revision(title, day):
    """该页在 day 之前的最后一个版本：(时间戳, wikitext)。"""
    d = api({'action': 'query', 'prop': 'revisions', 'titles': title, 'rvprop': 'content|timestamp',
             'rvslots': 'main', 'rvstart': day + 'T00:00:00Z', 'rvdir': 'older', 'rvlimit': '1'},
            'old-%s-%s' % (title, day))
    page = list(d.get('query', {}).get('pages', {}).values() or [{}])[0]
    rev = (page.get('revisions') or [{}])[0]
    return rev.get('timestamp'), rev.get('slots', {}).get('main', {}).get('*', '')


def history_pass(out):
    """现行版对不上的样卷，回溯维基页的历史版本再比——站内若取自旧快照，会在某个旧版上对齐。"""
    for bid, r in out.items():
        for s in r.get('samples', []):
            if s['siteInWiki'] >= 0.97 or not s['wikiPages'] or 'bestRevision' in s:
                continue
            with open(os.path.join(BASE, s['file']), encoding='utf-8') as fh:
                _, body = split_md(fh.read())
            s_g = grams(hanzi(body), 7)
            best = (s['siteInWiki'], 'current')
            seen = set()
            for day in SNAPSHOTS:
                try:
                    ts, wt = old_revision(s['wikiPages'][0], day)
                except RuntimeError:
                    continue
                if not ts or ts in seen:
                    continue
                seen.add(ts)
                w_all = grams(hanzi(wt), 1)
                f = sum(1 for g in s_g if g in w_all) / len(s_g) if s_g else 0
                if f > best[0] + 0.005:
                    best = (f, ts)
            s['bestRevision'] = {'siteInWiki': round(best[0], 4), 'timestamp': best[1]}
            print('%-16s 卷%-4d 现行 %.2f → 最佳 %.2f（%s）' % (bid.split('/')[-1], s['volume'], s['siteInWiki'],
                                                          best[0], best[1]), flush=True)
            with open(OUT, 'w', encoding='utf-8') as fh:
                json.dump(out, fh, ensure_ascii=False, indent=1)
                fh.write('\n')


def markers(t):
    return {
        'noteNum': len(re.findall(r'\[\d{1,3}\]', t)),
        'ref': len(re.findall(r'<ref', t)),
        'jiaokan': len(re.findall(r'校勘記|校勘记', t)),
        'jinjugai': len(re.findall(r'今據改|今據補|今據刪|今据改', t)),
        'zhonghua': len(re.findall(r'中華書局|中华书局|標點本|点校本|點校本', t)),
        'gongyuan': len(re.findall(r'公元|西元', t)),
        'pua': len(re.findall(r'[-]', t)),
    }


def main():
    if '--history' in sys.argv:
        with open(OUT, encoding='utf-8') as fh:
            out = json.load(fh)
        history_pass(out)
        return
    want = sys.argv[1:]
    todo = {b: n for b, n in BOOKS.items() if not want or b.split('/')[-1] in want}
    out = {}
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as fh:
            out = json.load(fh)
    for bid, name in todo.items():
        try:
            out[bid] = identify(bid, name)
        except Exception as e:  # 网络或页面结构意外：记下来，不中断其余
            out[bid] = {'wikiName': name, 'error': repr(e)}
        r = out[bid]
        print('%-26s %s' % (bid.split('/')[-1], r.get('error') or '站内→维基 %s  维基→站内 %s  %s' % (
            r['meanSiteInWiki'], r['meanWikiInSite'],
            ' '.join('卷%d:%.2f/%.2f' % (s['volume'], s['siteInWiki'], s['wikiInSite']) for s in r['samples']))),
            flush=True)
        with open(OUT, 'w', encoding='utf-8') as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
            fh.write('\n')


if __name__ == '__main__':
    main()

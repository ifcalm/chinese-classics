#!/usr/bin/env python3
"""全量机器扫描：把 verification-blindspots 里那些「零改字校验查不出」的问题写成通用探针，
不分书、不看底本，只读 base-data，全库跑一遍。

扫出来的一律是**线索**，不是结论：命中可能是底本原貌、合法用字或既有挂账。
本脚本只登记、不改任何正文；判定与修复在后续阶段逐书做。

输出：docs/audit/scan.json（逐书命中数 + 每项至多 6 条样例）
      docs/audit/scan-summary.md（汇总，机器生成勿手改）

用法:  python3 scripts/audit/scan.py
"""
import collections
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baseline import BASE, BASELINE, ROOT, book_files, is_hanzi, split_md  # noqa: E402

OUT_DIR = os.path.join(ROOT, 'docs', 'audit')
MAX_SAMPLES = 6

# ───────────────────────── 探针定义 ─────────────────────────
# (id, 中文名, 说明)。顺序即报告顺序。
CHECKS = [
    # 结构
    ('empty-body', '空正文', '文件正文不含任何汉字'),
    ('title-bad', '篇题异常', '篇题为空、含 undefined/NaN/[object、或含标记残留'),
    ('title-long', '篇题过长', '篇题超过 40 字，或含句读且超过 24 字——多半是正文落进了 title'),
    ('title-dup', '同目录重名', '同一目录下两个文件篇题相同'),
    ('file-dup', '书内重复篇', '同一部书里两个文件的正文汉字流完全相同（≥30 字）'),
    ('seq-gap', '卷次断档', '同目录内卷/回/第 N 的编号不连续'),
    ('seq-dup', '卷次重号', '同目录内卷/回/第 N 的编号重复'),
    ('render-junk', '模板变量残留', '正文含 undefined、[object Object]、NaN'),
    ('markup', '标记残留', '维基模板、HTML 标签、实体、表格竖线、粗体记号等'),
    ('heading-mark', '篇题界标残留', '正文里出现 == 或行中 ##——可能有一篇被吞进了上一篇'),
    ('url', '网址', '正文含 http/www'),
    ('noteref', '注码残留', '[1] [23] 这类校勘记/注释编号，或 *(甲)**[乙]* 式校改记号——今人点校本的痕迹'),
    ('bracket', '括号不配平', '（）《》〈〉〔〕【】 开闭数不等'),
    ('quote', '引号不配平', '「」『』“”‘’ 开闭数不等（跨段引文会合法地多开，故单列）'),
    ('no-punct', '无句读', '正文 ≥200 字而句读不足四十分之一'),
    # 字符
    ('fffd', '替换符 �', 'U+FFFD，解码失败留下的'),
    ('kt', 'KT 占位', '殆知阁医藏的缺字占位'),
    ('kana', '假名', '日文假名，多为生僻字占位'),
    ('geta', '〓 占位', '缺字占位符'),
    ('square', '□ 阙文', '底本阙文或缺字，多为原貌，登记备查'),
    ('pua', '私用区字符', 'U+E000–F8FF 等，离开原字库即不可显示'),
    ('radical', '部首区字符', '康熙部首 / 部首补充区的形近字（⼀≠一）'),
    ('component', '拆字残迹', '孤立的偏旁（纟 忄 氵 …），生僻字被拆成部件'),
    ('ctrl', '不可见字符', '零宽字符、BOM、控制符'),
    ('latin', '拉丁字母', '正文里的游离拉丁字母（不含 KT）'),
    ('digit', '阿拉伯数字', '正文里的阿拉伯数字'),
    ('halfwidth', '半角标点', '紧跟汉字的半角 , . ; : ? !'),
    ('mixed-variant', '繁简混杂', '文件内少数字形占比 ≥2%，或一部书内各篇繁简不一'),
    ('overconv', '繁化过度', '简→繁一对多转错的典型词（皇後、幹支、詩雲、週易 …）'),
    ('twterm', '词表讹词', 'zh-tw 词表套进古文的候选（迴圈、記憶體、網路 …）'),
    ('modern', '今人文字', '时代错位词：卫星、出版社、编者按、网站 …'),
    ('siku', '馆臣痕迹', '钦定四库全书、臣等谨案、考證 等'),
]
CHECK_IDS = [c[0] for c in CHECKS]

RE_RENDER = re.compile(r'undefined|\[object |\bNaN\b')
RE_MARKUP = re.compile(
    r"\{\{|\}\}|\[\[|\]\]|'''|<ref|</?[a-zA-Z][^>\n]{0,40}>|&#?[A-Za-z0-9]{2,8};|__[A-Z]+__"
    r'|^\s*[|!](?!\s*$)|^\{\||\*\*|^\s*[*:;]+\s*\S', re.M)
RE_HEADMARK = re.compile(r'={2,}|(?<=[^\s#])[ \t]*#{2,}')
RE_URL = re.compile(r'https?://|www\.', re.I)
RE_NOTEREF = re.compile(r'\[\d{1,3}\]|［\d{1,3}］|\*\([^)\n]{1,6}\)\*|\*\[[^\]\n]{1,6}\]\*')
RE_KANA = re.compile(r'[ぁ-ゖァ-ヺ]')
RE_PUA = re.compile(r'[-\U000f0000-\U0010ffff]')
RE_RADICAL = re.compile(r'[⺀-⿟]')
RE_COMPONENT = re.compile(r'[纟忄氵扌讠钅饣犭礻衤艹亻冫灬丬糹釒訁飠牜]')
RE_CTRL = re.compile(r'[​-‏ -‮⁠﻿­\x00-\x08\x0b\x0c\x0e-\x1f]')
RE_LATIN = re.compile(r'[A-Za-zＡ-Ｚａ-ｚ]+')
RE_DIGIT = re.compile(r'[0-9０-９]+')
RE_HALF = re.compile(r'(?<=[一-鿿])[,.;:?!]')
RE_PUNCT = re.compile(r'[，。、；：？！]')
RE_SENT = re.compile(r'[。！？；\n]')

BRACKETS = ['（）', '《》', '〈〉', '〔〕', '【】']
QUOTES = ['「」', '『』', '“”', '‘’']

# 简→繁一对多转错的典型词：只可能出现在繁体文本里，命中即候选
OVERCONV = [
    '皇後', '太後', '王後', '天後', '母後', '後妃', '後稷', '後羿', '後土', '詩雲', '人雲', '所雲', '雲爾', '雲雲',
    '幹坤', '幹支', '天幹', '若幹', '幹戈', '幹涉', '幹隆', '山穀', '穀神', '頭發', '白發', '毛發', '發膚',
    '麵目', '麵前', '方麵', '隻是', '隻有', '醜時', '醜年', '乙醜', '丁醜', '己醜', '辛醜', '癸醜',
    '曆史', '經曆', '鬥柄', '北鬥', '南鬥', '範仲淹', '範蠡', '範曄', '薑太公', '薑維', '薑尚',
    '鹹陽', '鹹豐', '鹹寧', '出徵', '徵伐', '徵討', '遠徵', '春鞦', '鞦風', '鬍人', '鬆柏', '鬆樹',
    '製度', '萬裏', '千裏', '鄰裏', '鄉裏', '禦史', '禦製', '週公', '週易', '週禮', '西週', '東週',
    '白術', '蒼術', '捨人', '復雜', '利瓦伊', '嚮日', '遊說',
]
# 「游說」繁体正作「遊說」，不是讹；从表里拿掉，免得刷屏
OVERCONV.remove('遊說')
# zh-tw 词表讹词候选（程式、物件、介面、陣列 已查实为合法古汉语词，不列；
# 「字元」几乎全是「字元某」——表字以元字起头；「快取」是白话小说里的「快取某物来」，都不列）
TWTERM = [
    '迴圈', '記憶體', '網路', '運算元', '軟體', '硬體', '位元組', '滑鼠', '伺服器', '資訊', '列印',
    '游標', '登入', '字串', '巨集', '光碟', '磁碟', '螢幕', '程式碼', '演算法', '資料庫',
    '函式', '執行緒', '簡訊', '部落格', '晶片', '雷射', '計程車', '行動電話', '網際', '資料夾', '預設值',
    '內存', '信息', '網絡',
]
for _w in ('內存', '信息', '網絡'):   # 这三个是转换前的正形，不是讹词
    TWTERM.remove(_w)
MODERN = [
    '卫星', '衛星', '摘自', '编者按', '編者按', '网站', '網站', '互联网', '網際網路', '电子版', '電子版',
    '扫描', '掃描', '出版社', '版权', '版權', '公元', '西元', '今译', '今譯', '白话文', '白話文',
    '简体', '簡體', '繁体', '繁體', '维基', '維基', '殆知阁', '殆知閣', 'ISBN', '中华书局', '中華書局',
    '上海古籍', '点校', '點校', '整理者', '电脑', '電腦', '下载', '下載', '博客', '论坛', '論壇', '转载', '轉載',
    '录入', '錄入', '校注', '美国', '美國', '欧洲', '歐洲', '俄罗斯', '俄羅斯', '日本国', 'included',
    '报告文学', '年版', '注释：', '註釋：', '译文：', '譯文：', '【注', '【译', '【譯', '参考文献', '參考文獻',
]
MODERN.remove('日本国')   # 「日本国」史书里常见，非时代错位。呵呵（禅录、元曲）、英國（英國公）、世紀（帝王世紀）同理不列
SIKU = ['钦定四库全书', '欽定四庫全書', '四库全书荟要', '四庫全書薈要', '臣等谨案', '臣等謹案', '考證',
        '恭校上', '总纂官', '總纂官', '提要臣']
RE_OVERCONV = re.compile('|'.join(map(re.escape, OVERCONV)))
RE_TWTERM = re.compile('|'.join(map(re.escape, TWTERM)))
RE_MODERN = re.compile('|'.join(map(re.escape, MODERN)), re.I)
RE_SIKU = re.compile('|'.join(map(re.escape, SIKU)))

# 繁简判别字：高频、一一对应、无歧义的字对
_PAIRS = ('说說 为為 这這 国國 来來 时時 个個 们們 会會 对對 无無 与與 学學 经經 东東 见見 门門 马馬 书書 '
          '长長 问問 闻聞 军軍 将將 归歸 则則 谓謂 岁歲 亲親 师師 圣聖 义義 礼禮 乐樂 语語 诸諸 请請 谁誰 '
          '让讓 论論 记記 许許 设設 试試 诗詩 读讀 变變 车車 远遠 还還 过過 进進 达達 迁遷 边邊 郑鄭 银銀 '
          '钱錢 铁鐵 阳陽 阴陰 难難 风風 飞飛 饮飲 鱼魚 鸟鳥 龙龍 齐齊 汉漢 满滿 灭滅 灵靈 爱愛 尔爾 独獨 '
          '献獻 现現 当當 尽盡 监監 县縣 称稱 穷窮 笔筆 节節 纪紀 约約 终終 给給 罗羅 罢罷 职職 声聲 兴興 '
          '举舉 旧舊 处處 号號 观觀 觉覺 计計 认認 议議 贤賢 贵貴 买買 赐賜 赵趙 转轉 轻輕 农農 运運 选選 '
          '遗遺 开開 间間 关關 队隊 随隨 隐隱 虽雖 双雙 离離 顺順 领領 题題 类類 显顯 养養 惊驚 鲁魯 点點 '
          '实實 宝寶 审審 宁寧 寻尋 导導 层層 岛島 帅帥 带帶 广廣 庆慶 应應 张張 弹彈 归歸 忆憶 怀懷 态態 '
          '战戰 执執 报報 择擇 据據 损損 敌敵 数數 断斷 杀殺 权權 条條 极極 构構 标標 样樣 树樹 桥橋 检檢 楼樓')
S2T = {p[0]: p[1] for p in _PAIRS.split()}
SIMP = set(S2T)
TRAD = set(S2T.values())

CN_NUM = {'〇': 0, '零': 0, '一': 1, '二': 2, '两': 2, '兩': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7,
          '八': 8, '九': 9, '壹': 1, '贰': 2, '貳': 2, '叁': 3, '參': 3, '肆': 4, '伍': 5, '陆': 6, '陸': 6,
          '柒': 7, '捌': 8, '玖': 9}
CN_UNIT = {'十': 10, '拾': 10, '百': 100, '佰': 100, '千': 1000, '仟': 1000}
CN_SPECIAL = {'廿': 20, '卅': 30, '卌': 40}
_N = r'([0-9０-９]+|[〇零一二两兩三四五六七八九十百千廿卅卌壹貳贰叁參肆伍陸陆柒捌玖拾佰仟]+)'
RE_SEQ = [
    ('卷', re.compile(r'[卷巻](?:第|之)?' + _N)),
    ('第', re.compile(r'第' + _N + r'(?=[回卷巻章篇品节節则則出折齣])')),
]


def cn2int(s):
    """中文数字 → int。位值记数（一百二十三）与逐位记数（一二三）都认；认不出返回 None。"""
    if not s:
        return None
    if s[0] in '0123456789０１２３４５６７８９':
        return int(s.translate(str.maketrans('０１２３４５６７８９', '0123456789')))
    if not any(c in CN_UNIT or c in CN_SPECIAL for c in s):
        if all(c in CN_NUM for c in s):
            return int(''.join(str(CN_NUM[c]) for c in s))
        return None
    total = cur = 0
    for c in s:
        if c in CN_NUM:
            cur = CN_NUM[c]
        elif c in CN_SPECIAL:
            total += CN_SPECIAL[c]
            cur = 0
        elif c in CN_UNIT:
            total += (cur or 1) * CN_UNIT[c]
            cur = 0
        else:
            return None
    return total + cur


def ctx(text, start, end, pad=12):
    return text[max(0, start - pad):min(len(text), end + pad)].replace('\n', '⏎')


class BookScan:
    def __init__(self):
        self.counts = collections.Counter()
        self.samples = collections.defaultdict(list)
        self.words = collections.defaultdict(collections.Counter)  # 词类探针：具体命中了哪些词

    def hit(self, check, file, snippet, n=1):
        self.counts[check] += n
        if len(self.samples[check]) < MAX_SAMPLES:
            self.samples[check].append({'file': file, 'text': snippet})

    def regex(self, check, rx, file, body, by_word=False):
        ms = list(rx.finditer(body))
        if not ms:
            return
        self.counts[check] += len(ms)
        for m in ms:
            if by_word:
                self.words[check][m.group(0)] += 1
            if len(self.samples[check]) < MAX_SAMPLES and not any(s['file'] == file for s in self.samples[check][2:]):
                self.samples[check].append({'file': file, 'text': ctx(body, m.start(), m.end())})


def order_key(f, weight):
    return (weight if weight is not None else 1e9, f)


def scan_book(bid, rel, global_ctx):
    bs = BookScan()
    by_dir = collections.defaultdict(list)       # 目录 → [(weight, file, title)]
    body_hash = collections.defaultdict(list)    # 正文汉字流指纹 → 文件
    freq = collections.Counter()
    simp_files = trad_files = 0
    n_simp = n_trad = 0
    sent_all = collections.Counter()

    for f in book_files(rel):
        if os.path.basename(f) == '_index.md':
            continue
        with open(os.path.join(BASE, f), encoding='utf-8') as fh:
            raw = fh.read()
        title, body = split_md(raw)
        m = re.search(r'^weight:\s*"?(-?[\d.]+)', raw[:600], re.M)
        weight = float(m.group(1)) if m else None
        by_dir[os.path.dirname(f)].append((weight, f, title))

        hz = ''.join(c for c in body if is_hanzi(c))
        freq.update(hz)

        # ── 结构 ──
        if not hz:
            bs.hit('empty-body', f, title[:40])
        elif len(hz) >= 30:
            body_hash[hashlib.md5(hz.encode()).digest()].append(f)
        if not title or RE_RENDER.search(title) or re.search(r'[{}\[\]<>|=]', title):
            bs.hit('title-bad', f, title[:60] or '（空）')
        t_hz = sum(1 for c in title if is_hanzi(c))
        if t_hz > 40 or (t_hz > 24 and RE_PUNCT.search(title)):
            bs.hit('title-long', f, title[:50] + '…')
        bs.regex('render-junk', RE_RENDER, f, body)
        bs.regex('markup', RE_MARKUP, f, body)
        bs.regex('heading-mark', RE_HEADMARK, f, body)
        bs.regex('url', RE_URL, f, body)
        bs.regex('noteref', RE_NOTEREF, f, body)
        for pair in BRACKETS:
            d = body.count(pair[0]) - body.count(pair[1])
            if d:
                bs.hit('bracket', f, '%s 开 %d 闭 %d' % (pair, body.count(pair[0]), body.count(pair[1])))
        for pair in QUOTES:
            d = body.count(pair[0]) - body.count(pair[1])
            if d:
                bs.hit('quote', f, '%s 开 %d 闭 %d' % (pair, body.count(pair[0]), body.count(pair[1])))
        if len(hz) >= 200 and len(RE_PUNCT.findall(body)) * 40 < len(hz):
            bs.hit('no-punct', f, '%d 字 / %d 处句读' % (len(hz), len(RE_PUNCT.findall(body))))

        # ── 字符 ──（篇题也算，坏字常在题里）
        both = title + '\n' + body
        n = both.count('�')
        if n:
            i = both.index('�')
            bs.hit('fffd', f, ctx(both, i, i + 1), n)
        n = both.count('KT')
        if n:
            i = both.index('KT')
            bs.hit('kt', f, ctx(both, i, i + 2), n)
        n = both.count('〓')
        if n:
            i = both.index('〓')
            bs.hit('geta', f, ctx(both, i, i + 1), n)
        n = both.count('□')
        if n:
            i = both.index('□')
            bs.hit('square', f, ctx(both, i, i + 1), n)
        bs.regex('kana', RE_KANA, f, both)
        bs.regex('pua', RE_PUA, f, both)
        bs.regex('radical', RE_RADICAL, f, both)
        bs.regex('component', RE_COMPONENT, f, both)
        bs.regex('ctrl', RE_CTRL, f, both)
        bs.regex('latin', RE_LATIN, f, body.replace('KT', '\x00\x00'))
        bs.regex('digit', RE_DIGIT, f, body)
        bs.regex('halfwidth', RE_HALF, f, body)
        bs.regex('overconv', RE_OVERCONV, f, both, by_word=True)
        bs.regex('twterm', RE_TWTERM, f, both, by_word=True)
        bs.regex('modern', RE_MODERN, f, both, by_word=True)
        bs.regex('siku', RE_SIKU, f, both, by_word=True)

        s = sum(1 for c in hz if c in SIMP)
        t = sum(1 for c in hz if c in TRAD)
        n_simp += s
        n_trad += t
        if s + t >= 40:
            if s > t:
                simp_files += 1
            else:
                trad_files += 1
            minor = min(s, t)
            if minor * 50 >= s + t and minor >= 5:
                bs.hit('mixed-variant', f, '简 %d / 繁 %d' % (s, t))

        # ── 句子指纹：跨书查重与书内复现 ──
        for seg in RE_SENT.split(body):
            sh = ''.join(c for c in seg if is_hanzi(c))
            if len(sh) >= 8:
                # Python 的 hash() 带进程随机种子，同一批书每次会抽出不同的句子。
                fingerprint = hashlib.blake2b(sh.encode('utf-8'), digest_size=8).digest()
                sent_all[fingerprint] += 1

    # 一部书内各篇繁简不一
    if simp_files and trad_files and min(simp_files, trad_files) * 20 >= simp_files + trad_files:
        bs.hit('mixed-variant', rel, '全书 %d 篇偏简 / %d 篇偏繁' % (simp_files, trad_files))

    for group in body_hash.values():
        if len(group) > 1:
            bs.hit('file-dup', group[0], '与 %s 等 %d 篇正文相同' % (os.path.basename(group[1]), len(group) - 1),
                   len(group) - 1)

    for d, items in by_dir.items():
        items.sort(key=lambda x: order_key(x[1], x[0]))
        seen = {}
        for _, f, title in items:
            if title and title in seen:
                bs.hit('title-dup', f, '%s（与 %s）' % (title[:30], os.path.basename(seen[title])))
            seen.setdefault(title, f)
        check_sequence(bs, d, items)

    variant = 'simp' if n_simp > n_trad else 'trad'
    global_ctx['freq'][bid] = (variant, freq)
    # 取样四分之一的句子指纹参与跨书比对
    sampled = {h for h in sent_all if h[-1] % 4 == 0}
    global_ctx['sents'][bid] = sampled
    long_rep = sum(1 for h, c in sent_all.items() if c >= 2)
    stats = {'simp': n_simp, 'trad': n_trad, 'variant': variant,
             'sentences': len(sent_all), 'repeatedSentences': long_rep}
    return bs, stats


def check_sequence(bs, d, items):
    """同目录内「卷 N / 第 N 回」是否连续。至少六成文件带同一种编号才判。"""
    if len(items) < 4:
        return
    for kind, rx in RE_SEQ:
        nums = []
        for _, f, title in items:
            m = rx.search(title)
            n = cn2int(m.group(1)) if m else None
            if n is not None:
                nums.append((n, f, title))
        if len(nums) * 10 < len(items) * 6:
            continue
        seen = collections.Counter(n for n, _, _ in nums)
        lo, hi = min(seen), max(seen)
        if hi - lo > 3 * len(items) + 50:
            return  # 编号跨度离谱，多半不是卷次（年号、页码之类）
        missing = [n for n in range(lo, hi + 1) if n not in seen]
        if missing:
            bs.hit('seq-gap', d, '%s %d–%d 缺 %s' % (kind, lo, hi, _fmt_nums(missing)), len(missing))
        dups = [n for n, c in seen.items() if c > 1]
        if dups:
            bs.hit('seq-dup', d, '%s 重号 %s' % (kind, _fmt_nums(sorted(dups))), len(dups))
        return


def _fmt_nums(ns):
    s = '、'.join(map(str, ns[:12]))
    return s + (' …共 %d 个' % len(ns) if len(ns) > 12 else '')


def cross_book(sents, titles):
    """句子指纹的包含度：小书有多大比例的句子也出现在大书里。"""
    index = collections.defaultdict(list)
    for bid, s in sents.items():
        for h in s:
            index[h].append(bid)
    pair = collections.Counter()
    for h, bids in index.items():
        if 2 <= len(bids) <= 12:   # 出现在十几部书里的是套语，不算
            for i in range(len(bids)):
                for j in range(i + 1, len(bids)):
                    a, b = bids[i], bids[j]
                    pair[(a, b) if a < b else (b, a)] += 1
    out = []
    for (a, b), n in pair.items():
        small = min(len(sents[a]), len(sents[b]))
        if small >= 15 and n * 10 >= small * 4:
            if len(sents[a]) > len(sents[b]):
                a, b = b, a
            out.append({'small': a, 'smallTitle': titles[a], 'large': b, 'largeTitle': titles[b],
                        'shared': n, 'smallSentences': len(sents[a]), 'largeSentences': len(sents[b]),
                        'containment': round(n / small, 3)})
    out.sort(key=lambda x: (-x['containment'], -x['shared'], x['small'], x['large']))
    return out


def freq_anomalies(freqs):
    """逐书找「本书频次远高于同字形其余各书」的字——系统性替换讹字会在这里冒头，
    人名用字也会（黛、钗），所以只是线索。"""
    total = {'simp': collections.Counter(), 'trad': collections.Counter()}
    for variant, c in freqs.values():
        total[variant].update(c)
    tot_n = {v: sum(c.values()) for v, c in total.items()}
    out = {}
    for bid, (variant, c) in freqs.items():
        n = sum(c.values())
        rest_n = tot_n[variant] - n
        if n < 20000 or rest_n < 2000000:
            continue
        cands = []
        for ch, k in c.items():
            if k < 30:
                continue
            rest = total[variant][ch] - k
            ratio = (k / n) / ((rest + 1) / rest_n)
            if ratio >= 60:
                cands.append((ch, k, rest, round(ratio)))
        cands.sort(key=lambda x: -x[1])
        if cands:
            out[bid] = [{'char': ch, 'count': k, 'elsewhere': rest, 'ratio': r} for ch, k, rest, r in cands[:10]]
    return out


def main():
    with open(BASELINE, encoding='utf-8') as fh:
        base = json.load(fh)['books']
    ledger = {}
    lp = os.path.join(OUT_DIR, 'ledger.json')
    if os.path.exists(lp):
        with open(lp, encoding='utf-8') as fh:
            ledger = {r['id']: r for r in json.load(fh)['books']}
    titles = {bid: ledger.get(bid, {}).get('title', bid) for bid in base}

    gctx = {'freq': {}, 'sents': {}}
    books = {}
    for i, (bid, b) in enumerate(sorted(base.items())):
        bs, stats = scan_book(bid, b['path'], gctx)
        books[bid] = {
            'title': titles[bid], 'files': b['files'], 'hanzi': b['hanzi'], 'stats': stats,
            'counts': {k: bs.counts[k] for k in CHECK_IDS if bs.counts[k]},
            'samples': {k: bs.samples[k] for k in CHECK_IDS if bs.samples[k]},
            'words': {k: dict(v.most_common(12)) for k, v in bs.words.items() if v},
        }
        if i % 50 == 0:
            print('  %d/%d' % (i, len(base)), file=sys.stderr)

    print('  跨书查重 …', file=sys.stderr)
    dup_pairs = cross_book(gctx['sents'], titles)
    print('  字频异常 …', file=sys.stderr)
    anomalies = freq_anomalies(gctx['freq'])
    for bid, a in anomalies.items():
        books[bid]['freqAnomalies'] = a

    out = {'schemaVersion': 1, 'checks': [{'id': c[0], 'name': c[1], 'desc': c[2]} for c in CHECKS],
           'books': books, 'crossBookOverlap': dup_pairs}
    with open(os.path.join(OUT_DIR, 'scan.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    write_summary(out, ledger)
    print('扫描结果已写入 docs/audit/scan.json')


def write_summary(out, ledger):
    books = out['books']
    L = []
    w = L.append
    w('# 全量机器扫描汇总\n')
    w('> 由 `scripts/audit/scan.py` 生成，勿手改。逐书明细与样例在 [scan.json](scan.json)。\n')
    w('**这里列的都是线索，不是结论。** 命中可能是底本原貌、合法用字或既有挂账；判定在后续阶段逐书做。\n')
    w('## 各探针命中\n')
    w('| 探针 | 命中 | 涉及书 | 命中最多的五部 |')
    w('|---|---:|---:|---|')
    for cid, name, _ in CHECKS:
        hit = [(b['counts'][cid], b['title']) for b in books.values() if b['counts'].get(cid)]
        if not hit:
            w('| %s | 0 | 0 | — |' % name)
            continue
        hit.sort(reverse=True)
        w('| %s | %s | %d | %s |' % (name, format(sum(n for n, _ in hit), ','), len(hit),
                                     '、'.join('%s %s' % (t, format(n, ',')) for n, t in hit[:5])))
    w('\n探针说明：\n')
    for cid, name, desc in CHECKS:
        w('- **%s**：%s。' % (name, desc))

    def section(cid, title, note=None, limit=40, show_words=False):
        hit = [(b['counts'][cid], bid, b) for bid, b in books.items() if b['counts'].get(cid)]
        if not hit:
            return
        hit.sort(key=lambda x: -x[0])
        w('\n## %s\n' % title)
        if note:
            w(note + '\n')
        w('| 书 | 命中 | 样例 |')
        w('|---|---:|---|')
        for n, bid, b in hit[:limit]:
            if show_words and b['words'].get(cid):
                s = '、'.join('%s×%d' % kv for kv in list(b['words'][cid].items())[:6])
            else:
                s = '；'.join('`%s`' % x['text'].replace('|', '｜').replace('`', "'")[:44]
                              for x in b['samples'][cid][:2])
            w('| %s | %s | %s |' % (b['title'], format(n, ','), s))
        if len(hit) > limit:
            w('\n另有 %d 部，见 scan.json。' % (len(hit) - limit))

    section('empty-body', '空正文')
    section('title-long', '篇题过长')
    section('title-bad', '篇题异常')
    section('render-junk', '模板变量残留')
    section('file-dup', '书内重复篇')
    section('seq-gap', '卷次断档', '编号从篇题里取，篇题不规整的书会误报；真断档留到阶段 2 对外部目录确认。')
    section('seq-dup', '卷次重号', limit=25)
    section('heading-mark', '篇题界标残留', limit=25)
    section('markup', '标记残留', limit=30)
    section('url', '网址')
    section('noteref', '注码残留', '命中多的书，底本很可能是今人点校本的录文——除了记号要清，还牵涉校勘记归属。', limit=30)
    section('no-punct', '无句读', limit=30)
    section('fffd', '替换符 �')
    section('geta', '〓 占位')
    section('pua', '私用区字符')
    section('radical', '部首区字符', limit=25)
    section('component', '拆字残迹', limit=25)
    section('ctrl', '不可见字符', limit=25)
    section('kana', '假名', limit=30)
    section('latin', '拉丁字母', limit=30)
    section('mixed-variant', '繁简混杂', limit=40)
    section('overconv', '繁化过度', limit=40, show_words=True)
    section('twterm', '词表讹词', limit=30, show_words=True)
    section('modern', '今人文字', limit=40, show_words=True)
    section('siku', '馆臣痕迹', limit=30, show_words=True)

    w('\n## 跨书同文\n')
    w('句子指纹的包含度：小书有多大比例的句子（≥8 字）也出现在大书里。选本与别集、类书与原书'
      '本就会重合，要找的是**同一部书收了两遍**。包含度 ≥ 0.4 的列在下面。\n')
    w('| 包含度 | 小书 | 大书 | 共有句 | 小书句数 |')
    w('|---:|---|---|---:|---:|')
    for p in out['crossBookOverlap'][:60]:
        w('| %.0f%% | %s | %s | %d | %d |' % (100 * p['containment'], p['smallTitle'], p['largeTitle'],
                                             p['shared'], p['smallSentences']))
    if len(out['crossBookOverlap']) > 60:
        w('\n另有 %d 对，见 scan.json。' % (len(out['crossBookOverlap']) - 60))

    w('\n## 书内句子复现率\n')
    w('一部书里出现两次以上的句子占比。佛典偈颂、类书引文天然偏高；非佛典而偏高的，要查是不是整段重复收录。\n')
    w('| 书 | 复现句 | 总句数 | 占比 |')
    w('|---|---:|---:|---:|')
    rep = [(b['stats']['repeatedSentences'] / b['stats']['sentences'], b) for bid, b in books.items()
           if b['stats']['sentences'] >= 200 and not bid.startswith('buddha/')]
    rep.sort(key=lambda x: -x[0])
    for r, b in rep[:25]:
        w('| %s | %s | %s | %.1f%% |' % (b['title'], format(b['stats']['repeatedSentences'], ','),
                                         format(b['stats']['sentences'], ','), 100 * r))

    w('\n## 字频异常\n')
    w('本书频次远高于同字形其余各书的字。系统性替换讹字（廿二史札记的「炅」「吸」）会在这里冒头，'
      '人名地名用字也会，所以只列殆知阁来源与底本不详的书，其余见 scan.json。\n')
    w('| 书 | 底本 | 异常字（本书次数/他书次数） |')
    w('|---|---|---|')
    rows = []
    for bid, b in books.items():
        if not b.get('freqAnomalies'):
            continue
        src = ledger.get(bid, {}).get('source')
        if src not in (None, '殆知阁'):
            continue
        rows.append((b['hanzi'], b['title'], src or '不详', b['freqAnomalies']))
    rows.sort(reverse=True)
    for _, t, src, a in rows[:50]:
        w('| %s | %s | %s |' % (t, src, ' '.join('%s(%d/%d)' % (x['char'], x['count'], x['elsewhere']) for x in a[:8])))

    with open(os.path.join(OUT_DIR, 'scan-summary.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()

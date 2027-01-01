// 正文 md → HTML 字符串，供 Worker 边缘渲染。
// 块级规则与 Reader.tsx 的 renderText 一一对应(空行分段/围栏/标题/引用)，
// class 名沿用阅读页样式，无 JS 时爬虫与用户看到的是同一套排版。

export function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!)
}

/** 韵文判定(诗/词)，与 Reader 同一份实现(Reader 从这里 import)。
    全篇为纯文本短段(无标题、无代码块)，段数 ≥ 3 且每段最长行 ≤ 30 字。 */
export function isVerse(md: string): boolean {
  const blocks = splitBlocks(md)
  const hasNonPlain = blocks.some((b) => b.startsWith('```') || b.startsWith('>') || /^#{1,6}\s/.test(b))
  if (hasNonPlain || blocks.length < 3) return false
  return blocks.every((b) => b.split('\n').every((line) => line.trim().length <= 30))
}

/** 空行分段，并把标题行从所在段中单独切出。
    底本常见标题与正文之间不空行(如金刚经「### 第一 法会因由分」紧接经文)，
    若只按空行分段，整段会被判成标题、正文被吞进 <h3>；标题若不在段首则连 ### 一起当正文输出。
    围栏块整体跳过，其内容不做标题识别。 */
export function splitBlocks(md: string): string[] {
  const out: string[] = []
  for (const raw of md.split(/\n{2,}/)) {
    const b = raw.trim()
    if (!b) continue
    if (b.startsWith('```')) {
      out.push(b)
      continue
    }
    let buf: string[] = []
    for (const line of b.split('\n')) {
      if (/^#{1,6}\s/.test(line)) {
        if (buf.join('\n').trim()) out.push(buf.join('\n').trim())
        out.push(line.trim())
        buf = []
      } else {
        buf.push(line)
      }
    }
    if (buf.join('\n').trim()) out.push(buf.join('\n').trim())
  }
  return out
}

export function paragraphClass(bookId: string, block: string): string {
  // 唯识学专题用空行分段，颂内保留单换行。
  const keepLines = bookId.startsWith('buddha/weishi/') && block.includes('\n')
  return keepLines ? 'reader__text reader__text--lines' : 'reader__text'
}

// 《明史》立成表的单位行随栏题固定。只匹配已核过的单位组合，度率表从一策起。
function mingTableHeader(labels: string[], units: string[], first: string) {
  if (first === '一' && labels.join('|') === '入曆策|度率|入曆策|度率|入曆策|度率') {
    if (!units.every((unit, i) => unit === (i % 2 ? '百十度十分十秒十微十纖' : ''))) return null
  } else if (first === '初') {
    const pattern = units.join('|')
    const arc = labels.length === 6 && ['十度十分', '十度分'].includes(units[0]) &&
      units.slice(1).every(cell => cell === '十度十分十秒')
    const dayNight = labels[0] === '黃道積度' && labels[3] === '出入差刻分' &&
      pattern === '十度十分|十度十分十秒|百十度十分十秒|刻十分十秒|十刻十分十秒|十刻十分十秒'
    const sun = labels[0] === '積日' && labels[1] === '平立合差' &&
      pattern === '十日|分十秒十微|百十分十秒十微|萬千百十分十秒十微|度千百十分十秒'
    const twilight = labels[0] === '積日' && labels[1] === '冬至後晨分' &&
      pattern === '百十日|千百十分十秒|千百十分十秒|千百十分十秒|千百十分十秒'
    const moon = labels[0] === '限數' && labels[2] === '益分' &&
      pattern === '百十限|十日千百十分|十分十秒十微十纖|度十分十秒十微十纖|度十分十秒|度十分十秒'
    const planets = labels.join('|') === '入曆|損益率|盈縮積|行定度|行積度' &&
      /^策\|度十分十秒十微十纖\|十?度十分十秒十微十纖\|十度十分十秒十微十纖\|百十度十分十秒十微十纖$/.test(pattern)
    if (!(arc || dayNight || sun || twilight || moon || planets)) return null
  } else {
    return null
  }
  return labels.map((name, i) => units[i] ? `${name}〈${units[i]}〉` : name)
}

// 卷三十五、三十六的无栏题小表。首行也是数据，须核对整组宿次、日序或宫序。
function mingWithoutHeader(rows: string[][]) {
  const width = rows[0].length
  const cells = rows.flat()
  const initials = cells.map(s => s[0]).join('')
  const mansions = '箕斗牛女虛危室壁奎婁胃昴畢觜參井鬼柳星張翼軫角亢氐房心尾'
  if (width === 7 && rows.length === 4) {
    return (initials === mansions || initials === mansions.slice(4) + mansions.slice(0, 4)) &&
      cells.every(s => /^.[初○一二三四五六七八九十]+$/.test(s))
  }
  if (width === 3 && rows.length === 4) {
    return initials === '亥戌酉申未午巳辰卯寅丑子' &&
      cells.every(s => mansions.includes(s[1]) && s.includes('度'))
  }
  if (width !== 4) return false
  if (rows.length === 4) {
    return cells.join('|') === '經望|盈縮曆|盈縮差|遲疾曆|遲疾差|加減差|定望|入交汎分|定入遲疾曆|定限|定限行度|晨分|日出分|昏分|日入分|限數'
  }
  if (rows.length === 2) {
    return cells.filter((_, i) => i % 2 === 0).join('|') === '十七日|十六日|十五日|十四日' &&
      rows.every(r => r[1].includes('秒') && r[3].includes('秒'))
  }
  if (rows.length !== 7) return false
  if (initials === mansions) return cells.every(s => s.includes('度'))
  if (cells[0].startsWith('初日')) {
    const days = '初 一 二 三 四 五 六 七 八 九 十 十一 十二 十三 十四 十五 十六 十七 十八 十九 二十 二十一 二十二 二十三 二十四 二十五 二十六 二十七'.split(' ')
    return rows.every((row, i) => row.every((s, j) => s.startsWith(days[j * 7 + i] + '日') && s.includes('度')))
  }
  // 交宫积日钤每行两组，末行右半留空，末宫复归首宫。
  const reverse = cells[1].includes('退入')
  const cycle = reverse ? '卯辰巳午未申酉戌亥子丑寅卯' : '丑子亥戌酉申未午巳辰卯寅丑'
  return cells.slice(-2).every(s => !s) && cells.slice(0, -2).every((s, i) => i % 2
    ? s.endsWith((reverse ? '度退入' : '度入') + cycle[(i - 1) / 2])
    : mansions.includes(s[0]) && s.includes('日'))
}

/** 只识别完整等宽的史表，空格保留列位。残表仍按原文输出，避免错配。 */
export function historyTable(block: string, bookId: string) {
  if (!bookId.startsWith('history/') || !block.startsWith('|')) return null
  const lines = block.split('\n')
  if (lines.length < 2 || !lines.every(line => line.startsWith('|') && line.endsWith('|'))) return null
  const rows = lines.map(line => line.slice(1, -1).split('|').map(cell => cell.trim()))
  const width = rows[0].length
  if (width < 2 || !rows.every(row => row.length === width)) return null
  if (rows.length > 2 && rows[1].every(cell => /^-{3,}$/.test(cell))) {
    if (bookId === 'history/ming-shi' && rows.length > 3) {
      const header = mingTableHeader(rows[0], rows[2], rows[3][0])
      if (header) {
        // 太阴表八十四限起改用损分，保留原表的分界行。
        if (rows[0][2] === '益分' && rows.some(row => row.join('|') === '||損分|||')) {
          header[2] = `益分／損分〈${rows[2][2]}〉`
        }
        return { header, rows: rows.slice(3) }
      }
    }
    return { header: rows[0], rows: rows.slice(2) }
  }
  if (bookId === 'history/ming-shi' && mingWithoutHeader(rows)) {
    return { header: null, rows }
  }
  if (bookId === 'history/song-shi') {
    // 赤道、黄道过宫两表原无栏题。
    if (width === 4 && rows.every(row => row[0].endsWith('度'))) return { header: null, rows }
    // 宗室世系按辈次排十三栏。续表可从第二至第四栏起，首行的爵号、人名也是数据。
    if (width === 13 && rows.length >= 10 && rows[0].slice(0, 4).some(c => /[王公侯]/.test(c)) &&
        rows.every(row => row.some(Boolean))) {
      return { header: null, rows }
    }
  }
  // 《宋书》元嘉历限数、间数表每月一行，首行立春、雨水也是数据。
  if (bookId === 'history/song-shu' && width === 2 && rows.length === 12 &&
      rows.every(([jie, zhong]) => jie.includes('月節〈限數') && zhong.includes('月中〈限數'))) {
    return { header: null, rows }
  }
  // 《元史》卷五十六转定分表从一日直接起排，无栏题。
  if (bookId === 'history/yuan-shi' && width === 6 && rows.length === 28 &&
      rows[0][0] === '一日' && rows[27][0] === '二十八日' &&
      rows.every(row => row[0].endsWith('日') && /^[疾遲]/.test(row[3]) && /^[朓朒]/.test(row[5]))) {
    return { header: null, rows }
  }
  return null
}

export function mdToHtml(md: string, bookId = ''): string {
  const blocks = splitBlocks(md)
  const out: string[] = []
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i].trim()
    if (!b) continue
    const table = historyTable(b, bookId)
    if (table) {
      const head = table.header ? `<thead><tr>${table.header.map(c => `<th scope="col">${escapeHtml(c)}</th>`).join('')}</tr></thead>` : ''
      const body = table.rows.map(row => `<tr>${row.map(c => `<td>${escapeHtml(c)}</td>`).join('')}</tr>`).join('')
      out.push(`<div class="reader__table" role="region" aria-label="表格" tabindex="0"><table>${head}<tbody>${body}</tbody></table></div>`)
    } else if (b.startsWith('```')) {
      // 与 Reader 一致：闭合围栏后紧跟的余文(如「坤下坎上」)单独成段
      const m = /^```[a-z]*\n?([\s\S]*?)\n?```(?:\n([\s\S]*))?$/.exec(b)
      const pre = m ? m[1] : b.replace(/^```[a-z]*\n?/, '').replace(/```$/, '')
      out.push(`<pre class="reader__pre">${escapeHtml(pre)}</pre>`)
      const rest = m?.[2]?.trim()
      if (rest) out.push(`<p class="reader__text">${escapeHtml(rest)}</p>`)
    } else if (/^#{1,6}\s/.test(b)) {
      // 与 Reader 一致：##及以上为部级 h2，###及以下为节级 h3
      const part = /^#{1,2}\s/.test(b)
      const text = escapeHtml(b.replace(/^#{1,6}\s/, ''))
      out.push(part ? `<h2 class="reader__h reader__h--part">${text}</h2>` : `<h3 class="reader__h">${text}</h3>`)
    } else if (b.startsWith('> ')) {
      const quotes = [b]
      while (i + 1 < blocks.length && blocks[i + 1].trim().startsWith('> ')) quotes.push(blocks[++i].trim())
      const ps = quotes.map((q) => `<p>${escapeHtml(q.replace(/^>\s?/gm, ''))}</p>`).join('')
      out.push(`<blockquote class="reader__quote">${ps}</blockquote>`)
    } else {
      out.push(`<p class="${paragraphClass(bookId, b)}">${escapeHtml(b)}</p>`)
    }
  }
  return out.join('\n')
}

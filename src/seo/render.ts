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

/** 只识别完整等宽的史表，空格保留列位。残表仍按原文输出，避免错配。 */
export function historyTable(block: string, bookId: string) {
  if (!bookId.startsWith('history/') || !block.startsWith('|')) return null
  const lines = block.split('\n')
  if (lines.length < 2 || !lines.every(line => line.startsWith('|') && line.endsWith('|'))) return null
  const rows = lines.map(line => line.slice(1, -1).split('|').map(cell => cell.trim()))
  const width = rows[0].length
  if (width < 2 || !rows.every(row => row.length === width)) return null
  if (rows.length > 2 && rows[1].every(cell => /^-{3,}$/.test(cell))) {
    return { header: rows[0], rows: rows.slice(2) }
  }
  // 《宋史》赤道、黄道过宫两表原无栏题。
  if (bookId === 'history/song-shi' && width === 4 && rows.every(row => row[0].endsWith('度'))) {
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

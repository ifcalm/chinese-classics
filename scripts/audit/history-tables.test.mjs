// 在仓库根目录执行 node --experimental-strip-types --test scripts/audit/history-tables.test.mjs
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { historyTable, mdToHtml, splitBlocks } from '../../src/seo/render.ts'

const root = new URL('../../', import.meta.url)
const read = path => readFileSync(new URL(path, root), 'utf8')
const audit = JSON.parse(read('docs/audit/history/repairs.json'))
const round17 = JSON.parse(read('docs/audit/history/round17.json'))
const round18 = JSON.parse(read('docs/audit/history/round18.json'))
const round19 = JSON.parse(read('docs/audit/history/round19.json'))
const round20 = JSON.parse(read('docs/audit/history/round20.json'))
const round21 = JSON.parse(read('docs/audit/history/round21.json'))
const round22 = JSON.parse(read('docs/audit/history/round22.json'))
const round23 = JSON.parse(read('docs/audit/history/round23.json'))
const round24 = JSON.parse(read('docs/audit/history/round24.json'))
const round28 = JSON.parse(read('docs/audit/history/round28.json'))
const round29 = JSON.parse(read('docs/audit/history/round29.json'))

test('史表列位与校勘记录一致，空单元格也参与计数', () => {
  let count = 0
  const files = Object.assign({}, ...[audit, round17, round18, round19, round20, round21, round22, round23, round24, round28, round29].map(r => r.files))
  for (const [path, { tableRowsColumns }] of Object.entries(files)) {
    if (!tableRowsColumns) continue
    const book = path.split('/').slice(1, 3).join('/')
    const blocks = splitBlocks(read(path)).filter(block => block.startsWith('|'))
    assert.equal(blocks.length, tableRowsColumns.length, path)
    blocks.forEach((block, index) => {
      const table = historyTable(block, book)
      const [rows, columns] = tableRowsColumns[index]
      const where = path + ' 表 ' + (index + 1)
      assert.ok(table, where)
      assert.equal(table.rows.length, rows, where)
      assert.ok(table.rows.every(row => row.length === columns), where)
      const html = mdToHtml(block, book)
      assert.equal(html.match(/<td>/g)?.length, rows * columns, where)
      assert.equal(html.match(/<th scope="col">/g)?.length ?? 0, table.header ? columns : 0, where)
      count++
    })
  }
  assert.equal(count, 244)
})

test('宋书律表保留末行小分，历表小寒、大寒跨行的数值各归原列', () => {
  const book = 'history/song-shu'
  const tables = volume => splitBlocks(read(`base-data/${book}/001-030/song-shu-0${volume}.md`))
    .filter(block => block.startsWith('|'))
    .map(block => historyTable(block, book))
  const [pitch] = tables(11)
  const [limits, moon, stars] = tables(12)
  assert.equal(pitch.rows.at(-1)[2], '十七萬四千七百六十二〈三分之二，不足二千三百八十四，三分之一〉')
  assert.deepEqual(moon.header, ['', '月行遲疾度', '損益率', '盈縮積分', '月行分'])
  assert.equal(moon.rows.at(-1)[0], '周日')
  const terms = '冬至 小寒 大寒 立春 雨水 驚蟄 春分 清明 穀雨 立夏 小滿 芒種 夏至 小暑 大暑 立秋 處暑 白露 秋分 寒露 霜降 立冬 小雪 大雪'.split(' ')
  assert.deepEqual(limits.rows.map(row => row[0]), [terms.at(-1), ...terms.slice(0, -1)])
  assert.deepEqual(stars.rows.map(row => row[0].slice(0, 2)), terms)
  assert.deepEqual(stars.rows.slice(1, 3), [
    ['小寒〈十二月節〉', '女二〈少〉', '百一十三〈強〉', '丈二尺三寸', '四十五〈八分〉', '五十四〈二分〉', '婁六〈半強〉', '氐七〈強〉'],
    ['大寒〈十二月中〉', '虛五〈半弱〉', '百一十〈太弱〉', '丈一尺', '四十六〈八分〉', '五十三〈二分〉', '胃十一〈太強〉', '心〈半〉'],
  ])
})

test('晋书卷十八两表依各自起点列满二十四气，立春至穀雨无缺行或重行', () => {
  const text = read('base-data/history/jin-shu/001-030/jin-shu-018.md')
  const [limits, moon, stars, eclipses] = splitBlocks(text)
    .filter(block => block.startsWith('|'))
    .map(block => historyTable(block, 'history/jin-shu').rows)
  const terms = '冬至 小寒 大寒 立春 雨水 驚蟄 春分 清明 穀雨 立夏 小滿 芒種 夏至 小暑 大暑 立秋 處暑 白露 秋分 寒露 霜降 立冬 小雪 大雪'.split(' ')
  assert.deepEqual(limits.map(row => row[0]), [terms.at(-1), ...terms.slice(0, -1)])
  assert.deepEqual(stars.map(row => row[0].slice(0, 2)), terms)
  assert.deepEqual(stars.slice(3, 9).map(row => row[6]), [
    '尾七（半弱）', '箕半', '斗少', '斗十一（弱）', '斗二十一（半）', '斗六（半）',
  ])
  assert.equal(moon.at(-1)[0], '周日')
  assert.deepEqual(eclipses.at(-1), ['乾度歴', '五百三十八日', '十九蝕'])
})

test('宋史宗室世系保留首行爵号及空格，残行、短段和他书不套用', () => {
  const book = 'history/song-shi'
  let count = 0
  for (const [path, { tables }] of Object.entries(round24.files)) {
    if (!tables) continue
    const blocks = splitBlocks(read(path)).filter(block => block.startsWith('|'))
    blocks.forEach((block, index) => {
      const table = historyTable(block, book)
      assert.equal(table.header, null, path)
      const rows = block.split('\n')
      assert.deepEqual(table.rows[0], rows[0].split('|').slice(1, -1).map(s => s.trim()))
      assert.equal(table.rows.flat().filter(c => !c).length, tables[index].emptyCells, path)
      assert.equal(historyTable(block, 'history/yuan-shi'), null)
      assert.equal(historyTable(rows.slice(0, 9).join('\n'), book), null)
      rows[1] = rows[1].replace(/^\|[^|]*/, '')
      assert.equal(historyTable(rows.join('\n'), book), null)
      count++
    })
  }
  assert.equal(count, 36)
})

test('宋史卷二百二十至二百二十二各归本卷，分房和世次不串栏', () => {
  const tables = volume => splitBlocks(read(`base-data/history/song-shi/211-240/song-shi-${volume}.md`))
    .filter(block => block.startsWith('|')).map(block => historyTable(block, 'history/song-shi').rows)
  const [[a], [b], [c], [d]] = [220, 221, 222, 234].map(tables)
  assert.equal(a[969][9], '與櫳')
  assert.equal(a.at(-1)[6], '伯達')
  assert.equal(b[371][9], '與墓')
  assert.equal(b.at(-1)[4], '東頭供奉官令檄')
  assert.equal(c[377][9], '與瀚')
  assert.deepEqual(tables(233).map(rows => rows.length), [543, 146, 327, 81, 10, 29])
  assert.equal(d[803][10], '嗣瑃')
  assert.deepEqual(d[809].slice(8, 11), ['時㣽', '若宣', '嗣鍒'])
})

function mingBlocks(volume) {
  return splitBlocks(read(`base-data/history/ming-shi/031-060/ming-shi-0${volume}.md`))
    .filter(block => block.startsWith('|'))
}

test('明史宿次、月行和交宫小表不把首行当栏题，残表和其他书不套用', () => {
  const book = 'history/ming-shi'
  const a = mingBlocks(35)
  const b = mingBlocks(36)
  for (const block of [...a.slice(0, 5), a[6], b[0], b[6], b[8], b[10], b[12]]) {
    const table = historyTable(block, book)
    assert.equal(table.header, null)
    assert.equal(table.rows.length, block.split('\n').length)
    assert.equal(historyTable(block, 'history/yuan-shi'), null)
    assert.equal(historyTable(block.split('\n').slice(1).join('\n'), book), null)
  }
  assert.equal(historyTable(a[0].replace('虛', '危'), book), null)
  assert.equal(historyTable(a[4].replace('十四日', '十五日'), book), null)
  assert.equal(historyTable(b[12].replace('退入卯', '退入辰'), book), null)
  assert.equal(historyTable(a[5], book).rows[0][0], '初日')
  for (const i of [7, 9, 11]) {
    assert.deepEqual(historyTable(b[i], book).header.slice(2, 5), ['宿零分', '日分', '全日分'])
    assert.deepEqual(historyTable(b[i + 1], book).rows.at(-1).slice(2), ['', ''])
  }
  for (const block of b.slice(1, 6)) {
    const stops = historyTable(block, book).rows.filter(row => row[0].endsWith('留'))
    assert.equal(stops.length, 2)
    assert.ok(stops.every(row => row[1] && !row.slice(2).some(Boolean)))
  }
})

test('明史卷三十八的十三张表均保留正逆两行引数和首尾宫位', () => {
  const blocks = mingBlocks(38)
  assert.equal(blocks.length, 13)
  for (const block of blocks) {
    const { header, rows } = historyTable(block, 'history/ming-shi')
    assert.ok(rows.slice(0, -1).every(r => ['度', '分', '秒'].includes(r[2])))
    assert.equal(header[2], '順')
    assert.equal(rows.at(-1)[2], '逆')
    assert.deepEqual(header.slice(3, -1).reverse(), rows.at(-1).slice(3, -1))
    assert.deepEqual(rows.slice(0, -1).filter(r => r[0]).map(r => r[0]), ['初宮', '一宮', '二宮', '三宮', '四宮', '五宮'])
    assert.deepEqual(rows.filter(r => r.at(-1)).map(r => r.at(-1)), ['十一宮', '十宮', '九宮', '八宮', '七宮', '六宮'])
  }
})

test('明史卷三十九纬度表的度分配对，顺留第五宫没有错位，凌犯三表分别起排', () => {
  const tables = mingBlocks(39).map(b => historyTable(b, 'history/ming-shi'))
  for (const { header, rows } of tables.slice(0, 10)) {
    assert.equal(header[1], '自行定度')
    for (let i = 3; i < header.length - 1; i += 2) {
      assert.ok(header[i] && !header[i + 1])
      assert.deepEqual(rows[0].slice(i, i + 2), ['度', '分'])
      assert.ok(rows.slice(1).every(row => row[i + 1]))
    }
  }
  assert.deepEqual(tables[2].rows[6].slice(25, 27), ['', '二三'])
  assert.equal(tables[3].rows[12][24], '三三')
  assert.deepEqual(tables[13].rows[26].slice(0, 4), ['五', '○', '七', '○○'])
  assert.equal(tables[13].rows[26].at(-1), '○八')
  assert.deepEqual(tables.slice(-3).map(t => t.header[2]), ['辰初', '', '丑正'])
  for (const { rows } of tables.slice(-3)) {
    assert.equal(rows[0][1], '刻　分')
    assert.equal(rows[1][0], '午　後')
    assert.ok(rows.slice(3).every(r => /^度　?分$/.test(r[0])))
  }
  assert.deepEqual(tables.at(-1).rows.at(-1).slice(-4), ['七三○', '', '', ''])
})

const ming34 = splitBlocks(read('base-data/history/ming-shi/031-060/ming-shi-034.md'))
  .filter(block => block.startsWith('|'))

test('明史卷三十四日月立成表保留积日、晨昏配对和益损分界', () => {
  const [winter, summer, twilight, moon] = ming34.map(block => historyTable(block, 'history/ming-shi'))
  for (const [table, last] of [[winter, '八九'], [summer, '九四'], [twilight, '一八二'], [moon, '一六八']]) {
    assert.equal(table.rows[0][0], '初')
    assert.equal(table.rows.at(-1)[0], last)
  }
  assert.equal(winter.header[3], '盈積度〈萬千百十分十秒十微〉')
  assert.equal(summer.header[3], '縮積度〈萬千百十分十秒十微〉')
  assert.equal(winter.rows[0][3], '')
  assert.equal(summer.rows[0][3], '')
  assert.deepEqual(twilight.header.map(s => s.split('〈')[0]),
    ['積日', '冬至後晨分', '冬至後昏分', '夏至後晨分', '夏至後昏分'])
  assert.deepEqual(twilight.rows[0], ['初', '二六八一七○', '七三一八三○', '一八一八三○', '八一八一七○'])
  assert.ok(twilight.rows.every(row => row.every(Boolean)))
  assert.equal(moon.header[2], '益分／損分〈十分十秒十微十纖〉')
  assert.deepEqual(moon.rows.slice(83, 86).map(r => r[0]), ['八三', '', '八四'])
  assert.deepEqual(moon.rows[84], ['', '', '損分', '', '', ''])
  assert.deepEqual(moon.rows.at(-1), ['一六八', '一三七七七三', '', '', '', ''])
})

test('明史五星度率十一策及各星盈缩两组齐全，火星首格没有断行', () => {
  const book = 'history/ming-shi'
  const [rates, ...planets] = ming34.slice(4).map(block => historyTable(block, book))
  assert.deepEqual(rates.header, Array(3).fill(['入曆策', '度率〈百十度十分十秒十微十纖〉']).flat())
  assert.deepEqual(rates.rows.flatMap(row => [row[0], row[2], row[4]]),
    ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '一一', ''])
  assert.deepEqual(rates.rows.at(-1).slice(-2), ['', ''])
  const cycle = '初 一 二 三 四 五 六 七 八 九 十 十一'.split(' ')
  for (const [i, { header, rows }] of planets.entries()) {
    assert.equal(header[2], i === 1 ? '盈縮積〈十度十分十秒十微十纖〉' : '盈縮積〈度十分十秒十微十纖〉')
    assert.deepEqual(rows.map(row => row[0]), [...cycle, ...cycle])
    assert.match(rows[0][2], /^盈/)
    assert.match(rows[12][2], /^縮/)
    assert.equal(rows.at(-1)[4], '三六五二五七五○○○○')
  }
  assert.equal(planets[1].rows[0][1], '益一一五八○三九三三四')
  assert.equal(historyTable(ming34[6].replace('策 | 度', '策 | 十度'), book).rows[0][0], '策')
  assert.equal(historyTable(ming34[6], 'history/yuan-shi').rows[0][0], '策')
})

const ming33 = splitBlocks(read('base-data/history/ming-shi/031-060/ming-shi-033.md'))
  .filter(block => block.startsWith('|'))

test('明史卷三十三日月五星表按段排列，保留差值栏末尾空位', () => {
  const tables = ming33.slice(0, -1).map(block => historyTable(block, 'history/ming-shi'))
  assert.equal(tables.length, 25)
  for (const { header, rows } of tables) {
    assert.equal(header[0], '')
    assert.deepEqual(rows.map(row => row[0]), [...'一二三四五六七八'].slice(0, rows.length).map(n => '第' + n + '段'))
    if (header.length === 4) {
      assert.equal(rows.at(-2)[3], '')
      assert.notEqual(rows.at(-2)[2], '')
      assert.deepEqual(rows.at(-1).slice(2), ['', ''])
    }
  }
  assert.deepEqual(tables[5].header, ['', '限平差', '一差', '二差'])
  assert.deepEqual(tables[16].header, ['', '汎平較', '汎立較'])
  assert.deepEqual(tables[16].rows.at(-1), ['第七段', '二分五○七五七六五六二五', ''])
})

test('明史昼夜表按冬夏对栏，逐行承接省写的整数位，昼夜合百刻', () => {
  const book = 'history/ming-shi'
  const block = ming33.at(-1)
  const { header, rows } = historyTable(block, book)
  assert.deepEqual(header, [
    '黃道積度〈十度十分〉', '出入半弧背〈十度十分十秒〉', '日行百刻度〈百十度十分十秒〉',
    '出入差刻分〈刻十分十秒〉', '冬至前後晝、夏至前後夜〈十刻十分十秒〉', '冬至前後夜、夏至前後晝〈十刻十分十秒〉',
  ])
  assert.equal(rows[0][0], '初')
  assert.deepEqual(rows.at(-1), ['九一三一', '○○○○', '三六六二五○○', '○○○○', '五○○○○○', '五○○○○○'])
  assert.deepEqual([77, 80, 83].map(i => rows[i][3]), ['〔二〕八四六', '〔○〕一四六', '〔七〕四四九'])
  let pair = ['', '']
  for (const row of rows) {
    pair = row.slice(4).map((s, i) => pair[i].slice(0, 6 - s.length) + s)
    assert.ok(pair.every(s => /^[○一二三四五六七八九]{6}$/.test(s)))
    const [day, night] = pair.map(s => Number([...s].map(c => '○一二三四五六七八九'.indexOf(c)).join('')))
    assert.equal(day + night, 1000000, row[0])
    if (row[0] === '四四') assert.deepEqual([day, night], [417250, 582750])
  }
  assert.equal(historyTable(block.replace('百十度十分十秒', '十度十分十秒'), book).rows[0][0], '十度十分')
  assert.equal(historyTable(block, 'history/yuan-shi').rows[0][0], '十度十分')
})

test('明史星表保留十二宫续行，黄赤宿度及宫界按赤道、黄道配对', () => {
  const book = 'history/ming-shi'
  const [stars, mansions, boundaries] = splitBlocks(read(`base-data/${book}/001-030/ming-shi-025.md`))
    .filter(block => block.startsWith('|'))
    .map(block => historyTable(block, book))
  assert.equal(stars.header[4], '赤道經度〈從春分起算〉')
  assert.deepEqual(stars.rows.map(row => row[0]).filter(Boolean),
    '降婁 大梁 實沈 鶉首 鶉火 鶉尾 壽星 大火 析木 星紀 玄枵 娵訾'.split(' '))
  assert.deepEqual(stars.rows[1].slice(0, 2), ['', '壁宿二'])
  assert.deepEqual(mansions.header, ['赤道宿度〈周天三百六十度，每度六十分。黃道同。〉', '黃道宿度'])
  // 依本卷「黃赤宿度」原表，參在觜前。
  assert.equal(mansions.rows.map(row => row[0][0]).join(''), '角亢氐房心尾箕斗牛女虛危室壁奎婁胃昴畢參觜井鬼柳星張翼軫')
  assert.deepEqual(boundaries.header, ['赤道交宮宿度', '黃道交宮宿度'])
  for (const [red, yellow] of boundaries.rows) assert.equal(red.slice(-4), yellow.slice(-4))
  assert.deepEqual(boundaries.rows.at(-1), ['心，初度二十二分，入析木。', '房，二度一十二分，入析木。'])
})

test('明史立成表的单位随栏题显示，初行及度率不丢失', () => {
  const book = 'history/ming-shi'
  const blocks = splitBlocks(read(`base-data/${book}/031-060/ming-shi-032.md`))
    .filter(block => block.startsWith('|'))
  const tables = blocks.map(block => historyTable(block, book))
  for (const [i, { header, rows }] of tables.entries()) {
    assert.equal(header[0], i === 2 ? '黃道積度〈十度分〉' : '至後黃分後赤道積度〈十度十分〉')
    assert.ok(header.slice(1).every(label => label.endsWith('〈十度十分十秒〉')))
    assert.equal(rows[0][0], '初')
    assert.equal(rows.at(-1)[0], '一三一')
    assert.match(mdToHtml(blocks[i], book), /<tbody><tr><td>初<\/td>/)
  }
  assert.deepEqual(tables[0].rows[0], ['初', '', '', '', '', ''])
  assert.deepEqual(tables[1].rows[0], ['初', '', '', '', '一○八六五', ''])
  assert.equal(tables[2].rows[0][1], '○四八四八二')
  assert.equal(historyTable(blocks[0], 'history/song-shi').rows[0][0], '十度十分')
  assert.equal(historyTable(blocks[0].replace('十度十分十秒', '十分'), book).rows[0][0], '十度十分')
})

test('元史二十四气各有二十四行，转定分表保留一日至二十八日', () => {
  const book = 'history/yuan-shi'
  const blocks = splitBlocks(read(`base-data/${book}/031-060/yuan-shi-056.md`))
    .filter(block => block.startsWith('|'))
  for (const block of blocks.slice(0, 4)) {
    const { header, rows } = historyTable(block, book)
    assert.ok(header)
    assert.match(rows[0][0], /^冬至/)
    assert.match(rows.at(-1)[0], /^大雪/)
  }
  const motion = blocks[4]
  const { header, rows } = historyTable(motion, book)
  assert.equal(header, null)
  assert.deepEqual(rows[0], ['一日', '一千四百六十八', '度初', '疾初', '益五百一十三', '朓初'])
  assert.equal(rows[6][4], '〈初益四十三〉 〈末損四〉')
  assert.equal(rows[15][5], '朒六百二十二')
  assert.equal(rows[18][5], '朒一千七百八十八')
  assert.equal(rows.at(-1)[0], '二十八日')
  assert.equal(historyTable(motion, 'history/song-shu'), null)
  assert.equal(historyTable(motion.split('\n').slice(1).join('\n'), book), null)
  assert.equal(historyTable(motion.replace('疾初', '度初'), book), null)
})

test('元史五星的段目、策数各有栏题，晨留和夕留的空格保留', () => {
  const book = 'history/yuan-shi'
  const tables = splitBlocks(read(`base-data/${book}/031-060/yuan-shi-057.md`))
    .filter(block => block.startsWith('|'))
    .map(block => historyTable(block, book))
  assert.equal(tables.length, 10)
  for (let i = 0; i < tables.length; i += 2) {
    const phase = tables[i]
    const cycle = tables[i + 1]
    assert.deepEqual(phase.header, ['段目', '段日', '平度', '限度', '初行率'])
    assert.equal(phase.rows[0][0], '合伏')
    for (const name of ['晨留', '夕留']) {
      assert.deepEqual(phase.rows.find(row => row[0] === name)?.slice(2), ['', '', ''])
    }
    assert.deepEqual(cycle.header, ['策數', '損益率', '盈積度', '損益率', '縮積度'])
    assert.deepEqual(cycle.rows.map(row => row[0]), '一 二 三 四 五 六 七 八 九 十 十一 十二'.split(' '))
  }
})

test('宋书卷十三节气表不吞首行，周日列差留空，差法夹注完整', () => {
  const book = 'history/song-shu'
  const blocks = splitBlocks(read(`base-data/${book}/001-030/song-shu-013.md`))
    .filter(block => block.startsWith('|'))
  const [terms, motion, seasons, planets, yinYang, laterMotion, laterYinYang, laterSeasons] =
    blocks.map(block => historyTable(block, book))
  assert.equal(terms.header, null)
  assert.deepEqual(terms.rows[0], ['立春正月節〈限數一百九十四　間數一百九十〉', '雨水正月中〈限數一百八十六　間數一百八十二〉'])
  assert.match(terms.rows.at(-1)[1], /^大寒十二月中/)
  assert.deepEqual(motion.header.slice(-2), ['列差', '差法'])
  assert.deepEqual(motion.rows.at(-1).slice(-2), ['', '二百六十〈定意差法二千三百九〉'])
  assert.deepEqual(planets.rows.map(row => row[0]), ['木', '火', '土', '金', '水'])
  assert.equal(seasons.rows[0][0], '雨水')
  assert.equal(laterSeasons.rows[0][0], '冬至')
  assert.match(yinYang.rows.at(-1)[0], /^分日/)
  assert.equal(laterYinYang.rows.at(-1)[0], '十四日')
  assert.equal(laterMotion.rows[19][4], '四千七百九')

  // 缺行、错栏或其他书中的相似文本不触发无栏题特例。
  assert.equal(historyTable(blocks[0].split('\n').slice(1).join('\n'), book), null)
  assert.equal(historyTable(blocks[0].replace('雨水正月中', '雨水正月節'), book), null)
  assert.equal(historyTable(blocks[0], 'history/song-shi'), null)
})

test('辽史卷四十二按原栏分开行分、漏刻和中星度，标出差法补文', () => {
  const book = 'history/liao-shi'
  const [motion, shadow] = splitBlocks(read(`base-data/${book}/031-060/liao-shi-042.md`))
    .filter(block => block.startsWith('|'))
    .map(block => historyTable(block, book))
  assert.deepEqual(motion.rows[19], ['二十日', '十三〈一〉', '益〈十九〉', '縮〈七百三十一萬六千六百八〉', '〔四千七百九〕'])
  assert.equal(motion.rows[1][3], '盈〈百八十四萬二千三百一十六〉')
  assert.deepEqual(shadow.header, ['二十四氣', '日中景', '晝漏刻', '夜漏刻', '昬中星度', '明中星度'])
  assert.ok(shadow.rows.every(row => row.every(Boolean)))
  assert.equal(shadow.rows[4][2], '五十〈五〉')
  assert.equal(shadow.rows[12][1], '〈一尺五寸〉')
  assert.deepEqual(shadow.rows[13].slice(2), ['六十四〈八分〉', '三十五〈一〉', '百一十九〈四〉', '二百四十七〈一〉'])
  assert.equal(shadow.rows.at(-1)[5], '二百八十二〈六〉')
})

test('辽史闰考、朔考保留缺月、异说和每年四季的位置', () => {
  const book = 'history/liao-shi'
  function readTable(volume, header, height) {
    const md = read(`base-data/${book}/031-060/liao-shi-0${volume}.md`)
    const blocks = splitBlocks(md).filter(block => block.startsWith('|'))
    assert.equal(blocks.length, 1)
    const { rows, header: actual } = historyTable(blocks[0], book)
    assert.deepEqual(actual, header)
    assert.equal(rows.length, height)
    assert.equal(mdToHtml(md, book).match(/<td>/g)?.length, height * header.length)
    return rows
  }

  const leap = readTable(43, '年 正 二 三 四 五 六 七 八 九 十 十一 十二'.split(' '), 72)
  assert.equal(leap[0][6], '閏〈耶律儼　陳大任〉')
  assert.deepEqual(leap[9], ['〈缺再閏〉穆宗應曆三年', ...Array(12).fill('')])
  assert.deepEqual(leap[27].slice(11), ['閏〈儼　大任〉', '宋閏〈異〉'])
  assert.equal(leap.at(-1)[3], '閏〈儼　大任　宋〉')

  const months = readTable(44, ['年', '孟月朔', '仲月朔', '季月朔'], 219 * 4)
  months.forEach(([year], i) => assert.equal(Boolean(year), i % 4 === 0, `第 ${i + 1} 行`))
  assert.deepEqual(months[1], ['', '丁未〈耶律儼〉', '梁丁丑', ''])
  assert.equal(months[25][3], '壬申〈儼　梁庚寅，誤。〉')
  assert.deepEqual(months.at(-1), ['', '宋戊戌', '宋戊辰', '宋戊戌'])
  // 會同二年两卷所记闰月不同。
  assert.equal(leap[6][5], '閏〈儼　大任　晉〉')
  assert.equal(months[(939 - 907) * 4][0], '二年〈閏七月　儼大任晉〉')
})

test('史部以外的竖线和残表仍走纯文本渲染，表内标签仅显示文字', () => {
  const md = '| 甲 | 乙 |\n| --- | --- |\n| <br> |  |'
  assert.match(mdToHtml(md, 'history/test'), /<td>&lt;br&gt;<\/td><td><\/td>/)
  assert.equal(historyTable(md, 'other/test'), null)
  assert.equal(historyTable(md + '\n| 甲 |', 'history/test'), null)
  assert.equal(historyTable('| 甲 | 乙 |\n| 丙 | 丁 |', 'history/test'), null)
})

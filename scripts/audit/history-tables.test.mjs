// 在仓库根目录执行 node --experimental-strip-types --test scripts/audit/history-tables.test.mjs
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { historyTable, mdToHtml, splitBlocks } from '../../src/seo/render.ts'

const root = new URL('../../', import.meta.url)
const read = path => readFileSync(new URL(path, root), 'utf8')
const audit = JSON.parse(read('docs/audit/history/repairs.json'))
const round17 = JSON.parse(read('docs/audit/history/round17.json'))

test('史表列位与校勘记录一致，空单元格也参与计数', () => {
  let count = 0
  for (const [path, { tableRowsColumns }] of Object.entries({ ...audit.files, ...round17.files })) {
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
  assert.equal(count, 79)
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

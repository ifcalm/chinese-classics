// 在仓库根目录执行 node --experimental-strip-types --test scripts/audit/history-tables.test.mjs
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { historyTable, mdToHtml, splitBlocks } from '../../src/seo/render.ts'

const root = new URL('../../', import.meta.url)
const read = path => readFileSync(new URL(path, root), 'utf8')
const audit = JSON.parse(read('docs/audit/history/repairs.json'))

test('史表列位与校勘记录一致，空单元格也参与计数', () => {
  let count = 0
  for (const [path, { tableRowsColumns }] of Object.entries(audit.files)) {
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

test('史部以外的竖线和残表仍走纯文本渲染，表内标签仅显示文字', () => {
  const md = '| 甲 | 乙 |\n| --- | --- |\n| <br> |  |'
  assert.match(mdToHtml(md, 'history/test'), /<td>&lt;br&gt;<\/td><td><\/td>/)
  assert.equal(historyTable(md, 'other/test'), null)
  assert.equal(historyTable(md + '\n| 甲 |', 'history/test'), null)
  assert.equal(historyTable('| 甲 | 乙 |\n| 丙 | 丁 |', 'history/test'), null)
})

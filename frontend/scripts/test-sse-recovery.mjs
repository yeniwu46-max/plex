import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import vm from 'node:vm'
import ts from 'typescript'

function load(fetch) {
  const source = readFileSync(new URL('../src/api/sse.ts', import.meta.url), 'utf8').replaceAll('import.meta.env', '({})')
  const code = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS } }).outputText
  const exports = {}
  vm.runInNewContext(code, { exports, fetch, TextDecoder, localStorage: { getItem: () => null },
    require: () => ({ storageKeys: { access: 'token' } }),
  })
  return exports.postSseStream
}

const frame = event => new TextEncoder().encode(`data: ${JSON.stringify(event)}\n\n`)
const response = stream => new Response(stream, { headers: { 'content-type': 'text/event-stream' } })

test('early completion rejects the actual server error instead of resolving null', async () => {
  let cancelled = false
  const stream = new ReadableStream({ start(c) { c.enqueue(frame({ type: 'error', message: '模型暂时不可用' })) }, cancel() { cancelled = true } })
  const call = load(async () => response(stream))
  await assert.rejects(call('/chat', {}, { settleOnDone: true }), /模型暂时不可用/)
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(cancelled, true)
})

test('disconnect before done rejects for both stream modes', async () => {
  for (const settleOnDone of [true, false]) {
    const call = load(async () => response(new ReadableStream({ start(c) { c.enqueue(frame({ type: 'stage' })); c.close() } })))
    await assert.rejects(call('/chat', {}, { settleOnDone }), /对话流意外结束/)
  }
})

test('transport failure before done reaches the caller', async () => {
  const call = load(async () => response(new ReadableStream({ start(c) { c.error(new Error('connection reset')) } })))
  await assert.rejects(call('/chat', {}, { settleOnDone: true }), /connection reset/)
})

test('done resolves immediately while late illustration is delivered', async () => {
  let controller
  const illustrations = []
  const call = load(async () => response(new ReadableStream({ start(c) { controller = c; c.enqueue(frame({ type: 'done', reply: '完成' })) } })))
  const result = await call('/chat', {}, { settleOnDone: true, onIllustration: i => illustrations.push(i) })
  assert.equal(result.reply, '完成')
  controller.enqueue(frame({ type: 'illustration', illustration: { url: '/image.png' } }))
  controller.close()
  await new Promise(resolve => setImmediate(resolve))
  assert.equal(illustrations[0].url, '/image.png')
})

test('HTML gateway timeout produces a readable error', async () => {
  const call = load(async () => new Response('<h1>504 Gateway Timeout</h1>', { status: 504 }))
  await assert.rejects(call('/chat', {}, { settleOnDone: true }), /服务响应超时/)
})

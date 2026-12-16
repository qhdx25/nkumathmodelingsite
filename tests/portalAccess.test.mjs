import assert from 'node:assert/strict'
import test from 'node:test'

import { installPortalNavigation } from '../assets/portalAccess.js'

test('the official site hands OA links to the independent admin application', () => {
  let clickHandler
  let removed = false
  const assigned = []

  globalThis.document = {
    addEventListener(name, handler) {
      if (name === 'click') clickHandler = handler
    },
    removeEventListener(name, handler) {
      if (name === 'click' && handler === clickHandler) removed = true
    },
  }
  globalThis.window = {
    location: {
      href: 'http://example.test/',
      origin: 'http://example.test',
      assign(url) {
        assigned.push(url)
      },
    },
  }

  const remove = installPortalNavigation()
  let prevented = false
  let stopped = false
  clickHandler({
    defaultPrevented: false,
    button: 0,
    metaKey: false,
    ctrlKey: false,
    shiftKey: false,
    altKey: false,
    target: {
      closest(selector) {
        assert.equal(selector, 'a[href]')
        return { href: 'http://example.test/admin' }
      },
    },
    preventDefault() {
      prevented = true
    },
    stopPropagation() {
      stopped = true
    },
  })

  assert.equal(prevented, true)
  assert.equal(stopped, true)
  assert.deepEqual(assigned, ['/admin/'])
  remove()
  assert.equal(removed, true)
})

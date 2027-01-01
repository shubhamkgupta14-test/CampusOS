// @vitest-environment jsdom
import { cleanup, render } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { Modal } from './Modal'
afterEach(cleanup)
it('freezes the page until the last nested modal closes and restores prior styles',()=>{
 document.body.style.overflow='auto';document.documentElement.style.overflow='auto'
 const first=render(<Modal open title="First" onClose={vi.fn()}>Details</Modal>)
 const second=render(<Modal open title="Confirm" onClose={vi.fn()}>Confirm</Modal>)
 expect(document.body.style.overflow).toBe('hidden')
 expect(document.documentElement.style.overflow).toBe('hidden')
 first.unmount()
 expect(document.body.style.overflow).toBe('hidden')
 second.unmount()
 expect(document.body.style.overflow).toBe('auto')
 expect(document.documentElement.style.overflow).toBe('auto')
})

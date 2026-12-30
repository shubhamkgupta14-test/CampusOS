// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { Dropdown } from './Dropdown'
afterEach(cleanup)
it('uses a div listbox, supports keyboard selection and closes outside',()=>{
 const change=vi.fn()
 render(<Dropdown aria-label="Class" value="5" onChange={change}><option value="5">5 A</option><option value="6">6 B</option></Dropdown>)
 const control=screen.getByRole('combobox',{name:'Class'})
 expect(document.querySelector('select')).toBeNull()
 fireEvent.keyDown(control,{key:'ArrowDown'})
 expect(screen.getByRole('listbox').tagName).toBe('DIV')
 fireEvent.keyDown(control,{key:'Enter'})
 expect(change.mock.calls[0][0].target.value).toBe('6')
 expect(screen.queryByRole('listbox')).toBeNull()
 fireEvent.click(control)
 fireEvent.pointerDown(document.body)
 expect(screen.queryByRole('listbox')).toBeNull()
})

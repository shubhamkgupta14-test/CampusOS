// @vitest-environment jsdom
import {cleanup,render,screen} from '@testing-library/react'
import {afterEach,expect,it} from 'vitest'
import {FieldLabel} from './FieldLabel'
import {Dropdown} from './Dropdown'
afterEach(cleanup)
it('marks required nested inputs without changing their accessible names',()=>{
 const {container}=render(<FieldLabel>Guardian phone<div><input required/></div></FieldLabel>)
 expect(screen.getByRole('textbox',{name:'Guardian phone'})).toBeTruthy()
 expect(container.querySelectorAll('[data-required-marker]')).toHaveLength(1)
})
it('keeps optional, disabled, and already marked fields consistent',()=>{
 const {container}=render(<><FieldLabel>Mother Aadhaar<input/></FieldLabel><FieldLabel>Disabled<input required disabled/></FieldLabel><FieldLabel>Already *<input required/></FieldLabel></>)
 expect(container.querySelectorAll('[data-required-marker]')).toHaveLength(1)
 expect(container.querySelector('[data-required-marker]')?.className).toContain('text-rose-600')
 expect(screen.getByLabelText('Mother Aadhaar')).toBeTruthy()
})

it('normalizes existing plain and nested asterisks to red without duplicating them',()=>{
 const {container}=render(<><FieldLabel>Father name *<input required/></FieldLabel><FieldLabel><span>Emergency contact *</span><input required/></FieldLabel></>)
 const markers=[...container.querySelectorAll('[data-required-marker]')]
 expect(markers).toHaveLength(2)
 expect(markers.every(marker=>marker.className.includes('text-rose-600'))).toBe(true)
 expect(container.textContent?.match(/\*/g)).toHaveLength(2)
 expect(screen.getByLabelText('Father name *')).toBeTruthy()
})

it('leaves dropdown option text and values untouched',()=>{
 render(<FieldLabel>Subject<Dropdown defaultValue="Math*"><option>Math*</option></Dropdown></FieldLabel>)
 expect(screen.getByRole('combobox',{name:'Subject'}).getAttribute('data-value')).toBe('Math*')
 expect(screen.getByRole('combobox',{name:'Subject'}).textContent).toContain('Math*')
})

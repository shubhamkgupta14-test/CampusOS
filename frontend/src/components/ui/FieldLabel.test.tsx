// @vitest-environment jsdom
import {cleanup,render,screen} from '@testing-library/react'
import {afterEach,expect,it} from 'vitest'
import {FieldLabel} from './FieldLabel'
afterEach(cleanup)
it('marks required nested inputs without changing their accessible names',()=>{
 const {container}=render(<FieldLabel>Guardian phone<div><input required/></div></FieldLabel>)
 expect(screen.getByRole('textbox',{name:'Guardian phone'})).toBeTruthy()
 expect(container.querySelectorAll('[data-required-marker]')).toHaveLength(1)
})
it('keeps optional, disabled, and already marked fields consistent',()=>{
 const {container}=render(<><FieldLabel>Mother Aadhaar<input/></FieldLabel><FieldLabel>Disabled<input required disabled/></FieldLabel><FieldLabel>Already *<input required/></FieldLabel></>)
 expect(container.querySelector('[data-required-marker]')).toBeNull()
 expect(screen.getByLabelText('Mother Aadhaar')).toBeTruthy()
})

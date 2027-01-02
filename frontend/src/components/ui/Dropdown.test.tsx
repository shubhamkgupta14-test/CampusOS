// @vitest-environment jsdom
import { useLayoutEffect } from 'react'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { Dropdown } from './Dropdown'
afterEach(()=>{cleanup();vi.restoreAllMocks()})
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


it('never exposes the unpositioned portal before its first visible frame',()=>{
 vi.spyOn(HTMLElement.prototype,'getBoundingClientRect').mockReturnValue({x:180,y:220,left:180,top:220,right:400,bottom:260,width:220,height:40,toJSON:()=>({})})
 const firstCommit:Array<{visibility:string;left:string;top:string}>=[]
 function FirstCommitOption(){useLayoutEffect(()=>{const menu=document.querySelector<HTMLElement>('[role="listbox"]');if(menu)firstCommit.push({visibility:menu.style.visibility,left:menu.style.left,top:menu.style.top})},[]);return <>Class 5</>}
 render(<Dropdown aria-label="Class" value="5"><option value="5"><FirstCommitOption/></option><option value="6">Class 6</option></Dropdown>)
 fireEvent.click(screen.getByRole('combobox'))
 const menu=screen.getByRole('listbox')
 expect(firstCommit).toEqual([{visibility:'hidden',left:'',top:''}])
 expect(menu.style.visibility).toBe('');expect(menu.style.left).toBe('180px');expect(menu.style.top).toBe('266px')
 fireEvent.click(screen.getByRole('combobox'));fireEvent.click(screen.getByRole('combobox'))
 expect(firstCommit).toHaveLength(2);expect(firstCommit[1].visibility).toBe('hidden');expect(screen.getByRole('listbox').style.left).toBe('180px')
})
it('keeps keyboard scrolling inside the options list without scrolling the page',()=>{
 const scrollIntoView=vi.fn();const previous=HTMLElement.prototype.scrollIntoView
 Object.defineProperty(HTMLElement.prototype,'scrollIntoView',{configurable:true,value:scrollIntoView})
 try{
  render(<Dropdown aria-label="Class" value="1">{Array.from({length:12},(_,i)=><option key={i} value={String(i+1)}>Class {i+1}</option>)}</Dropdown>)
  fireEvent.click(screen.getByRole('combobox'));const menu=screen.getByRole('listbox')
  Object.defineProperty(menu,'clientHeight',{configurable:true,value:80})
  screen.getAllByRole('option').forEach((option,i)=>{Object.defineProperty(option,'offsetTop',{configurable:true,value:i*40});Object.defineProperty(option,'offsetHeight',{configurable:true,value:40})})
  fireEvent.keyDown(screen.getByRole('combobox'),{key:'End'});expect(menu.scrollTop).toBe(400);expect(scrollIntoView).not.toHaveBeenCalled()
  fireEvent.keyDown(screen.getByRole('combobox'),{key:'Home'});expect(menu.scrollTop).toBe(0)
 }finally{Object.defineProperty(HTMLElement.prototype,'scrollIntoView',{configurable:true,value:previous})}
})

it('searches recipient options by name or identity code',()=>{
 const changed=vi.fn()
 render(<Dropdown searchable value="" onChange={changed} aria-label="Recipient"><option value="">Select recipient</option><option value="one">Aarav / RDHS-S-0001</option><option value="two">Ananya / RDHS-S-0002</option></Dropdown>)
 fireEvent.click(screen.getByRole('combobox',{name:'Recipient'}))
 fireEvent.change(screen.getByRole('textbox',{name:'Search options'}),{target:{value:'0002'}})
 expect(screen.queryByRole('option',{name:'Aarav / RDHS-S-0001'})).toBeNull()
 fireEvent.click(screen.getByRole('option',{name:'Ananya / RDHS-S-0002'}))
 expect(changed.mock.calls[0][0].target.value).toBe('two')
 expect(screen.queryByRole('listbox')).toBeNull()
})

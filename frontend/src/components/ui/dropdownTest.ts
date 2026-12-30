import { fireEvent, screen } from '@testing-library/react'
export function chooseDropdown(element: HTMLElement, value: string) {
 fireEvent.click(element)
 const option=screen.getAllByRole('option').find(o=>o.getAttribute('data-value')===value)
 if(!option) throw new Error(`Missing dropdown option: ${value}`)
 fireEvent.click(option)
}

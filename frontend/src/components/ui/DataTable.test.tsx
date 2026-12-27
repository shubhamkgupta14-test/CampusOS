// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { DataTable } from './DataTable'

afterEach(cleanup)
const rows = Array.from({ length: 31 }, (_, index) => ({ id: String(index + 1), name: `Student ${index + 1}`, status: index % 2 ? 'ACTIVE' : 'INACTIVE' }))
const columns = [{ key: 'name', label: 'Name' }, { key: 'status', label: 'Status' }]
function dataRows() { return within(screen.getByRole('table')).getAllByRole('row').slice(1) }

describe('paginated record lists', () => {
  it('navigates all records and offers 10, 25, 50 and 100 records per page', () => {
    render(<DataTable rows={rows} columns={columns} />)
    expect(dataRows()).toHaveLength(10)
    expect(screen.getByText('1–10 of 31 records')).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Previous page' }) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }))
    expect(screen.getByText('Student 11')).toBeTruthy()
    expect(screen.queryByText('Student 1')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Last page' }))
    expect(dataRows()).toHaveLength(1)
    expect(screen.getByText('31–31 of 31 records')).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Next page' }) as HTMLButtonElement).disabled).toBe(true)
    const size = screen.getByRole('combobox', { name: 'Records per page' })
    expect(within(size).getAllByRole('option').map((option) => option.textContent)).toEqual(['10', '25', '50', '100'])
    fireEvent.change(size, { target: { value: '25' } })
    expect(dataRows()).toHaveLength(25)
    expect(screen.getByText('Page 1 of 2')).toBeTruthy()
    fireEvent.change(size, { target: { value: '50' } })
    expect(dataRows()).toHaveLength(31)
    fireEvent.change(size, { target: { value: '100' } })
    expect(dataRows()).toHaveLength(31)
  })

  it('searches, filters and sorts the full dataset before paging and resets to page one', () => {
    render(<DataTable rows={rows} columns={columns} />)
    fireEvent.click(screen.getByRole('button', { name: 'Last page' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Search records' }), { target: { value: 'Student 30' } })
    expect(screen.getByText('Student 30')).toBeTruthy()
    expect(screen.getByText('1–1 of 1 records')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Clear' }))
    fireEvent.click(screen.getByRole('button', { name: 'Last page' }))
    fireEvent.change(screen.getByRole('combobox', { name: 'Filter by Status' }), { target: { value: 'ACTIVE' } })
    expect(screen.getByText('1–10 of 15 records')).toBeTruthy()
    expect(screen.queryByText('Student 1')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Clear' }))
    fireEvent.click(screen.getByRole('button', { name: 'Name' }))
    fireEvent.click(screen.getByRole('button', { name: 'Last page' }))
    fireEvent.click(screen.getByRole('button', { name: 'Name' }))
    expect(dataRows()[0].textContent).toContain('Student 31')
    expect(screen.getByText('Page 1 of 4')).toBeTruthy()
  })

  it('clamps the page after deletion and resets for an external session filter', () => {
    const view = render(<DataTable rows={rows.slice(0, 21)} columns={columns} paginationKey="session-one" />)
    fireEvent.click(screen.getByRole('button', { name: 'Last page' }))
    view.rerender(<DataTable rows={rows.slice(0, 20)} columns={columns} paginationKey="session-one" />)
    expect(screen.getByText('Page 2 of 2')).toBeTruthy()
    expect(screen.getByText('11–20 of 20 records')).toBeTruthy()
    view.rerender(<DataTable rows={rows.slice(0, 20)} columns={columns} paginationKey="session-two" />)
    expect(screen.getByText('Page 1 of 2')).toBeTruthy()
    view.rerender(<DataTable rows={[]} columns={columns} paginationKey="session-two" />)
    expect(screen.getByText('0–0 of 0 records')).toBeTruthy()
    expect(screen.getByText('Page 1 of 1')).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Next page' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('opens the correct record and keeps edit/delete confirmations on later pages', () => {
    const onRowClick = vi.fn(), onEdit = vi.fn(), onDelete = vi.fn()
    render(<DataTable rows={rows} columns={columns} onRowClick={onRowClick} onEdit={onEdit} onDelete={onDelete} />)
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }))
    fireEvent.click(screen.getByText('Student 11'))
    expect(onRowClick).toHaveBeenLastCalledWith(rows[10])
    fireEvent.click(within(dataRows()[0]).getByRole('button', { name: 'Edit record' }))
    expect(onEdit).toHaveBeenCalledWith(rows[10])
    expect(onRowClick).toHaveBeenCalledTimes(1)
    fireEvent.click(within(dataRows()[0]).getByRole('button', { name: 'Delete record' }))
    expect(onDelete).not.toHaveBeenCalled()
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Confirm' }))
    expect(onDelete).toHaveBeenCalledWith(rows[10])
  })
})

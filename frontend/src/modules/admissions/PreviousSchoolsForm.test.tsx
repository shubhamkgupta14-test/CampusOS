// @vitest-environment jsdom
import { useState } from 'react'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import { PreviousSchoolsForm } from './PreviousSchoolsForm'
import { informationDraft, informationPayload, type SchoolDraft } from './studentProfile'

afterEach(cleanup)
it('adds multiple school rows, captures years and removes only the selected row', () => {
  function Form() { const [rows, setRows] = useState<SchoolDraft[]>([]); return <><PreviousSchoolsForm rows={rows} onChange={setRows} /><output>{JSON.stringify(rows)}</output></> }
  render(<Form />)
  fireEvent.click(screen.getByRole('button', { name: 'Add school' }))
  fireEvent.click(screen.getByRole('button', { name: 'Add school' }))
  for (let index = 0; index < 2; index++) {
    fireEvent.change(screen.getAllByLabelText('School name')[index], { target: { value: `School ${index + 1}` } })
    fireEvent.change(screen.getAllByLabelText('From year')[index], { target: { value: String(2018 + index * 3) } })
    fireEvent.change(screen.getAllByLabelText('To year')[index], { target: { value: String(2020 + index * 3) } })
  }
  const rows = JSON.parse(screen.getByRole('status').textContent!)
  const draft = informationDraft(); draft.profile.previous_schools = rows
  expect(informationPayload(draft).profile.previous_schools?.[1].start_year).toBe(2021)
  fireEvent.click(screen.getByRole('button', { name: 'Remove previous school 1' }))
  expect(screen.getAllByLabelText('School name')).toHaveLength(1)
  expect((screen.getByLabelText('School name') as HTMLInputElement).value).toBe('School 2')
})

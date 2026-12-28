import { describe, expect, it } from 'vitest'
import { apiErrorMessage } from './apiErrorMessage'

describe('API error messages', () => {
  it('formats validation errors without exposing submitted input', () => {
    expect(apiErrorMessage([{ loc: ['body', 'profile', 'aadhaar'], msg: 'Field required', input: { aadhaar: 'sensitive' } }])).toBe('profile → aadhaar: Field required')
  })
  it('handles string and unexpected error details', () => {
    expect(apiErrorMessage('A timetable already exists')).toBe('A timetable already exists')
    expect(apiErrorMessage({ unexpected: true })).toBe('Request failed. Please try again.')
  })
})

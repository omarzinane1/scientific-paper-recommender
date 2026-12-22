import { describe, expect, it } from 'vitest'
import { formatDate } from '../src/lib/utils'

describe('formatDate', () => {
  it.each([
    null,
    undefined,
    '',
    '   ',
    'invalid',
  ])('handles missing or invalid date: %s', (value) => {
    expect(formatDate(value)).toBe('Date non disponible')
  })

  it.each([
    '2023-05-15',
    '2023-05-15T00:00:00Z',
  ])('formats a valid date: %s', (value) => {
    expect(formatDate(value)).toBe('15 mai 2023')
  })
})

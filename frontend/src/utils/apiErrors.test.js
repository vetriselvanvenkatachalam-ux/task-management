import { describe, expect, it } from 'vitest';
import { apiErrorMessage } from './apiErrors';

describe('apiErrorMessage', () => {
  it('formats Pydantic validation detail arrays', () => {
    expect(apiErrorMessage({ response: { data: { detail: [{ msg: 'Invalid email' }, { msg: 'Password too short' }] } } }))
      .toBe('Invalid email; Password too short');
  });

  it('returns string API details', () => {
    expect(apiErrorMessage({ response: { data: { detail: 'Incorrect email or password' } } }))
      .toBe('Incorrect email or password');
  });

  it('uses a safe fallback when no API detail exists', () => {
    expect(apiErrorMessage({ response: { data: {} } }, 'Unable to sign in'))
      .toBe('Unable to sign in');
  });
});

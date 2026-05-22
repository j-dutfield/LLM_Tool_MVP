import { describe, it, expect } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useSession } from '../hooks/useSession';

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

describe('useSession', () => {
  it('returns a valid UUID', () => {
    const { result } = renderHook(() => useSession());
    expect(result.current).toMatch(UUID_PATTERN);
  });

  it('returns the same UUID on re-render', () => {
    const { result, rerender } = renderHook(() => useSession());
    const first = result.current;
    rerender();
    expect(result.current).toBe(first);
  });
});

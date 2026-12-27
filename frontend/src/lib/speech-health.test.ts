import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchSpeechHealth } from './api';
import { watchSpeechHealth } from './speech-health';

vi.mock('./api', () => ({ fetchSpeechHealth: vi.fn() }));
const fetchHealth = vi.mocked(fetchSpeechHealth);

describe('watchSpeechHealth', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    fetchHealth.mockReset();
  });
  afterEach(() => vi.useRealTimers());

  it('re-checks while the backend is loading, then stops', async () => {
    fetchHealth
      .mockResolvedValueOnce({ available: false, loading: true })
      .mockResolvedValue({ available: true });
    const onResolved = vi.fn();
    watchSpeechHealth(onResolved);

    await vi.advanceTimersByTimeAsync(0);
    expect(onResolved).not.toHaveBeenCalled();

    await vi.advanceTimersByTimeAsync(10_000);
    expect(onResolved.mock.calls).toEqual([[true]]);
    expect(fetchHealth).toHaveBeenCalledTimes(2);
  });

  it('reports unavailable when the check fails', async () => {
    fetchHealth.mockRejectedValue(new Error('offline'));
    const onResolved = vi.fn();
    watchSpeechHealth(onResolved);
    await vi.advanceTimersByTimeAsync(0);
    expect(onResolved.mock.calls).toEqual([[false]]);
  });

  it('stops polling once cancelled', async () => {
    fetchHealth.mockResolvedValue({ available: false, loading: true });
    const onResolved = vi.fn();
    const cancel = watchSpeechHealth(onResolved);
    await vi.advanceTimersByTimeAsync(0);
    cancel();
    await vi.advanceTimersByTimeAsync(10_000);
    expect(fetchHealth).toHaveBeenCalledTimes(1);
    expect(onResolved).not.toHaveBeenCalled();
  });
});

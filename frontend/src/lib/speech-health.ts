import { fetchSpeechHealth } from './api';

const POLL_INTERVAL_MS = 3000;

/**
 * Report speech availability, re-checking while the server is still loading
 * its speech model. Calls back once, with the final answer. Returns a cancel
 * function.
 */
export function watchSpeechHealth(
  onResolved: (available: boolean) => void,
): () => void {
  let cancelled = false;
  let timer: ReturnType<typeof setTimeout> | undefined;

  const check = async () => {
    let available = false;
    try {
      const health = await fetchSpeechHealth();
      if (cancelled) return;
      if (health.loading) {
        timer = setTimeout(() => void check(), POLL_INTERVAL_MS);
        return;
      }
      available = health.available;
    } catch {
      if (cancelled) return;
    }
    onResolved(available);
  };

  void check();
  return () => {
    cancelled = true;
    clearTimeout(timer);
  };
}

const BASE_DELAY_MS = 1000;
const MAX_DELAY_MS = 10000;

/** A WebSocket that comes back after a drop, with capped exponential backoff.
 * Returns the function that closes it for good. */
export function reconnectingSocket(
  url: string,
  onConnectedChange: (connected: boolean) => void,
  onData: (data: string) => void,
): () => void {
  let closed = false;
  let delay = BASE_DELAY_MS;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let ws: WebSocket;

  function connect() {
    ws = new WebSocket(url);
    ws.onopen = () => {
      delay = BASE_DELAY_MS;
      onConnectedChange(true);
    };
    ws.onmessage = (event) => onData(event.data);
    ws.onerror = () => ws.close();
    ws.onclose = () => {
      onConnectedChange(false);
      if (closed) return;
      timer = setTimeout(connect, delay);
      delay = Math.min(delay * 2, MAX_DELAY_MS);
    };
  }

  connect();
  return () => {
    closed = true;
    clearTimeout(timer);
    ws.close();
  };
}

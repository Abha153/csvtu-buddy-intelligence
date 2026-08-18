import { useEffect, useRef, useState } from "react";
import { WS_URL } from "../api/client";

/**
 * Connects to the backend's real-time alerts channel and calls onMessage
 * for every payload received (e.g. { type: "notice", notice: {...} }).
 * Reconnects automatically with backoff if the connection drops.
 */
export function useRealtimeAlerts(onMessage) {
  const [connected, setConnected] = useState(false);
  const retryRef = useRef(0);
  const wsRef = useRef(null);

  useEffect(() => {
    const token = localStorage.getItem("csvtu_buddy_token");
    if (!token) return;

    let closedByCleanup = false;

    function connect() {
      const ws = new WebSocket(`${WS_URL}/ws?token=${token}`);
      wsRef.current = ws;

      ws.onopen = () => {
        setConnected(true);
        retryRef.current = 0;
      };

      ws.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          onMessage?.(payload);
        } catch {
          // ignore malformed frames
        }
      };

      ws.onclose = () => {
        setConnected(false);
        if (closedByCleanup) return;
        const delay = Math.min(1000 * 2 ** retryRef.current, 15000);
        retryRef.current += 1;
        setTimeout(connect, delay);
      };

      ws.onerror = () => ws.close();
    }

    connect();

    return () => {
      closedByCleanup = true;
      wsRef.current?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { connected };
}

import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { getStoredTokens } from "../services/api";

export interface LiveEvent {
  event_type: string;
  occurred_at?: string;
}

const EVENT_LABELS: Record<string, string> = {
  "document.extracted": "Document processed",
  "purchase.created": "Purchase saved",
  "refund.initiated": "Refund tracked",
  "refund.reconciled": "Refund reconciled",
};

export function useEventStream(enabled: boolean) {
  const qc = useQueryClient();
  const [lastNotice, setLastNotice] = useState<string | null>(null);

  useEffect(() => {
    if (!enabled) return;
    const { accessToken } = getStoredTokens();
    if (!accessToken) return;

    const apiBase = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
    const wsUrl = apiBase.replace(/^http/, "ws") + `/ws/events?token=${encodeURIComponent(accessToken)}`;

    let ws: WebSocket | null = null;
    let closed = false;
    let retryTimer: number | undefined;

    const connect = () => {
      if (closed) return;
      ws = new WebSocket(wsUrl);
      ws.onmessage = (msg) => {
        try {
          const data = JSON.parse(msg.data) as LiveEvent;
          if (!data.event_type) return;
          const label = EVENT_LABELS[data.event_type] ?? data.event_type;
          setLastNotice(label);
          setTimeout(() => setLastNotice(null), 4000);

          qc.invalidateQueries({ queryKey: ["analytics-overview"] });
          qc.invalidateQueries({ queryKey: ["notifications"] });
          if (data.event_type.startsWith("document.")) {
            qc.invalidateQueries({ queryKey: ["documents"] });
          } else if (data.event_type.startsWith("purchase.")) {
            qc.invalidateQueries({ queryKey: ["purchases"] });
            qc.invalidateQueries({ queryKey: ["recent-purchases"] });
          } else if (data.event_type.startsWith("refund.")) {
            qc.invalidateQueries({ queryKey: ["refunds"] });
          }
        } catch {
          // ignore non-JSON frames
        }
      };
      ws.onclose = () => {
        if (!closed) {
          retryTimer = window.setTimeout(connect, 5000);
        }
      };
    };

    connect();

    return () => {
      closed = true;
      if (retryTimer) window.clearTimeout(retryTimer);
      ws?.close();
    };
  }, [enabled, qc]);

  return lastNotice;
}

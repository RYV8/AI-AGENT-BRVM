"use client";

import { useEffect, useState } from "react";

import { getRealtimeSSEUrl, type RealtimeEventItem } from "@/lib/api";

type FeedEvent = {
  id: string;
  event_type: string;
  severity: string;
  company_symbol: string;
  message: string;
  timestamp: string;
  explanation: string | null;
};

function toFeedEvent(raw: unknown): FeedEvent | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }

  const item = raw as Record<string, unknown>;
  if (typeof item.company_symbol !== "string" || typeof item.message !== "string") {
    return null;
  }

  return {
    id: String(item.id ?? crypto.randomUUID()),
    event_type: String(item.event_type ?? "market_event"),
    severity: String(item.severity ?? "info"),
    company_symbol: item.company_symbol,
    message: item.message,
    timestamp: String(item.timestamp ?? new Date().toISOString()),
    explanation: item.explanation ? String(item.explanation) : null,
  };
}

export function RealtimeFeed({ initialEvents }: { initialEvents: RealtimeEventItem[] }) {
  const [events, setEvents] = useState<FeedEvent[]>(
    initialEvents.map((item) => ({
      id: item.id,
      event_type: item.event_type,
      severity: item.severity,
      company_symbol: item.company_symbol,
      message: item.message,
      timestamp: item.event_time,
      explanation: item.llm_explanation,
    })),
  );

  useEffect(() => {
    const source = new EventSource(getRealtimeSSEUrl());

    function onMarketEvent(event: MessageEvent<string>) {
      try {
        const parsed = JSON.parse(event.data) as unknown;
        const normalized = toFeedEvent(parsed);
        if (!normalized) {
          return;
        }

        setEvents((prev) => [normalized, ...prev].slice(0, 30));
      } catch {
        // Ignore malformed SSE payloads.
      }
    }

    source.addEventListener("market_event", onMarketEvent);

    return () => {
      source.removeEventListener("market_event", onMarketEvent);
      source.close();
    };
  }, []);

  return (
    <section className="panel">
      <p className="section-kicker">Flux temps reel</p>
      <ul className="feed-list">
        {events.map((item) => (
          <li key={item.id + item.timestamp} className={"feed-item severity-" + item.severity}>
            <p className="feed-head">
              <span>{item.company_symbol}</span>
              <span>{new Date(item.timestamp).toLocaleTimeString("fr-FR")}</span>
            </p>
            <p>{item.message}</p>
            {item.explanation ? <p className="feed-explain">{item.explanation}</p> : null}
          </li>
        ))}
      </ul>
    </section>
  );
}

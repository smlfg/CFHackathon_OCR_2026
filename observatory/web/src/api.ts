import { useEffect, useState } from "react";
import type { Mode } from "./types";

export async function apiGet<T>(path: string, mode: Mode): Promise<T> {
  const sep = path.includes("?") ? "&" : "?";
  const res = await fetch(`${path}${sep}mode=${mode}`);
  if (!res.ok) {
    const txt = await res.text();
    throw new Error(`${res.status}: ${txt}`);
  }
  return res.json() as Promise<T>;
}

export function useObservatoryStream(mode: Mode, onSignal: () => void) {
  const [connected, setConnected] = useState(false);
  const [lastTick, setLastTick] = useState<string | null>(null);
  const [flashKey, setFlashKey] = useState(0);

  useEffect(() => {
    setConnected(false);
    const es = new EventSource(`/api/stream?mode=${mode}`);
    es.addEventListener("connected", () => {
      setConnected(true);
      setLastTick(new Date().toLocaleTimeString());
    });
    es.addEventListener("state_changed", () => {
      setLastTick(new Date().toLocaleTimeString());
      setFlashKey((k) => k + 1);
      onSignal();
    });
    es.addEventListener("runtime_update", () => {
      setLastTick(new Date().toLocaleTimeString());
      setFlashKey((k) => k + 1);
      onSignal();
    });
    es.addEventListener("event_appended", () => {
      setLastTick(new Date().toLocaleTimeString());
      setFlashKey((k) => k + 1);
      onSignal();
    });
    es.onerror = () => {
      setConnected(false);
    };
    return () => {
      es.close();
    };
  }, [mode]);

  return { connected, lastTick, flashKey };
}

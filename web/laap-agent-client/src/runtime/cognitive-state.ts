import type { OutputEvent } from "./ir";

export type NexusWorldProjection = {
  version: number;
  updated_at: number;
  confidence: number;
  entities: Record<string, {
    attributes: Record<string, unknown>;
    first_seen_at: number;
    last_seen_at: number;
    observation_count: number;
    velocity: number[] | null;
    stale: boolean;
  }>;
  relations: Array<{
    subject_id: string;
    predicate: string;
    object_id: string;
    confidence: number;
    observed_at: number;
  }>;
  transitions: Array<{ entity_id: string; change: string }>;
};

export type NexusLiveSnapshot = {
  sessionId: string | null;
  connection: "disconnected" | "connecting" | "connected" | "reconnecting" | "error";
  world: NexusWorldProjection | null;
  decision: Record<string, unknown> | null;
  lastSequence: number;
  lastEventAt: number | null;
  cognitiveErrors: number;
};

export class NexusLiveState {
  private state: NexusLiveSnapshot = {
    sessionId: null,
    connection: "disconnected",
    world: null,
    decision: null,
    lastSequence: 0,
    lastEventAt: null,
    cognitiveErrors: 0,
  };
  private listeners = new Set<(snapshot: NexusLiveSnapshot) => void>();

  snapshot(): NexusLiveSnapshot {
    return this.state;
  }

  subscribe(listener: (snapshot: NexusLiveSnapshot) => void): () => void {
    this.listeners.add(listener);
    listener(this.state);
    return () => this.listeners.delete(listener);
  }

  setConnection(connection: NexusLiveSnapshot["connection"]): void {
    this.update({ connection });
  }

  accept(event: OutputEvent): void {
    const base = {
      sessionId: event.session_id ?? this.state.sessionId,
      lastSequence: Math.max(this.state.lastSequence, Number(event.sequence) || 0),
      lastEventAt: Number(event.timestamp) || Date.now() / 1000,
    };
    if (event.event === "session.start") {
      this.update({ ...base, world: null, decision: null, lastSequence: 0 });
      return;
    }
    if (event.event === "cognitive.state" && event.payload && typeof event.payload === "object") {
      const world = (event.payload as { world?: NexusWorldProjection }).world;
      if (world && Number.isFinite(world.version) && world.entities && typeof world.entities === "object") {
        this.update({ ...base, world });
      }
      return;
    }
    if (event.event === "decision.proposed" && event.payload && typeof event.payload === "object") {
      this.update({ ...base, decision: event.payload as Record<string, unknown> });
      return;
    }
    if (event.event === "cognitive.error") {
      this.update({ ...base, cognitiveErrors: this.state.cognitiveErrors + 1 });
    }
  }

  private update(patch: Partial<NexusLiveSnapshot>): void {
    this.state = { ...this.state, ...patch };
    for (const listener of this.listeners) listener(this.state);
  }
}

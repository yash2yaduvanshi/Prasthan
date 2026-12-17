export type Lang = "en" | "hi";
export type Text = Record<Lang, string>;
export type Status = "verified" | "contradicted" | "warning" | "unchecked";
export type Source = { title: string; url: string; date: string };

export type Claims = {
  agent_name: string; licence: string; employer: string; job_title: string; country: string; route: string[];
  land_crossing: boolean; visa: "" | "tourist" | "work"; fee_total: number | null; fee_converted: boolean; fee_items: string[];
  payment: string[]; emails: string[]; phones: string[]; domains: string[]; cin: string;
  asks_to_hide_purpose: boolean; asks_for_passport: boolean; pressure: boolean; no_interview: boolean;
  contract_mentioned: boolean; evidence: Record<string, string>;
};
export type Finding = { code: string; status: Status; title: Text; detail: Text; ask: Text | null; quote: string; source: Source | null };
export type Report = {
  decision: "stop" | "ask" | "continue" | "not_enough"; headline: Text; next_step: Text;
  findings: Finding[]; message: Text; registry_as_on: string;
};
export type CheckResult = { text: string; claims: Claims; report: Report };
export type Meta = {
  agents: number; as_on: string; source_url: string; countries: string[]; cities: Record<string, string>;
  demo: boolean; email_alerts: boolean; ai_reader: boolean; reads_photos: boolean;
};
export type Agent = {
  name: string; licence: string; raid: string; district: string; state: string; status: string;
  phones: string[]; emails: string[]; score: number;
};
export type Leg = { place: string; country: string; date: string | null };
export type Trip = {
  traveller_name: string; family_name: string; legs: Leg[]; next_due_at: string; ended: boolean;
  last_check_in_at: string | null; interval_minutes: number;
};
export type JourneyEvent = {
  kind: "started" | "checkin" | "help" | "ended" | "wrong_pin"; at: string; place?: string; country?: string | null;
  borders?: string[]; risk?: string | null; lat?: number; lon?: number; accuracy_m?: number | null; note?: string;
  near?: string | null; mismatch?: boolean; no_location?: "blocked" | "unavailable" | "insecure";
};
export type Alarm = { kind: "help" | "risk_place" | "off_route" | "place_mismatch" | "missed" | "no_location" | "wrong_pin"; at: string; place?: string; source?: Source };
export type Mission = { country: string; post: string; phone: string; mobile: string; email: string };
export type Contacts = {
  helplines: { name: Text; phone: string; tel: string; note: Text }[]; helpline_source: Source;
  missions: Mission[]; mission_source: Source;
};
export type FamilyView = {
  traveller_name: string; traveller_phone: string; family_name: string; legs: Leg[]; employer: string; agent_name: string;
  agent_licence: string; agent_contact: string; job_title: string; visa: string; open_points: string[];
  interval_minutes: number; created_at: string; next_due_at: string; ended_at: string | null; delete_after: string;
  now: string; alerts: Alarm[]; events: JourneyEvent[]; contacts: Contacts;
};

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  let reply: Response;
  try {
    reply = await fetch("/api" + path, init);
  } catch {
    throw new ApiError(0, "offline");
  }
  if (reply.status === 204) return undefined as T;
  const body = await reply.json().catch(() => null);
  if (!reply.ok) {
    const detail = body?.detail;
    const message = typeof detail === "string" ? detail : String(detail?.[0]?.msg ?? "").replace(/^Value error, /, "");
    throw new ApiError(reply.status, message || "error");
  }
  return body as T;
}

const json = (body: unknown, token?: string): RequestInit => ({
  method: "POST", body: JSON.stringify(body),
  headers: { "Content-Type": "application/json", ...(token ? { "X-Journey-Token": token } : {}) },
});
const auth = (token: string): RequestInit => ({ headers: { "X-Journey-Token": token } });

export const api = {
  meta: () => call<Meta>("/meta"),
  agents: (q: string) => call<Agent[]>("/agents?q=" + encodeURIComponent(q)),
  contacts: (countries: string[]) => call<Contacts>("/contacts?" + countries.map((c) => "country=" + encodeURIComponent(c)).join("&")),
  read: (text: string, file: File | null) => {
    const form = new FormData();
    form.set("text", text);
    if (file) form.set("file", file);
    return call<CheckResult>("/offers/read", { method: "POST", body: form });
  },
  speech: (sound: Blob, lang: Lang) => {
    const form = new FormData();
    form.set("file", sound, "voice.wav");
    form.set("lang", lang);
    return call<{ text: string }>("/speech", { method: "POST", body: form });
  },
  check: (claims: Claims) => call<Report>("/offers/check", json(claims)),
  complaint: (body: unknown) => call<Text>("/complaints/draft", json(body)),
  startJourney: (body: unknown) => call<{ traveller_token: string; family_token: string }>("/journeys", json(body)),
  trip: (token: string) => call<Trip>("/journeys/traveller", auth(token)),
  checkIn: (token: string, body: unknown) => call<Trip>("/journeys/traveller/check-ins", json(body, token)),
  family: (token: string) => call<FamilyView>("/journeys/family", auth(token)),
  deleteJourney: (token: string) => call<void>("/journeys/family/delete", json({ confirm: "delete" }, token)),
};

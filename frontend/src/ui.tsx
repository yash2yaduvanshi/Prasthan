import { createContext, useContext, useEffect, useId, useState, type ReactNode } from "react";
import { ApiError, api, type Lang, type Meta, type Report, type Source, type Status } from "./api";
import { strings, type Strings } from "./strings";

type Ctx = { lang: Lang; s: Strings; toggle: () => void; meta: Meta | null };
const AppContext = createContext<Ctx | null>(null);

export function AppProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(() => {
    try {
      const saved = localStorage.getItem("lang");
      if (saved === "hi" || saved === "en") return saved;
    } catch { /* storage can be blocked */ }
    return navigator.language.startsWith("hi") ? "hi" : "en";
  });
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => { api.meta().then(setMeta).catch(() => undefined); }, []);
  useEffect(() => {
    document.documentElement.lang = lang;
    try { localStorage.setItem("lang", lang); } catch { /* storage can be blocked */ }
  }, [lang]);
  return <AppContext value={{ lang, s: strings[lang], toggle: () => setLang(lang === "en" ? "hi" : "en"), meta }}>{children}</AppContext>;
}

export function useApp(): Ctx {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("AppProvider is missing");
  return ctx;
}

export function errorText(error: unknown, s: Strings): string {
  if (error instanceof ApiError) {
    if (error.status === 0) return s.common.offline;
    if (error.message !== "error" && error.status < 500) return error.message;
  }
  return s.common.error;
}

export const locale = (lang: Lang) => (lang === "hi" ? "hi-IN" : "en-IN");
export const formatDate = (iso: string, lang: Lang) =>
  new Date(iso).toLocaleDateString(locale(lang), { day: "numeric", month: "long", year: "numeric" });
export const formatTime = (iso: string, lang: Lang) =>
  new Date(iso).toLocaleString(locale(lang), { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });

/** A four-lamp railway signal. The green lamp is drawn, and never lit. */
export function Signal({ decision }: { decision: Report["decision"] }) {
  const amber = { stop: 0, ask: 1, continue: 2, not_enough: 0 }[decision];
  const lamps = [
    { y: 34, on: amber === 2, hue: "amber" }, { y: 76, on: false, hue: "green" },
    { y: 118, on: amber >= 1, hue: "amber" }, { y: 160, on: decision === "stop", hue: "red" },
  ];
  return (
    <svg className="signal" viewBox="0 0 90 260" aria-hidden="true">
      <rect x="40" y="190" width="10" height="70" className="signal-post" />
      <rect x="12" y="6" width="66" height="186" rx="33" className="signal-head" />
      {lamps.map((l) => (
        <g key={l.y}>
          {l.on && <circle cx="45" cy={l.y} r="25" className={`glow ${l.hue}`} />}
          <circle cx="45" cy={l.y} r="15" className={l.on ? `lamp ${l.hue}` : "lamp"} />
        </g>
      ))}
    </svg>
  );
}

/** Shape carries the meaning as well as colour. */
export function Mark({ status }: { status: Status }) {
  return (
    <svg className={`mark ${status}`} viewBox="0 0 24 24" aria-hidden="true">
      {status === "contradicted" && <><circle cx="12" cy="12" r="11" /><path d="M8 8l8 8M16 8l-8 8" /></>}
      {status === "warning" && <><path className="shape" d="M12 1.5 23.2 21.5H.8z" /><path d="M12 9v5.5M12 18v.2" /></>}
      {status === "verified" && <><circle cx="12" cy="12" r="11" /><path d="M7 12.5l3.4 3.4L17 9" /></>}
      {status === "unchecked" && <circle cx="12" cy="12" r="9.6" className="hollow" />}
    </svg>
  );
}

export function Field({ label, hint, optional, children }: { label: string; hint?: string; optional?: boolean; children: (id: string, hintId?: string) => ReactNode }) {
  const id = useId();
  const { s } = useApp();
  return (
    <div className="field">
      <label htmlFor={id}>{label}{optional && <span className="optional"> ({s.common.optional})</span>}</label>
      {children(id, hint ? id + "h" : undefined)}
      {hint && <p className="hint" id={id + "h"}>{hint}</p>}
    </div>
  );
}

export function CopyButton({ text, className = "button quiet" }: { text: string; className?: string }) {
  const { s } = useApp();
  const [done, setDone] = useState(false);
  return (
    <button type="button" className={className} onClick={async () => {
      try {
        await navigator.clipboard.writeText(text);
      } catch {
        const box = document.createElement("textarea");
        box.value = text;
        document.body.append(box);
        box.select();
        document.execCommand("copy");
        box.remove();
      }
      setDone(true);
      setTimeout(() => setDone(false), 2000);
    }}>
      <span aria-live="polite">{done ? s.report.copied : s.report.copy}</span>
    </button>
  );
}

export function SourceLink({ source }: { source: Source }) {
  const { lang, s } = useApp();
  return (
    <p className="source">
      {s.report.source}: <a href={source.url} target="_blank" rel="noreferrer">{source.title}</a>
      {source.date && `, ${formatDate(source.date, lang)}`}
    </p>
  );
}

export const ErrorNote = ({ text }: { text: string }) => (text ? <p className="error" role="alert">{text}</p> : null);

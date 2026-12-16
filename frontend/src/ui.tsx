import { createContext, useContext, useEffect, useId, useState, type ReactNode } from "react";
import { ApiError, api, type Lang, type Meta, type Report, type Source, type Status } from "./api";
import { strings, type Strings } from "./strings";

type Ctx = { lang: Lang; s: Strings; setLang: (lang: Lang) => void; meta: Meta | null };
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
  return <AppContext value={{ lang, s: strings[lang], setLang, meta }}>{children}</AppContext>;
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

/** A four-lamp railway signal. The green lamp is drawn, and never lit. `flat` lays it on its side for phones. */
export function Signal({ decision, flat = false }: { decision: Report["decision"]; flat?: boolean }) {
  const yellows = { stop: 0, ask: 1, continue: 2, not_enough: 0 }[decision];
  const lamps = [
    { on: yellows === 2, hue: "amber" }, { on: false, hue: "green" },
    { on: yellows >= 1, hue: "amber" }, { on: decision === "stop", hue: "red" },
  ];
  return (
    <svg className={flat ? "signal flat" : "signal"} viewBox={flat ? "0 0 152 44" : "0 0 44 152"} aria-hidden="true">
      <rect x="1" y="1" width={flat ? 150 : 42} height={flat ? 42 : 150} rx="21" className="signal-head" />
      {lamps.map((lamp, i) => {
        const along = 22 + i * 36;
        const at = flat ? { cx: along, cy: 22 } : { cx: 22, cy: along };
        return (
          <g key={i}>
            {lamp.on && <circle {...at} r="17" className={`glow ${lamp.hue}`} />}
            <circle {...at} r="10.5" className={lamp.on ? `lamp ${lamp.hue}` : "lamp"} />
          </g>
        );
      })}
    </svg>
  );
}

const ICONS = {
  check: "M9 3.5h6M8 5H6.5A1.5 1.5 0 0 0 5 6.500v12A1.500 1.500 0 0 0 6.500 20h11a1.500 1.500 0 0 0 1.500-1.500v-12A1.500 1.500 0 0 0 17.500 5H16M8.500 13l2.300 2.300L15.500 10.500",
  route: "M6 8.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5ZM18 20.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5ZM8.500 6H15a3 3 0 0 1 0 6H9a3 3 0 0 0 0 6h6.500",
  phone: "M6.500 4h3l1.500 4-2 1.500a11 11 0 0 0 5.500 5.500l1.500-2 4 1.500v3A1.500 1.500 0 0 1 18.500 19 14.500 14.500 0 0 1 5 5.500 1.500 1.500 0 0 1 6.500 4Z",
  photo: "M4.500 7A1.500 1.500 0 0 1 6 5.500h12A1.500 1.500 0 0 1 19.500 7v10a1.500 1.500 0 0 1-1.500 1.500H6A1.500 1.500 0 0 1 4.500 17V7ZM5 16l4.500-4.500 3.500 3.500 2-2 4 4M15.500 9.500h.01",
  mic: "M12 3.500a2.500 2.500 0 0 0-2.500 2.500v5a2.500 2.500 0 0 0 5 0V6A2.500 2.500 0 0 0 12 3.500ZM6.500 11a5.500 5.500 0 0 0 11 0M12 16.500v4",
  licence: "M5 5.500h14v13H5zM8 10a1.800 1.800 0 1 0 3.600 0A1.800 1.800 0 0 0 8 10ZM7.500 15.500c.5-1.700 4.100-1.700 4.600 0M14.500 10h2M14.500 13h2",
  money: "M7 5h10M7 9h10M7 5h3.500a4 4 0 0 1 0 8H7l7.500 6.500",
  people: "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM3.500 19c.4-6 10.600-6 11 0M15.500 5.400a3 3 0 0 1 0 5.300M17.500 13.800c1.800.7 2.900 2.500 3 5.200",
  down: "M7 10l5 5 5-5",
  back: "M14 7l-5 5 5 5",
  edit: "M5 19l.8-3.700L15.500 5.500l3 3-9.800 9.700L5 19Z",
  pin: "M12 20.500s-6-5.600-6-10.500a6 6 0 0 1 12 0c0 4.900-6 10.500-6 10.500ZM12 12a2 2 0 1 0 0-4 2 2 0 0 0 0 4Z",
};
export const Icon = ({ name }: { name: keyof typeof ICONS }) => <svg className="icon" viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[name]} /></svg>;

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

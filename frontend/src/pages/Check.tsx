import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, type Agent, type CheckResult, type Claims, type Report } from "../api";
import { SAMPLES, strings } from "../strings";
import { ErrorNote, Field, errorText, formatDate, locale, useApp } from "../ui";
import { ReportView } from "./Report";

type Recognition = {
  lang: string; continuous: boolean; interimResults: boolean; start(): void; stop(): void;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null; onend: (() => void) | null; onerror: ((e: { error: string }) => void) | null;
};
const SpeechApi = ((window as unknown as Record<string, unknown>).SpeechRecognition
  ?? (window as unknown as Record<string, unknown>).webkitSpeechRecognition) as (new () => Recognition) | undefined;

export function CheckPage({ onOffer }: { onOffer: (offer: { claims: Claims; report: Report }) => void }) {
  const { s, lang, meta } = useApp();
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<CheckResult | null>(null);
  const [listening, setListening] = useState(false);
  const voice = useRef<Recognition | null>(null);
  const picker = useRef<HTMLInputElement>(null);
  useEffect(() => () => voice.current?.stop(), []);

  async function run(value: string, upload: File | null) {
    if (!value.trim() && !upload) return setError(s.form.empty);
    setBusy(true);
    setError("");
    try {
      const reply = await api.read(value, upload);
      setResult(reply);
      onOffer(reply);
      window.scrollTo(0, 0);
    } catch (e) {
      setError(errorText(e, s));
    } finally {
      setBusy(false);
    }
  }

  function speak() {
    if (listening) return voice.current?.stop();
    if (!SpeechApi) return;
    const recogniser = new SpeechApi();
    const before = text ? text + "\n" : "";
    recogniser.lang = locale(lang);
    recogniser.continuous = true;
    recogniser.interimResults = true;
    recogniser.onresult = (e) => setText(before + Array.from(e.results, (r) => r[0].transcript).join(" "));
    recogniser.onend = () => setListening(false);
    recogniser.onerror = (e) => {
      setListening(false);
      if (e.error !== "aborted") setError(e.error === "not-allowed" ? s.form.micBlocked : s.form.speakFailed);
    };
    setError("");
    recogniser.start();
    voice.current = recogniser;
    setListening(true);
  }

  if (result) {
    return <ReportView result={result} onBack={() => { setResult(null); setText(""); setFile(null); }}
      onChange={(claims, report) => { setResult({ ...result, claims, report }); onOffer({ claims, report }); }} />;
  }

  return (
    <div className="check">
      <div className="platform">
        <div className="board">
          <p className="second" lang={lang === "en" ? "hi" : "en"}>{strings[lang === "en" ? "hi" : "en"].board.title}</p>
          <h1>{s.board.title}</h1>
          <p>{meta ? s.board.foot(meta.agents.toLocaleString(locale(lang)), formatDate(meta.as_on, lang)) : " "}</p>
        </div>
        <div className="posts" aria-hidden="true"><i /><i /></div>
      </div>

      <form className="sheet offer-form" onSubmit={(e: FormEvent) => { e.preventDefault(); void run(text, file); }}>
        <Field label={s.form.label}>
          {(id) => <textarea id={id} rows={7} value={text} placeholder={s.form.placeholder} maxLength={20000} onChange={(e) => setText(e.target.value)} />}
        </Field>
        <div className="tools">
          <input ref={picker} type="file" hidden accept="image/*,.pdf,.docx,.txt" onChange={(e) => { setFile(e.target.files?.[0] ?? null); e.target.value = ""; }} />
          {file
            ? <span className="file">{file.name} <button type="button" className="text-button" onClick={() => setFile(null)}>{s.form.fileAdded}</button></span>
            : <button type="button" className="button quiet" onClick={() => picker.current?.click()}>{s.form.file}</button>}
          {SpeechApi && <button type="button" className="button quiet" aria-pressed={listening} onClick={speak}>{listening ? s.form.stop : s.form.speak}</button>}
        </div>
        {listening && <p className="hint">{s.form.speakNote}</p>}
        <ErrorNote text={error} />
        <button className="button main" disabled={busy}>{busy ? s.form.busy : s.form.submit}</button>
        <p className="hint">{s.form.privacy}</p>
        <div className="samples">
          <p>{s.form.samples}</p>
          {SAMPLES.map((sample, i) => (
            <button type="button" className="text-button" key={i} disabled={busy} onClick={() => { setText(sample); setFile(null); void run(sample, null); }}>{s.form.sampleNames[i]}</button>
          ))}
        </div>
      </form>
      <AgentSearch />
    </div>
  );
}

function AgentSearch() {
  const { s } = useApp();
  const [query, setQuery] = useState("");
  const [found, setFound] = useState<Agent[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  return (
    <section className="agent-search">
      <h2>{s.agent.title}</h2>
      <form onSubmit={async (e) => {
        e.preventDefault();
        if (query.trim().length < 3) return;
        setBusy(true);
        setError("");
        try { setFound(await api.agents(query.trim())); } catch (err) { setError(errorText(err, s)); } finally { setBusy(false); }
      }}>
        <Field label={s.agent.label}>{(id) => <input id={id} value={query} maxLength={100} onChange={(e) => { setQuery(e.target.value); setFound(null); }} />}</Field>
        <button className="button quiet" disabled={busy}>{busy ? s.agent.searching : s.agent.search}</button>
      </form>
      <ErrorNote text={error} />
      <div aria-live="polite">
        {found?.length === 0 && <p>{s.agent.none}</p>}
        {!!found?.length && found[0].score < 100 && <p className="hint">{s.agent.closest}</p>}
        {!!found?.length && (
          <ul className="agents">
            {found.slice(0, 5).map((a) => (
              <li key={a.raid}>
                <strong>{a.name}</strong> <span>{a.district}, {a.state}</span>
                <dl>
                  <dt>{s.agent.licence}</dt><dd>{a.licence} ({a.status})</dd>
                  {a.phones[0] && <><dt>{s.agent.phone}</dt><dd><a href={`tel:+91${a.phones[0]}`}>+91 {a.phones[0]}</a></dd></>}
                  {a.emails[0] && <><dt>{s.agent.email}</dt><dd>{a.emails[0]}</dd></>}
                </dl>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}

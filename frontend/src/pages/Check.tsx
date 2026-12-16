import { useRef, useState, type FormEvent } from "react";
import { api, type Agent, type CheckResult, type Claims, type Report } from "../api";
import { readPhoto } from "../photo";
import { SAMPLES } from "../strings";
import { ErrorNote, Field, Icon, errorText, formatDate, locale, useApp } from "../ui";
import { Voice } from "../Voice";
import { ReportView } from "./Report";

export function CheckPage({ onOffer }: { onOffer: (offer: { claims: Claims; report: Report }) => void }) {
  const { s, lang, meta } = useApp();
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<CheckResult | null>(null);
  const [progress, setProgress] = useState<number | null>(null);
  const [heard, setHeard] = useState(false);
  const [dragging, setDragging] = useState(false);
  const picker = useRef<HTMLInputElement>(null);

  async function run(value: string, upload: File | null) {
    if (!value.trim() && !upload) return setError(s.form.empty);
    setBusy(true);
    setError("");
    try {
      if (upload?.type.startsWith("image/") && meta?.reads_photos === false) {
        setProgress(0);
        let words = "";
        try { words = (await readPhoto(upload, setProgress)).trim(); } catch { /* shown below */ }
        if (words.length < 15) return setError(s.form.photoFailed);
        value = [value, words].filter(Boolean).join("\n");
        upload = null;
      }
      const reply = await api.read(value, upload);
      setResult(reply);
      onOffer(reply);
      window.scrollTo(0, 0);
    } catch (e) {
      setError(errorText(e, s));
    } finally {
      setBusy(false);
      setProgress(null);
    }
  }

  if (result) {
    return <ReportView result={result} onBack={() => { setResult(null); setText(""); setFile(null); }}
      onChange={(claims, report) => { setResult({ ...result, claims, report }); onOffer({ claims, report }); }} />;
  }

  const addFile = (files: FileList | null) => {
    const found = Array.from(files ?? []).find((f) => /^image\/|pdf|wordprocessingml|^text\//.test(f.type) || /\.(docx|txt)$/i.test(f.name));
    if (found) { setFile(found); setError(""); }
    return !!found;
  };
  const icons = ["licence", "money", "route", "people"] as const;

  return (
    <div className="check">
      <div className="intro">
        <h1>{s.home.title}</h1>
        <p className="lead">{s.home.lead}</p>
      </div>

      <form className="card offer-form" onSubmit={(e: FormEvent) => { e.preventDefault(); void run(text, file); }}>
        <Field label={s.form.label}>
          {(id) => (
            <div className={dragging ? "composer dragging" : "composer"}
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)}
              onDrop={(e) => { if (e.dataTransfer.files.length) { e.preventDefault(); addFile(e.dataTransfer.files); } setDragging(false); }}>
              <textarea id={id} rows={7} value={text} placeholder={dragging ? s.form.drop : s.form.placeholder} maxLength={20000}
                onPaste={(e) => { if (e.clipboardData.files.length && addFile(e.clipboardData.files)) e.preventDefault(); }}
                onChange={(e) => setText(e.target.value)} />
              {file && <p className="file"><Icon name="photo" /><span>{file.name}</span><button type="button" className="text-button" onClick={() => setFile(null)}>{s.form.fileAdded}</button></p>}
              <div className="toolbar">
                <input ref={picker} type="file" hidden accept="image/*,.pdf,.docx,.txt" onChange={(e) => { addFile(e.target.files); e.target.value = ""; }} />
                {!file && <button type="button" className="tool" onClick={() => picker.current?.click()}><Icon name="photo" />{s.form.file}</button>}
                <Voice disabled={busy} onError={setError} onText={(words) => { setText((t) => (t.trim() ? t.trim() + "\n" : "") + words); setHeard(true); }} />
              </div>
            </div>
          )}
        </Field>
        {heard && text && <p className="note" role="status">{s.form.heard}</p>}
        <ErrorNote text={error} />
        <button className="button main big" disabled={busy}>{progress !== null ? s.form.photo(progress) : busy ? s.form.busy : s.form.submit}</button>
        <p className="hint">{s.form.privacy}</p>
        <div className="samples">
          <p>{s.form.samples}</p>
          <div>
            {SAMPLES.map((sample, i) => (
              <button type="button" className="chip" key={i} disabled={busy} onClick={() => { setText(sample); setFile(null); void run(sample, null); }}>{s.form.sampleNames[i]}</button>
            ))}
          </div>
        </div>
      </form>

      <ul className="facts">
        {s.home.facts(meta ? meta.agents.toLocaleString(locale(lang)) : "…", meta ? formatDate(meta.as_on, lang) : "…").map(([title, detail], i) => (
          <li key={title}><Icon name={icons[i]} /><div><strong>{title}</strong><p>{detail}</p></div></li>
        ))}
      </ul>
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
    <section className="card agent-search">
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

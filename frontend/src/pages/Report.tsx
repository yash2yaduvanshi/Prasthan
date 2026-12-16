import { useEffect, useRef, useState } from "react";
import { api, type CheckResult, type Claims, type Report, type Status } from "../api";
import { CopyButton, ErrorNote, Field, Icon, Mark, Signal, SourceLink, errorText, formatDate, locale, useApp } from "../ui";

const ORDER: Status[] = ["contradicted", "warning", "unchecked", "verified"];

export function ReportView({ result, onBack, onChange }: { result: CheckResult; onBack: () => void; onChange: (claims: Claims, report: Report) => void }) {
  const { s, lang } = useApp();
  const { report, claims, text } = result;
  const [editing, setEditing] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { heading.current?.focus({ preventScroll: true }); setEditing(false); }, [report]);

  return (
    <div className="report">
      <button type="button" className="text-button back" onClick={onBack}><Icon name="back" />{s.report.back}</button>
      <section className={`ticket verdict ${report.decision}`}>
        <div className="ticket-main">
          <h1 ref={heading} tabIndex={-1}>{report.headline[lang]}</h1>
          <p className="lead">{report.next_step[lang]}</p>
          <TicketFacts claims={claims} report={report} />
          <button type="button" className="text-button" aria-expanded={editing} onClick={() => setEditing(!editing)}><Icon name="edit" />{editing ? s.report.close : s.report.correct}</button>
        </div>
        <div className="ticket-stub">
          <Signal decision={report.decision} />
          <Signal decision={report.decision} flat />
          <div><strong>{s.report.signal[report.decision]}</strong><p>{s.report.lamp}</p></div>
        </div>
      </section>
      {editing && <ClaimsForm claims={claims} text={text} onChange={onChange} />}

      <div className="columns">
        <Findings report={report} />
        <aside>
          <section className="card">
            <h2>{s.report.askTitle}</h2>
            <p className="sub">{s.report.askLead}</p>
            <pre className="message">{report.message[lang]}</pre>
            <div className="tools">
              <CopyButton text={report.message[lang]} className="button main" />
              <a className="button quiet" target="_blank" rel="noreferrer" href={"https://wa.me/?text=" + encodeURIComponent(report.message[lang])}>{s.report.whatsapp}</a>
            </div>
          </section>
          <Complaint claims={claims} />
          <section className="card">
            <h2>{s.report.journeyTitle}</h2>
            <p className="sub">{s.report.journeyLead}</p>
            <a className="button quiet" href="#/journey">{s.report.journeyCta}</a>
          </section>
        </aside>
      </div>
    </div>
  );
}

/** What the offer says, printed like the details on a boarding pass. Mismatches carry their mark. */
function TicketFacts({ claims, report }: { claims: Claims; report: Report }) {
  const { s, lang, meta } = useApp();
  const status = (...codes: string[]) => report.findings.find((f) => codes.includes(f.code) && (f.status === "contradicted" || f.status === "warning"))?.status;
  const rows: [string, string, Status | undefined][] = [
    [s.claims.job_title, claims.job_title, status("role")],
    [s.claims.country, claims.country, undefined],
    [s.claims.agent_name, claims.agent_name, status("agent", "contact")],
    [s.claims.visa, claims.visa ? s.claims.visas[claims.visa] : "", status("visa")],
    [s.report.moneyAsked, claims.fee_total === 0 ? s.report.noFee : claims.fee_total !== null ? "₹" + claims.fee_total.toLocaleString(locale(lang)) : "", status("fee")],
  ];
  // Offers often name the destination first, so show places in India before places abroad.
  const abroad = (place: string) => meta?.cities[place] !== "India" && place !== "India";
  const route = [...claims.route].sort((a, b) => Number(abroad(a)) - Number(abroad(b)));
  const risky = (place: string) => report.findings.some((f) => f.code === "route_risk" && f.title.en.endsWith(place));
  return (
    <>
      <dl className="ticket-facts">
        {rows.map(([label, value, mark]) => (
          <div key={label}><dt>{label}</dt><dd className={value ? mark : "missing"}>{value && mark && <Mark status={mark} />}<span>{value || s.claims.none}</span></dd></div>
        ))}
      </dl>
      {route.length > 1 && <ol className="stops" aria-label={s.claims.route}>{route.map((place) => <li key={place} className={risky(place) ? "risky" : undefined}>{place}</li>)}</ol>}
    </>
  );
}

function Findings({ report }: { report: Report }) {
  const { s, lang } = useApp();
  const keys = report.findings.map((f, i) => f.code + i);
  const [open, setOpen] = useState<Set<string>>(new Set());
  useEffect(() => setOpen(new Set(keys.slice(0, 1))), [report]); // eslint-disable-line
  const all = open.size === keys.length;
  return (
    <section className="card findings">
      <header><h2>{s.report.found}</h2><button type="button" className="text-button" onClick={() => setOpen(new Set(all ? [] : keys))}>{all ? s.report.hideAll : s.report.showAll}</button></header>
      {ORDER.map((status) => {
        const list = report.findings.map((f, i) => ({ f, key: keys[i] })).filter(({ f }) => f.status === status);
        if (!list.length) return null;
        return (
          <div key={status} className="group">
            <p className={`tag ${status}`}>{s.report.groups[status]} <span>{list.length}</span></p>
            <ul>
              {list.map(({ f, key }) => {
                const shown = open.has(key);
                return (
                  <li key={key}>
                    <h3><button type="button" aria-expanded={shown} onClick={() => { const next = new Set(open); if (!next.delete(key)) next.add(key); setOpen(next); }}>
                      <Mark status={status} /><span>{f.title[lang]}</span><Icon name="down" /></button></h3>
                    {shown && (
                      <div className="detail">
                        {f.quote && <p className="quote"><span>{s.report.says}</span> <q>{f.quote}</q></p>}
                        <p>{f.detail[lang]}</p>
                        {f.source && <SourceLink source={f.source} />}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
      <p className="hint">{s.report.checkedWith(formatDate(report.registry_as_on, lang))}</p>
    </section>
  );
}

function ClaimsForm({ claims, text, onChange }: { claims: Claims; text: string; onChange: (claims: Claims, report: Report) => void }) {
  const { s, meta } = useApp();
  const [draft, setDraft] = useState(claims);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => setDraft(claims), [claims]);
  const set = <K extends keyof Claims>(key: K, value: Claims[K]) => setDraft((d) => ({ ...d, [key]: value, evidence: { ...d.evidence, [key]: "" } }));
  const line = (key: "agent_name" | "licence" | "employer" | "job_title") => (
    <Field label={s.claims[key]}>{(id) => <input id={id} value={draft[key]} placeholder={s.claims.none} maxLength={110} onChange={(e) => set(key, e.target.value)} />}</Field>
  );
  const list = (key: "phones" | "emails" | "route") => (
    <Field label={s.claims[key]}>{(id) => <input id={id} value={draft[key].join(", ")} placeholder={s.claims.none}
      onChange={(e) => set(key, e.target.value.split(/,\s?/).slice(0, 10))} />}</Field>
  );
  return (
    <section className="card edit">
      <h2>{s.report.readTitle}</h2>
      <p className="sub">{s.report.readLead}</p>
      <form onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        setError("");
        const tidy = (v: string[]) => v.map((x) => x.trim()).filter(Boolean);
        const emails = tidy(draft.emails);
        const clean = {
          ...draft, fee_converted: draft.fee_converted && draft.fee_total === claims.fee_total, emails, phones: tidy(draft.phones), route: tidy(draft.route),
          domains: [...new Set([...claims.domains.filter((d) => !claims.emails.some((m) => m.endsWith("@" + d))), ...emails.map((m) => m.split("@")[1]).filter(Boolean)])],
        };
        try { onChange(clean, await api.check(clean)); window.scrollTo({ top: 0 }); } catch (err) { setError(errorText(err, s)); } finally { setBusy(false); }
      }}>
        {line("agent_name")}{line("licence")}{line("employer")}{line("job_title")}
          <Field label={s.claims.country}>{(id) => (
            <select id={id} value={draft.country} onChange={(e) => set("country", e.target.value)}>
              <option value="">{s.claims.none}</option>
              {meta?.countries.filter((c) => c !== "India").map((c) => <option key={c}>{c}</option>)}
            </select>)}</Field>
          <Field label={s.claims.visa}>{(id) => (
            <select id={id} value={draft.visa} onChange={(e) => set("visa", e.target.value as Claims["visa"])}>
              {(["", "tourist", "work"] as const).map((v) => <option key={v} value={v}>{s.claims.visas[v]}</option>)}
            </select>)}</Field>
        <Field label={s.claims.fee_total}>{(id) => <input id={id} inputMode="numeric" value={draft.fee_total ?? ""} placeholder={s.claims.none}
          onChange={(e) => { const digits = e.target.value.replace(/\D/g, "").slice(0, 8); set("fee_total", digits ? Number(digits) : null); }} />}</Field>
        {list("route")}{list("phones")}{list("emails")}
        <ErrorNote text={error} />
        <button className="button main" disabled={busy}>{busy ? s.form.busy : s.report.again}</button>
      </form>
      <details><summary>{s.report.text}</summary><pre className="raw">{text}</pre></details>
    </section>
  );
}

function Complaint({ claims }: { claims: Claims }) {
  const { s, lang } = useApp();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: "", phone: "", paid_amount: "", paid_on: "", what_happened: "" });
  const [letter, setLetter] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const input = (key: keyof typeof form, label: string, props: object = {}) => (
    <Field label={label}>{(id) => <input id={id} value={form[key]} maxLength={80} {...props} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />}</Field>
  );
  const [subject, ...body] = letter.split("\n");
  const [before, after] = s.complaint.money.split("1930");
  return (
    <section className="card">
      <h2>{s.report.complaintTitle}</h2>
      <p className="sub">{s.report.complaintLead}</p>
      <p className="note">{before}<a href="tel:1930">1930</a>{after}</p>
      {!open && <button type="button" className="button quiet" onClick={() => setOpen(true)}>{s.report.complaintCta}</button>}
      {open && (
        <form onSubmit={async (e) => {
          e.preventDefault();
          setBusy(true);
          setError("");
          try {
            const reply = await api.complaint({ claims, ...form, paid_amount: form.paid_amount ? Number(form.paid_amount.replace(/\D/g, "")) : null, paid_on: form.paid_on || null });
            setLetter(reply[lang]);
          } catch (err) { setError(errorText(err, s)); } finally { setBusy(false); }
        }}>
          <div className="pair">{input("name", s.complaint.name, { autoComplete: "name" })}{input("phone", s.complaint.phone, { type: "tel", maxLength: 20 })}</div>
          <div className="pair">{input("paid_amount", s.complaint.paid, { inputMode: "numeric", maxLength: 9 })}{input("paid_on", s.complaint.on, { type: "date" })}</div>
          <Field label={s.complaint.what}>{(id) => <textarea id={id} rows={4} maxLength={1500} value={form.what_happened} onChange={(e) => setForm({ ...form, what_happened: e.target.value })} />}</Field>
          <ErrorNote text={error} />
          <button className="button main" disabled={busy}>{busy ? s.complaint.writing : s.complaint.write}</button>
        </form>
      )}
      {letter && (
        <div className="letter">
          <Field label={s.complaint.edit}>{(id) => <textarea id={id} rows={16} value={letter} onChange={(e) => setLetter(e.target.value)} />}</Field>
          <div className="tools">
            <CopyButton text={letter} />
            <a className="button quiet" href={`mailto:helpline@mea.gov.in?subject=${encodeURIComponent(subject.replace(/^(Subject|विषय):\s*/, ""))}&body=${encodeURIComponent(body.join("\n").trim())}`}>{s.complaint.email}</a>
            <a className="button quiet" href="https://cybercrime.gov.in/" target="_blank" rel="noreferrer">{s.complaint.portal}</a>
          </div>
        </div>
      )}
    </section>
  );
}

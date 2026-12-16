import { useId, useState, type ReactNode } from "react";
import { api, type Claims, type Leg, type Report } from "../api";
import { CopyButton, ErrorNote, Field, errorText, useApp } from "../ui";

type Links = { trip: string; family: string };

function Step({ title, lead, children }: { title: string; lead?: string; children: ReactNode }) {
  const id = useId();
  return <section className="step" role="group" aria-labelledby={id}><div><h2 id={id}>{title}</h2>{lead && <p className="sub">{lead}</p>}</div><div className="step-fields">{children}</div></section>;
}

export function JourneyPage({ offer }: { offer: { claims: Claims; report: Report } | null }) {
  const { s, lang, meta } = useApp();
  const c = offer?.claims;
  const [form, setForm] = useState({
    traveller_name: "", traveller_phone: "", family_name: "", family_email: "", pin: "", help_pin: "", interval_minutes: 720,
    employer: c?.employer ?? "", agent_name: c?.agent_name ?? "", agent_licence: c?.licence ?? "", job_title: c?.job_title ?? "",
    agent_contact: [...(c?.phones ?? []), ...(c?.emails ?? [])].slice(0, 3).join(", "),
  });
  const [legs, setLegs] = useState<Leg[]>([{ place: "", country: c?.country ?? "", date: null }]);
  const [links, setLinks] = useState<Links | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (key: keyof typeof form, value: string | number) => setForm((f) => ({ ...f, [key]: value }));
  const setLeg = (i: number, change: Partial<Leg>) => setLegs((all) => all.map((l, n) => (n === i ? { ...l, ...change } : l)));
  const input = (key: Exclude<keyof typeof form, "interval_minutes">, label: string, props: object = {}, hint?: string, optional = false) => (
    <Field label={label} hint={hint} optional={optional}>{(id, hintId) => (
      <input id={id} aria-describedby={hintId} value={form[key]} required={!optional} maxLength={80} {...props} onChange={(e) => set(key, e.target.value)} />)}</Field>
  );
  const pin = { inputMode: "numeric", pattern: "\\d{4,6}", minLength: 4, maxLength: 6, autoComplete: "off" };

  if (links) {
    const share = (url: string) => (
      <div className="tools"><CopyButton text={url} className="button main" /><a className="button quiet" target="_blank" rel="noreferrer" href={"https://wa.me/?text=" + encodeURIComponent(url)}>{s.report.whatsapp}</a></div>
    );
    return (
      <div className="narrow">
        <h1>{s.ready.title}</h1>
        <p className="lead">{s.ready.save}</p>
        <section className="card">
          <h2>{s.ready.traveller(form.traveller_name)}</h2>
          <p className="sub">{s.ready.travellerLead}</p>
          <code className="url">{links.trip}</code>{share(links.trip)}
        </section>
        <section className="card">
          <h2>{s.ready.family(form.family_name)}</h2>
          <p className="sub">{s.ready.familyLead}</p>
          <code className="url">{links.family}</code>
          <div className="tools"><CopyButton text={links.family} /><a className="button quiet" href={links.family} target="_blank" rel="noreferrer">{s.ready.open}</a></div>
        </section>
      </div>
    );
  }

  return (
    <div className="setup">
      <div className="intro"><h1>{s.setup.title}</h1><p className="lead">{s.setup.lead}</p></div>
      <form className="long card" onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        setError("");
        try {
          const open = offer?.report.findings.filter((f) => f.status === "contradicted" || f.status === "warning").map((f) => f.title[lang]) ?? [];
          const reply = await api.startJourney({ ...form, family_email: form.family_email || null, legs, visa: c?.visa ?? "", open_points: open });
          const base = window.location.origin + "/#/";
          setLinks({ trip: base + "trip/" + reply.traveller_token, family: base + "family/" + reply.family_token });
          window.scrollTo(0, 0);
        } catch (err) { setError(errorText(err, s)); } finally { setBusy(false); }
      }}>
        <Step title={s.setup.who}>
          <div className="pair">{input("traveller_name", s.setup.traveller)}{input("traveller_phone", s.setup.travellerPhone, { type: "tel", maxLength: 20 }, undefined, true)}</div>
          <div className="pair">{input("family_name", s.setup.family)}
            {meta?.email_alerts !== false ? input("family_email", s.setup.email, { type: "email" }, undefined, true) : <p className="hint aside">{s.setup.emailOff}</p>}</div>
        </Step>
        <Step title={s.setup.plan} lead={s.setup.planLead}>
          <ol className="legs">
            {legs.map((leg, i) => (
              <li key={i}>
                <Field label={s.setup.place}>{(id) => <input id={id} required minLength={2} maxLength={80} value={leg.place} onChange={(e) => {
                  const place = e.target.value;
                  const known = Object.entries(meta?.cities ?? {}).find(([n]) => n.toLowerCase() === place.trim().toLowerCase());
                  setLeg(i, known ? { place, country: known[1] } : { place });
                }} />}</Field>
                <Field label={s.setup.country}>{(id) => (
                  <select id={id} required value={leg.country} onChange={(e) => setLeg(i, { country: e.target.value })}>
                    <option value="">{s.claims.pick}</option>{meta?.countries.map((x) => <option key={x}>{x}</option>)}
                  </select>)}</Field>
                <Field label={s.setup.date} optional>{(id) => <input id={id} type="date" value={leg.date ?? ""} onChange={(e) => setLeg(i, { date: e.target.value || null })} />}</Field>
                {legs.length > 1 && <button type="button" className="text-button" onClick={() => setLegs(legs.filter((_, n) => n !== i))}>{s.setup.remove}</button>}
              </li>
            ))}
          </ol>
          {legs.length < 8 && <button type="button" className="button quiet" onClick={() => setLegs([...legs, { place: "", country: "", date: null }])}>{s.setup.addStop}</button>}
          <Field label={s.setup.often}>{(id) => (
            <select id={id} value={form.interval_minutes} onChange={(e) => set("interval_minutes", Number(e.target.value))}>
              {meta?.demo && [1, 2].map((m) => <option key={m} value={m}>{s.setup.minutes(m)}</option>)}
              {[6, 12, 24].map((h) => <option key={h} value={h * 60}>{s.setup.hours(h)}</option>)}
            </select>)}</Field>
        </Step>
        <Step title={s.setup.pins}>
          <div className="pair">{input("pin", s.setup.pin, pin, s.setup.pinHint)}{input("help_pin", s.setup.helpPin, pin, s.setup.helpHint)}</div>
        </Step>
        <Step title={s.setup.offer}>
          <div className="pair">{input("job_title", s.claims.job_title, { maxLength: 120 }, undefined, true)}{input("employer", s.claims.employer, { maxLength: 160 }, undefined, true)}</div>
          <div className="pair">{input("agent_name", s.claims.agent_name, { maxLength: 160 }, undefined, true)}{input("agent_contact", s.setup.contact, { maxLength: 200 }, undefined, true)}</div>
        </Step>
        <ErrorNote text={error} />
        <div className="step-end"><button className="button main big" disabled={busy}>{busy ? s.setup.creating : s.setup.create}</button></div>
      </form>
    </div>
  );
}

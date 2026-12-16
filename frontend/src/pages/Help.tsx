import { useEffect, useState } from "react";
import { api, type Contacts } from "../api";
import { ErrorNote, Field, SourceLink, errorText, formatDate, useApp } from "../ui";

/** The official table writes "66618819218" and "855- 92881676". Add the "+" people need to dial. */
const dialable = (n: string) => (/^[1-9]\d{10,12}$/.test(n) ? "+" + n : n.replace(/^([1-9]\d{1,2})-\s/, "+$1 "));

function Phone({ value, big }: { value: string; big?: boolean }) {
  const shown = dialable(value);
  const single = /^\+?[\d\s-]{8,18}$/.test(shown);
  return single ? <a className={big ? "number" : undefined} href={"tel:" + shown.replace(/[^\d+]/g, "")}>{shown}</a> : <b className={big ? "number" : undefined}>{shown}</b>;
}

export function ContactList({ contacts }: { contacts: Contacts }) {
  const { s, lang } = useApp();
  return (
    <div className="contacts">
      <section className="card">
        <h2>{s.help.india}</h2>
        <ul>
          {contacts.helplines.map((h) => (
            <li key={h.tel}><div><span>{h.name[lang]}</span><span className="hint">{h.note[lang]}</span></div><a className="number" href={`tel:${h.tel}`}>{h.phone}</a></li>
          ))}
        </ul>
        <SourceLink source={contacts.helpline_source} />
      </section>
      {contacts.missions.length > 0 && (
        <section className="card">
          <h2>{s.help.abroad}</h2>
          <ul>
            {contacts.missions.map((m) => (
              <li key={m.post}>
                <div><span>{m.post.replace("EoI", "Embassy of India").replace(/\b(A?)HCI/, (_, a) => (a ? "Assistant " : "") + "High Commission of India").replace(/\bCGI|\bCoI/, "Consulate of India")}, {m.country}</span>
                  {m.phone && m.phone !== m.mobile && <span className="hint">{s.help.phone} <Phone value={m.phone} /></span>}
                  {m.email && <span className="hint">{s.help.email} {m.email}</span>}</div>
                {m.mobile && <div className="call"><span className="hint">{s.help.mobile}</span><Phone value={m.mobile} big /></div>}
              </li>
            ))}
          </ul>
          <p className="source">{s.report.source}: <a href={contacts.mission_source.url} target="_blank" rel="noreferrer">{contacts.mission_source.title}</a>. {s.help.checked(formatDate(contacts.mission_source.date, lang))}</p>
        </section>
      )}
    </div>
  );
}

export function HelpPage() {
  const { s, meta } = useApp();
  const [country, setCountry] = useState("Thailand");
  const [contacts, setContacts] = useState<Contacts | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.contacts([country]).then((c) => { setContacts(c); setError(""); }).catch((e) => setError(errorText(e, s))); }, [country, s]);
  return (
    <div className="help-page">
      <div className="intro"><h1>{s.help.title}</h1><p className="lead">{s.help.lead}</p></div>
      <Field label={s.help.choose}>{(id) => (
        <select id={id} value={country} onChange={(e) => setCountry(e.target.value)}>
          {(meta?.countries ?? ["Thailand"]).filter((c) => c !== "India").map((c) => <option key={c}>{c}</option>)}
        </select>)}</Field>
      <ErrorNote text={error} />
      {contacts && <ContactList contacts={contacts} />}
      <section className="how"><h2>{s.help.how}</h2><p>{s.help.howLead}</p></section>
    </div>
  );
}

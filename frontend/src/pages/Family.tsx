import { useCallback, useEffect, useState } from "react";
import { ApiError, api, type FamilyView, type JourneyEvent } from "../api";
import { ErrorNote, SourceLink, errorText, formatDate, formatTime, useApp } from "../ui";
import { ContactList } from "./Help";

export function FamilyPage({ token }: { token: string }) {
  const { s, lang } = useApp();
  const [view, setView] = useState<FamilyView | null>(null);
  const [error, setError] = useState("");
  const [asking, setAsking] = useState(false);
  const [deleted, setDeleted] = useState(false);

  const load = useCallback(() => api.family(token).then((v) => { setView(v); setError(""); }).catch((e) => {
    if (e instanceof ApiError && e.status === 404) setView(null);
    setError(errorText(e, s));
  }), [token, s]);
  useEffect(() => {
    if (deleted) return;
    void load();
    const timer = setInterval(load, 20000);
    return () => clearInterval(timer);
  }, [load, deleted]);
  const alarm = !!view?.alerts.length;
  useEffect(() => {
    const before = document.title;
    if (alarm && view) document.title = "⚠ " + s.family.alarms[view.alerts[0].kind](view.traveller_name, view.alerts[0].place)[0];
    return () => { document.title = before; };
  }, [alarm, view, s]);

  if (deleted) return <div className="narrow"><h1>{s.family.deleted}</h1></div>;
  if (!view) return <div className="narrow">{error ? <ErrorNote text={error} /> : <p>{s.common.loading}</p>}</div>;

  const name = view.traveller_name;
  const isLive = (e: JourneyEvent) => e.lat !== undefined;
  /** The live location if there is one. A typed place is used only when there is nothing better. */
  const where = (e: JourneyEvent): string => {
    if (e.risk) return s.family.near(e.risk);
    if ((e.borders?.length ?? 0) > 1) return s.family.border(e.borders!.join(" / "));
    if (isLive(e)) return (e.near ? s.family.near([...new Set([e.near, e.country])].filter(Boolean).join(", ")) : e.country) ?? `${e.lat}, ${e.lon}`;
    return [e.place, e.country].filter((v, i, all) => v && all.indexOf(v) === i).join(", ") || s.family.noPlace;
  };
  const moves = view.events.filter((e) => ["checkin", "help", "ended"].includes(e.kind));
  const last = moves.at(-1);
  const lastLive = moves.filter(isLive).at(-1);
  const describe = (e: JourneyEvent) => `${where(e)}, ${formatTime(e.at, lang)}` + (isLive(e) ? ` (${e.lat}, ${e.lon})` : `. ${s.family.notLive}`);
  const f = s.family.fields;
  const rows: [string, string][] = [
    [f.traveller, name], [f.phone, view.traveller_phone],
    [f.last, last ? describe(last) : s.family.noPlace], [f.live, lastLive && lastLive !== last ? describe(lastLive) : ""],
    [f.job, view.job_title], [f.employer, view.employer], [f.agent, view.agent_name], [f.licence, view.agent_licence],
    [f.contact, view.agent_contact], [f.visa, view.visa ? s.claims.visas[view.visa as "tourist" | "work"] : ""], [f.open, view.open_points.join("; ")],
  ];

  return (
    <div className="family">
      {alarm ? (
        <section className="alarm" role="alert">
          {view.alerts.map((a, i) => {
            const [title, detail] = s.family.alarms[a.kind](name, a.place, last && where(last));
            const Title = i === 0 ? "h1" : "h2";
            return <div key={a.kind}><Title>{title}</Title><p>{detail} <span className="at">{formatTime(a.at, lang)}</span></p>{a.source && <SourceLink source={a.source} />}</div>;
          })}
        </section>
      ) : (
        <section className={view.ended_at ? "calm ended" : "calm"}>
          <h1>{view.ended_at ? s.family.ended(name) : s.family.ok(name)}</h1>
          <p className="lead">{view.ended_at ? s.family.endedLead : s.family.okLead(formatTime(view.next_due_at, lang))}</p>
        </section>
      )}
      <ErrorNote text={error} />

      {alarm && <section className="card steps"><h2>{s.family.now}</h2><ol>{s.family.steps.map((x) => <li key={x}>{x}</li>)}</ol></section>}

      <div className="columns">
        <section className="card">
          <h2>{s.family.track}</h2>
          <p className="hint no-print">{s.family.updated}</p>
          <ol className="line">
            {view.events.map((e, i) => (
              <li key={i} className={e.kind === "help" || e.risk ? "bad" : e.kind === "wrong_pin" || e.mismatch || e.no_location ? "warn" : "done"}>
                <strong>{s.family.events[e.kind]}</strong> <time dateTime={e.at}>{formatTime(e.at, lang)}</time>
                {["checkin", "help", "ended"].includes(e.kind) && <p>{where(e)}{(e.accuracy_m ?? 0) >= 1000 && `, ${s.family.accuracy(Math.round(e.accuracy_m! / 1000))}`}{isLive(e) && <> <a href={`https://www.openstreetmap.org/?mlat=${e.lat}&mlon=${e.lon}#map=12/${e.lat}/${e.lon}`} target="_blank" rel="noreferrer">{s.family.map}</a></>}</p>}
                {isLive(e) && e.place && <p>{s.family.typed(e.place)}</p>}
                {e.no_location && <p>{s.family.notLive}</p>}
                {e.note && <p><q>{e.note}</q></p>}
              </li>
            ))}
            {view.legs.map((l, i) => (
              <li key={"p" + i} className="planned"><strong>{l.place}, {l.country}</strong> <span>{s.family.planned}{l.date && `, ${formatDate(l.date, lang)}`}</span></li>
            ))}
          </ol>
        </section>
        <section className="card">
          <h2>{s.family.file}</h2>
          <dl className="file-rows">{rows.filter(([, v]) => v).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
          <button type="button" className="button main no-print" onClick={() => window.print()}>{s.family.print}</button>
        </section>
      </div>
      <ContactList contacts={view.contacts} />
      <section className="no-print delete">
        <p className="hint">{s.family.delLead(formatDate(view.delete_after, lang))}</p>
        {asking ? (
          <><p>{s.family.delSure}</p><div className="tools">
            <button type="button" className="button danger" onClick={() => api.deleteJourney(token).then(() => setDeleted(true)).catch((e) => setError(errorText(e, s)))}>{s.family.delYes}</button>
            <button type="button" className="button quiet" onClick={() => setAsking(false)}>{s.family.delNo}</button></div></>
        ) : <button type="button" className="text-button" onClick={() => setAsking(true)}>{s.family.del}</button>}
      </section>
    </div>
  );
}

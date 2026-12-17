import { useEffect, useRef, useState } from "react";
import { ApiError, api, type Trip } from "../api";
import { alreadyAllowed, findSpot, type NoLocation, type Spot } from "../location";
import { ErrorNote, Field, Icon, errorText, formatTime, useApp } from "../ui";

/** The traveller's page. It must never mention the help PIN: someone else may be reading the screen. */
export function TripPage({ token }: { token: string }) {
  const { s, lang } = useApp();
  const [trip, setTrip] = useState<Trip | null>(null);
  const [error, setError] = useState("");
  const [pin, setPin] = useState("");
  const [place, setPlace] = useState("");
  const [note, setNote] = useState("");
  const [end, setEnd] = useState(false);
  const [live, setLive] = useState<"" | "busy" | "on" | NoLocation>("");
  const form = useRef<HTMLFormElement>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  useEffect(() => { api.trip(token).then(setTrip).catch((e) => setError(errorText(e, s))); }, [token]); // eslint-disable-line

  const locate = async (): Promise<Spot | null> => {
    setLive("busy");
    const found = await findSpot();
    setLive(typeof found === "string" ? found : "on");
    return typeof found === "string" ? null : found;
  };
  // Ask only if the phone already allows it. Otherwise the page explains first.
  useEffect(() => { void alreadyAllowed().then((yes) => { if (yes) void locate(); }); }, []);

  if (!trip) return <div className="narrow">{error ? <ErrorNote text={error} /> : <p>{s.common.loading}</p>}</div>;
  if (trip.ended) return <div className="phone"><h1>{s.trip.ended}</h1><p className="lead">{s.trip.endedLead}</p></div>;

  const missing = live === "blocked" || live === "unavailable" || live === "insecure" ? live : null;

  /** Each check-in takes a new position. A typed place never replaces it. */
  const send = async (withoutLocation: NoLocation | null) => {
    if (busy || !form.current?.reportValidity()) return;
    setBusy(true);
    setError("");
    try {
      const spot = withoutLocation ? null : await locate();
      if (!spot && !withoutLocation) return; // the page now shows why, and keeps the PIN
      setTrip(await api.checkIn(token, { pin, place, note, end, ...(spot ?? { no_location: withoutLocation }) }));
      setDone(true);
      setPin(""); setPlace(""); setNote("");
    } catch (err) {
      setError(err instanceof ApiError && err.status === 0 ? s.trip.offline : errorText(err, s));
      setPin("");
    } finally { setBusy(false); }
  };

  return (
    <div className="phone trip">
      <h1>{s.trip.hello(trip.traveller_name)}</h1>
      <dl className="times">
        <div><dt>{s.trip.next}</dt><dd>{formatTime(trip.next_due_at, lang)}</dd></div>
        <div><dt>{s.trip.last}</dt><dd>{trip.last_check_in_at ? formatTime(trip.last_check_in_at, lang) : s.trip.never}</dd></div>
      </dl>
      {done ? (
        <section className="card" role="status">
          <h2>{s.trip.done}</h2><p>{s.trip.doneLead}</p>
          <button type="button" className="button quiet" onClick={() => setDone(false)}>{s.trip.another}</button>
        </section>
      ) : (
        <form ref={form} className="card" autoComplete="off" onSubmit={(e) => { e.preventDefault(); void send(null); }}>
          <div className={missing ? "live off" : live === "on" ? "live on" : "live"} role="status">
            <Icon name="pin" />
            <p>{missing ? s.trip.noLocation[missing] : live === "on" ? s.trip.located : live === "busy" ? s.trip.locating : s.trip.live}</p>
            {live === "" && <button type="button" className="text-button" onClick={() => void locate()}>{s.trip.locate}</button>}
          </div>
          <Field label={s.trip.place} optional>{(id) => <input id={id} value={place} maxLength={80} onChange={(e) => setPlace(e.target.value)} />}</Field>
          <Field label={s.trip.note} optional>{(id) => <input id={id} value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} />}</Field>
          <Field label={s.trip.pin}>{(id) => <input id={id} className="pin" type="password" inputMode="numeric" pattern="\d{4,6}" minLength={4} maxLength={6} required autoComplete="off" value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))} />}</Field>
          <label className="tick"><input type="checkbox" checked={end} onChange={(e) => setEnd(e.target.checked)} /> {s.trip.end}</label>
          <ErrorNote text={error} />
          <button className="button main big" disabled={busy}>
            {busy ? (live === "busy" ? s.trip.locating : s.trip.sending) : missing ? s.trip.retry : end ? s.trip.submitEnd : s.trip.submit}</button>
          {missing && !busy && (
            <><button type="button" className="button quiet big" onClick={() => void send(missing)}>{end ? s.trip.withoutEnd : s.trip.without}</button>
              <p className="hint">{s.trip.withoutNote}</p></>
          )}
        </form>
      )}
      <section>
        <h2>{s.trip.plan}</h2>
        <ul className="plain">{trip.legs.map((l, i) => <li key={i}>{l.place}, {l.country}</li>)}</ul>
      </section>
    </div>
  );
}

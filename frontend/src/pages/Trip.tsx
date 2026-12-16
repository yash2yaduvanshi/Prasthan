import { useEffect, useState } from "react";
import { ApiError, api, type Trip } from "../api";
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
  const [spot, setSpot] = useState<{ lat: number; lon: number; accuracy_m: number } | null>(null);
  const [locating, setLocating] = useState<"" | "busy" | "failed">("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  useEffect(() => { api.trip(token).then(setTrip).catch((e) => setError(errorText(e, s))); }, [token]); // eslint-disable-line

  if (!trip) return <div className="narrow">{error ? <ErrorNote text={error} /> : <p>{s.common.loading}</p>}</div>;
  if (trip.ended) return <div className="phone"><h1>{s.trip.ended}</h1><p className="lead">{s.trip.endedLead}</p></div>;

  const locate = () => {
    if (!navigator.geolocation) return setLocating("failed");
    setLocating("busy");
    navigator.geolocation.getCurrentPosition(
      (p) => { setSpot({ lat: p.coords.latitude, lon: p.coords.longitude, accuracy_m: p.coords.accuracy }); setLocating(""); },
      () => setLocating("failed"), { enableHighAccuracy: true, timeout: 15000 });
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
        <form className="card" autoComplete="off" onSubmit={async (e) => {
          e.preventDefault();
          setBusy(true);
          setError("");
          try {
            setTrip(await api.checkIn(token, { pin, place, note, end, ...spot }));
            setDone(true);
            setPlace(""); setNote(""); setSpot(null);
          } catch (err) {
            setError(err instanceof ApiError && err.status === 0 ? s.trip.offline : errorText(err, s));
          } finally { setBusy(false); setPin(""); }
        }}>
          <Field label={s.trip.place}>{(id) => <input id={id} value={place} maxLength={80} onChange={(e) => setPlace(e.target.value)} />}</Field>
          <button type="button" className="button quiet" disabled={locating === "busy" || !!spot} onClick={locate}>
            <Icon name="pin" />{spot ? s.trip.located : locating === "busy" ? s.trip.locating : s.trip.locate}</button>
          {locating === "failed" && <p className="hint">{s.trip.noLocation}</p>}
          <Field label={s.trip.note} optional>{(id) => <input id={id} value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} />}</Field>
          <Field label={s.trip.pin}>{(id) => <input id={id} className="pin" type="password" inputMode="numeric" pattern="\d{4,6}" minLength={4} maxLength={6} required autoComplete="off" value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))} />}</Field>
          <label className="tick"><input type="checkbox" checked={end} onChange={(e) => setEnd(e.target.checked)} /> {s.trip.end}</label>
          <ErrorNote text={error} />
          <button className="button main big" disabled={busy}>{busy ? s.trip.sending : end ? s.trip.submitEnd : s.trip.submit}</button>
        </form>
      )}
      <section>
        <h2>{s.trip.plan}</h2>
        <ul className="plain">{trip.legs.map((l, i) => <li key={i}>{l.place}, {l.country}</li>)}</ul>
      </section>
    </div>
  );
}

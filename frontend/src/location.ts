/** The phone's position right now. Every check-in asks for it. */
export type Spot = { lat: number; lon: number; accuracy_m: number };
export type NoLocation = "blocked" | "unavailable" | "insecure";

const ask = (precise: boolean, timeout: number) => new Promise<Spot>((found, failed) =>
  navigator.geolocation.getCurrentPosition(
    (p) => found({ lat: p.coords.latitude, lon: p.coords.longitude, accuracy_m: p.coords.accuracy }),
    failed, { enableHighAccuracy: precise, timeout, maximumAge: 0 }));

/** Gives a position, or the reason there is none. It always answers, so a call for help can't get stuck here. */
export async function findSpot(): Promise<Spot | NoLocation> {
  if (!window.isSecureContext) return "insecure";
  if (!navigator.geolocation) return "unavailable";
  const reason = (error: GeolocationPositionError): NoLocation => (error.code === error.PERMISSION_DENIED ? "blocked" : "unavailable");
  const search = ask(true, 15000).catch((error: GeolocationPositionError) =>
    reason(error) === "blocked" ? "blocked" as const : ask(false, 10000).catch(reason));
  // Some browsers never answer if the person closes the permission question.
  const limit = new Promise<NoLocation>((done) => setTimeout(() => done("unavailable"), 30000));
  return Promise.race([search, limit]);
}

export async function alreadyAllowed(): Promise<boolean> {
  try {
    return (await navigator.permissions.query({ name: "geolocation" })).state === "granted";
  } catch {
    return false;
  }
}

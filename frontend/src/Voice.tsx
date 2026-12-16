import { useEffect, useRef, useState } from "react";
import { ApiError, api, type Lang } from "./api";
import { MAX_SECONDS, MicError, record, type Recording } from "./recorder";
import { Icon, useApp } from "./ui";

/** Two buttons, then a recording panel with a live level, so it is always clear what is happening. */
export function Voice({ disabled, onText, onError }: { disabled: boolean; onText: (text: string) => void; onError: (message: string) => void }) {
  const { s } = useApp();
  const v = s.voice;
  const [state, setState] = useState<"idle" | "asking" | "recording" | "reading">("idle");
  const [seconds, setSeconds] = useState(0);
  const [level, setLevel] = useState(0);
  const recording = useRef<Recording | null>(null);
  const speech = useRef<Lang>("hi");
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; recording.current?.cancel(); recording.current = null; }; }, []);

  useEffect(() => {
    if (state !== "recording") return;
    const began = Date.now();
    const timer = setInterval(() => {
      setLevel(recording.current?.level() ?? 0);
      const passed = Math.floor((Date.now() - began) / 1000);
      setSeconds(passed);
      if (passed >= MAX_SECONDS) void finish();
    }, 100);
    return () => clearInterval(timer);
  }, [state]); // eslint-disable-line

  async function start(lang: Lang) {
    onError("");
    speech.current = lang;
    setState("asking");
    try {
      const started = await record();
      if (!alive.current) return started.cancel();
      recording.current = started;
      setSeconds(0);
      setState("recording");
    } catch (e) {
      setState("idle");
      onError(v.problems[e instanceof MicError ? e.problem : "failed"]);
    }
  }

  async function finish() {
    const current = recording.current;
    recording.current = null;
    if (!current) return;
    setState("reading");
    try {
      const sound = await current.finish();
      if (!sound) onError(v.silent);
      else onText((await api.speech(sound, speech.current)).text);
    } catch (e) {
      const code = e instanceof ApiError ? e.message : "";
      onError(code === "offline" ? s.common.offline : code === "no_speech" ? v.noSpeech : code === "voice_not_set_up" ? v.notSetUp : v.problems.failed);
    } finally {
      if (alive.current) setState("idle");
    }
  }

  if (state === "idle") {
    return (["hi", "en"] as const).map((lang) => (
      <button key={lang} type="button" className="tool" aria-label={v.speak[lang]} disabled={disabled} onClick={() => void start(lang)}><Icon name="mic" /><span className="wide">{v.speak[lang]}</span><span className="tight">{v.short[lang]}</span></button>
    ));
  }
  return (
    <div className="voice" role="status">
      {state === "asking" && <p>{v.asking}</p>}
      {state === "reading" && <p>{v.reading}</p>}
      {state === "recording" && (
        <>
          <p><strong>{v.listening[speech.current]}</strong> <span className="clock">{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</span></p>
          <div className="level" aria-hidden="true"><i style={{ width: `${Math.round(level * 100)}%` }} /></div>
          <p className="hint">{v.hint}</p>
          <div className="tools">
            <button type="button" className="button main" onClick={() => void finish()}>{v.done}</button>
            <button type="button" className="button quiet" onClick={() => { recording.current?.cancel(); recording.current = null; setState("idle"); }}>{v.cancel}</button>
          </div>
        </>
      )}
    </div>
  );
}

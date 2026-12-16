// Records the microphone and returns a 16 kHz mono WAV, which the server's speech engine needs.

export const MAX_SECONDS = 90;
export type MicProblem = "blocked" | "missing" | "busy" | "insecure" | "failed";
export class MicError extends Error {
  constructor(public problem: MicProblem) { super(problem); }
}

export type Recording = {
  /** Current loudness, 0 to 1 */
  level: () => number;
  /** Stops and returns the sound, or null if the microphone sent only silence */
  finish: () => Promise<Blob | null>;
  cancel: () => void;
};

export async function record(): Promise<Recording> {
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") throw new MicError(window.isSecureContext ? "failed" : "insecure");
  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  } catch (e) {
    const name = (e as DOMException).name;
    throw new MicError(name === "NotAllowedError" ? "blocked" : name === "NotFoundError" ? "missing" : name === "NotReadableError" ? "busy" : "failed");
  }
  const audio = new AudioContext();
  void audio.resume();
  const meter = audio.createAnalyser();
  meter.fftSize = 1024;
  audio.createMediaStreamSource(stream).connect(meter);
  const wave = new Float32Array(meter.fftSize);
  const recorder = new MediaRecorder(stream);
  const chunks: Blob[] = [];
  recorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
  const stopped = new Promise<void>((done) => { recorder.onstop = () => done(); });
  recorder.start(500);

  const close = () => {
    if (recorder.state !== "inactive") recorder.stop();
    stream.getTracks().forEach((t) => t.stop());
  };
  return {
    level: () => {
      meter.getFloatTimeDomainData(wave);
      return Math.min(1, Math.sqrt(wave.reduce((sum, v) => sum + v * v, 0) / wave.length) * 6);
    },
    finish: async () => {
      close();
      await stopped;
      try {
        const sound = await audio.decodeAudioData(await new Blob(chunks, { type: recorder.mimeType }).arrayBuffer());
        return await toWav(sound);
      } catch {
        throw new MicError("failed");
      } finally {
        void audio.close();
      }
    },
    cancel: () => { close(); void audio.close(); },
  };
}

async function toWav(sound: AudioBuffer): Promise<Blob | null> {
  const rate = 16000;
  const offline = new OfflineAudioContext(1, Math.max(1, Math.ceil(sound.duration * rate)), rate);
  const source = offline.createBufferSource();
  source.buffer = sound;
  source.connect(offline.destination);
  source.start();
  const samples = (await offline.startRendering()).getChannelData(0);
  const peak = samples.reduce((max, v) => Math.max(max, Math.abs(v)), 0);
  if (peak < 0.005) return null;
  const gain = Math.min(8, 0.8 / peak); // quiet laptop microphones
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
  const word = (at: number, text: string) => { for (let i = 0; i < text.length; i++) view.setUint8(at + i, text.charCodeAt(i)); };
  word(0, "RIFF"); view.setUint32(4, 36 + samples.length * 2, true); word(8, "WAVEfmt ");
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  word(36, "data"); view.setUint32(40, samples.length * 2, true);
  for (let i = 0; i < samples.length; i++) view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, samples[i] * gain)) * 32767, true);
  return new Blob([view], { type: "audio/wav" });
}

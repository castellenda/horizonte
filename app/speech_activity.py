"""r6: decide, per transcription block, whether the voice-activity filter (VAD) may be used.

Silero VAD is tuned for speech. On songs it marks most of the singing as "not speech":
in the reported case (a 3:07 song) it kept 43 s of 187 s, so Whisper never heard whole
verses and the transcript had 15 lines with long gaps and stopped at 2:45. Speech keeps
VAD (it skips silences and avoids hallucinations there). A block where the audio is
continuously active but VAD keeps much less than that is treated as music and is
transcribed without VAD - nothing is invented: Whisper simply hears all the audio.
"""
import wave

FRAME = 480                 # 30 ms at 16 kHz
ACTIVE_RMS = 0.01           # about -40 dBFS: the signal is not silence
MIN_ACTIVE = 0.5            # mostly non-silent block ...
MAX_SPEECH_SHARE = 0.6      # ... of which VAD keeps less than 60 %  -> music


def read_wav(path):
    import numpy as np
    with wave.open(str(path), 'rb') as stream:
        if stream.getframerate() != 16000 or stream.getnchannels() != 1 or stream.getsampwidth() != 2:
            raise ValueError('expected 16 kHz mono PCM')
        data = stream.readframes(stream.getnframes())
    return np.frombuffer(data, np.int16).astype(np.float32) / 32768


def measure(samples):
    """(active share, VAD speech share) of a 16 kHz mono float array."""
    import numpy as np
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    total = len(samples)
    if total < FRAME:
        return 0.0, 0.0
    frames = total // FRAME
    rms = np.sqrt((samples[:frames * FRAME].reshape(frames, FRAME) ** 2).mean(axis=1))
    active = float((rms > ACTIVE_RMS).mean())
    spans = get_speech_timestamps(samples, VadOptions())   # the same options the transcription uses
    speech = sum(span['end'] - span['start'] for span in spans) / total
    return active, float(speech)


def policy(path):
    """Return (use_vad, diagnostic) for a block's WAV file. Any failure keeps VAD (old behaviour)."""
    try:
        active, speech = measure(read_wav(path))
    except Exception as exc:  # never block a transcription on the measurement
        return True, dict(mode='speech', reason='measure-failed: ' + type(exc).__name__)
    music = active >= MIN_ACTIVE and speech < MAX_SPEECH_SHARE * active
    return (not music), dict(mode='music' if music else 'speech', active=round(active, 3), vad_speech=round(speech, 3))


def drop_low_confidence_repeats(segments, threshold=-0.5):
    """Without VAD, Whisper may loop on instrumental passages. Drop only a segment that
    repeats the previous text exactly AND has low confidence; real repeated lyrics with
    normal confidence stay."""
    kept, dropped = [], 0
    for segment in segments:
        text = segment['text'].strip().lower()
        if kept and text == kept[-1]['text'].strip().lower() and segment.get('avg_logprob', 0) < threshold:
            dropped += 1
            continue
        kept.append(segment)
    return kept, dropped

"""Streaming Fish Audio S3 Pro provider for COVAS:Next."""

import json
import os
import re
import struct
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from lib.PluginBase import PluginBase
from lib.PluginHelper import TTSModel
from lib.PluginSettingDefinitions import (
    ModelProviderDefinition, NumericalSetting, SettingsGrid, TextSetting,
)


MODEL = "s3-pro"
PROVIDER = "fish-s3-pro"
RATE = 24000
DEFAULT_GAIN_DB = -7.0
VOICE_TAG = re.compile(r"^\s*\[voice:([\w-]+)\]\s*", re.IGNORECASE)
DIRECTIONS = {
    "neutral": "", "confident": "confident", "amused": "amused",
    "sarcastic": "dry sarcasm, completely deadpan", "angry": "angry",
    "tense": "quiet suspense, tense and focused",
    "combat_tense": "urgent and focused, firm projection, no whispering",
    "scared": "scared", "shock": "shocked", "surprise": "surprised",
    "sad": "sad", "soft": "softly", "whisper": "whisper",
}


def prepare_text(text):
    match = VOICE_TAG.match(text)
    cue = DIRECTIONS.get(match[1].lower(), "") if match else ""
    spoken = text[match.end():].strip() if match else text.strip()
    return f"[{cue}] {spoken}" if cue and spoken else spoken


class MiddleFilter:
    # 24 kHz FFmpeg coefficients: lowpass=f=6500:p=1, highshelf=f=7000:g=-1.5.
    def __init__(self, gain_db):
        self.gain = 10 ** (gain_db / 20)
        self.low = self.x1 = self.x2 = self.y1 = self.y2 = 0.0
        self.tail = b""

    def feed(self, chunk):
        data = self.tail + chunk
        end = len(data) & ~1
        self.tail = data[end:]
        output = bytearray(end)
        low, x1, x2, y1, y2 = self.low, self.x1, self.x2, self.y1, self.y2
        for offset, (sample,) in enumerate(struct.iter_unpack("<h", data[:end])):
            low = 0.817626 * sample * self.gain + 0.182374 * low
            y = (3.475474 * low + 1.062117 * x1 + 0.081147 * x2
                 - 0.827007 * y1 - 0.045644 * y2) / 3.746087
            struct.pack_into("<h", output, 2 * offset, min(32767, max(-32768, round(y))))
            x1, x2, y1, y2 = low, x1, y, y1
        self.low, self.x1, self.x2, self.y1, self.y2 = low, x1, x2, y1, y2
        return bytes(output)


class FishTTSModel(TTSModel):
    def __init__(self, settings):
        super().__init__(MODEL, provider_name="Fish Audio S3 Pro")
        self.api_key = str(settings.get("api_key") or "").strip()
        self.gain_db = max(-20.0, min(0.0, float(settings.get("gain_db", DEFAULT_GAIN_DB))))
        self.lead_ms = max(0, min(300, int(settings.get("lead_ms", 200))))
        self.voice_id = str(settings.get("reference_id") or "").strip()

    def synthesize(self, text, voice):
        prepared = prepare_text(text)
        if not prepared:
            return
        key = self.api_key or os.environ.get("FISH_API_KEY", "").strip()
        if not key:
            raise RuntimeError("Enter a Fish Audio API key in TTS provider settings or set FISH_API_KEY.")
        if not self.voice_id:
            raise RuntimeError("Set a Fish Audio reference voice ID in TTS settings.")
        request = Request(
            "https://api.fish.audio/v1/tts",
            data=json.dumps({
                "text": prepared, "reference_id": self.voice_id, "language": "en",
                "format": "pcm", "sample_rate": RATE, "latency": "low",
                "temperature": 0.7, "top_p": 0.7,
            }).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                     "model": MODEL},
            method="POST",
        )
        dsp = MiddleFilter(self.gain_db)
        started = False
        try:
            with urlopen(request, timeout=20) as response:
                if response.headers.get_content_type() == "application/json":
                    raise RuntimeError("Fish returned JSON instead of PCM.")
                while chunk := response.read1(2048):
                    filtered = dsp.feed(chunk)
                    if not filtered:
                        continue
                    if not started:
                        started = True
                        if self.lead_ms:
                            yield bytes((RATE * self.lead_ms // 1000) * 2)
                    yield filtered
            if not started or dsp.tail:
                raise RuntimeError("Fish returned empty or incomplete PCM.")
        except HTTPError as exc:
            exc.close()
            raise RuntimeError(f"Fish Audio failed with HTTP {exc.code}.") from None
        except (URLError, TimeoutError):
            raise RuntimeError("Fish Audio connection failed or timed out.") from None


class FishTTSPlugin(PluginBase):
    def __init__(self, manifest):
        super().__init__(manifest)
        self.model_providers = [ModelProviderDefinition(
            kind="tts", id=PROVIDER, label="Fish Audio S3 Pro (paid, low latency)",
            settings_config=[SettingsGrid(key="settings", label="Settings", fields=[
                TextSetting(key="api_key", label="Fish Audio API Key", type="text",
                            readonly=False, placeholder="Enter your Fish Audio API key",
                            default_value="", max_length=256, min_length=None, hidden=True),
                TextSetting(key="reference_id", label="Fish voice ID", type="text",
                            readonly=False, placeholder="Enter your Fish Audio reference voice ID",
                            default_value="", max_length=160, min_length=None, hidden=False),
                NumericalSetting(key="gain_db", label="Output gain (dB)", type="number",
                                 readonly=False, placeholder="-7", default_value=DEFAULT_GAIN_DB,
                                 min_value=-20, max_value=0, step=0.5),
                NumericalSetting(key="lead_ms", label="Lead-in (ms)", type="number",
                                 readonly=False, placeholder="200", default_value=200,
                                 min_value=0, max_value=300, step=10),
            ])],
        )]

    def create_model(self, provider_id, settings):
        if provider_id != PROVIDER:
            raise ValueError("Unknown Fish Audio provider")
        return FishTTSModel(settings)

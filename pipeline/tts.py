"""Text-to-speech using edge-tts (free, no API key, supports vi-VN and zh-CN)."""
import asyncio
import os
import time

import edge_tts

VI_VOICE = "vi-VN-HoaiMyNeural"
ZH_VOICE = "zh-CN-XiaoxiaoNeural"

MAX_RETRIES = 3
RETRY_DELAY_S = 2.0


async def _say(text: str, voice: str, out_path: str) -> None:
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(out_path)


def _say_with_retry(text: str, voice: str, out_path: str) -> None:
    """edge-tts occasionally fails with NoAudioReceived / WSServerHandshakeError
    against Microsoft's endpoint for no reason tied to our input - just retry."""
    last_err: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            asyncio.run(_say(text, voice, out_path))
            return
        except Exception as e:
            last_err = e
            if os.path.exists(out_path):
                os.remove(out_path)
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_S * attempt)
    raise RuntimeError(
        f"edge-tts failed after {MAX_RETRIES} attempts for voice={voice!r}: {last_err}"
    ) from last_err


def synthesize_vi(text: str, out_path: str) -> str:
    _say_with_retry(text, VI_VOICE, out_path)
    return out_path


def synthesize_pinyin(pinyin_syllable: str, out_path: str) -> str:
    """Use the matching hanzi for correct tones if available; falls back to raw pinyin text."""
    _say_with_retry(pinyin_syllable, ZH_VOICE, out_path)
    return out_path


def build_voiceovers(episode: dict, out_dir: str) -> dict:
    """Generate one Vietnamese voiceover mp3 per character, returns {char: path}."""
    os.makedirs(out_dir, exist_ok=True)
    paths = {}
    for item in episode["characters"]:
        char = item["char"]
        out_path = os.path.join(out_dir, f"{char}.mp3")
        synthesize_vi(item["voiceover_vi"], out_path)
        paths[char] = out_path
    return paths

"""Generate an episode JSON (5 characters) by calling the Claude API."""
import json
import os
import re
import shutil
import subprocess

from anthropic import Anthropic

PROMPT_TEMPLATE = """Bạn là biên tập viên kênh dạy chữ Hán qua bộ thủ.
Với mỗi chữ Hán dưới đây, hãy trả về một đối tượng JSON theo đúng schema sau
(không thêm giải thích, không thêm markdown, chỉ trả JSON thuần):

{{
  "characters": [
    {{
      "char": "好",
      "pinyin": "hǎo",
      "han_viet": "Hảo",
      "meaning_vi": "tốt",
      "type": "hội ý",
      "components": [
        {{"radical": "女", "pinyin": "nǚ", "han_viet": "Nữ", "meaning_vi": "người phụ nữ", "position": "left", "color": "#E4572E"}},
        {{"radical": "子", "pinyin": "zǐ", "han_viet": "Tử", "meaning_vi": "đứa con", "position": "right", "color": "#2E86AB"}}
      ],
      "mnemonic_vi": "Mẹ ôm con là điều tốt",
      "example": {{"word": "你好", "pinyin": "nǐ hǎo", "meaning_vi": "xin chào"}},
      "voiceover_vi": "Nữ là người phụ nữ. Tử là đứa con. Ghép lại thành chữ Hảo, đọc là hǎo, nghĩa là tốt. Mẹ ôm con là điều tốt đẹp.",
      "duration_s": 11
    }}
  ]
}}

Quy tắc:
- "type" là "hội ý" (ghép nghĩa, như 好 明 休 男) hoặc "hình thanh" (bộ nghĩa + bộ âm, như 妈).
  Nếu là "hình thanh", mnemonic_vi và voiceover_vi phải nói rõ bộ nào chỉ âm, không bịa nghĩa ghép đẹp.
- "position" chỉ được là một trong: left, right, top, bottom, inside.
- Dùng đúng dữ liệu phân tách bộ thủ sau đây (không tự đoán): {decomposition}
- color: luân phiên giữa các mã màu cố định cho từng bộ, ví dụ "#E4572E", "#2E86AB", "#2E8B57", "#8E44AD".
- voiceover_vi dài khoảng 25-30 từ, theo mẫu: "[Bộ 1] là [nghĩa]. [Bộ 2] là [nghĩa]. Ghép lại thành chữ [Hán Việt], đọc là [pinyin], nghĩa là [nghĩa]. [Mẹo nhớ]."

Danh sách chữ cần sinh: {chars}
Trả về đúng {n} phần tử trong "characters", theo thứ tự đã cho.
"""


def load_decomposition(data_path: str, chars: list[str]) -> dict:
    with open(data_path, encoding="utf-8") as f:
        data = json.load(f)
    return {c: data[c] for c in chars if c in data}


def _extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object found in model output: {text[:200]}")
    return json.loads(match.group(0))


def _call_claude_cli(prompt: str) -> str:
    """Fall back to the local `claude` CLI (uses its own logged-in session, no API key needed)."""
    claude_bin = shutil.which("claude")
    if not claude_bin:
        raise RuntimeError(
            "Missing ANTHROPIC_API_KEY and the 'claude' CLI was not found on PATH."
        )
    result = subprocess.run(
        [claude_bin, "-p", prompt],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(f"claude CLI failed: {result.stderr.strip()}")
    return result.stdout


def generate_episode(chars: list[str], data_path: str, api_key: str | None = None) -> dict:
    """Call Claude to produce the characters[] block, then wrap it into a full episode."""
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")

    decomposition = load_decomposition(data_path, chars)
    missing = [c for c in chars if c not in decomposition]
    if missing:
        raise ValueError(
            f"Characters not found in decomposition dataset, add them to {data_path} first: {missing}"
        )

    prompt = PROMPT_TEMPLATE.format(
        decomposition=json.dumps(decomposition, ensure_ascii=False),
        chars=" ".join(chars),
        n=len(chars),
    )

    if api_key:
        client = Anthropic(api_key=api_key)
        response = client.messages.create(
            model="claude-sonnet-5-5",
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(block.text for block in response.content if block.type == "text")
    else:
        text = _call_claude_cli(prompt)

    parsed = _extract_json(text)

    episode = {
        "video_id": f"radicals_{'_'.join(chars)}",
        "title": f"5 chữ Hán ghép từ bộ thủ – {' '.join(chars)}",
        "format": {"aspect": "9:16", "duration_s": 60, "fps": 30},
        "hook": {"text": "Từ vựng HSK đơn giản hoá", "duration_s": 4},
        "characters": parsed["characters"],
        "outro": {"text": "Theo dõi để học 5 chữ mỗi ngày", "duration_s": 1},
    }
    return episode

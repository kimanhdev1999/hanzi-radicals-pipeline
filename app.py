import json
import os
import traceback

from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, url_for

from pipeline.generate import generate_episode
from pipeline.render import render_episode
from pipeline.tts import build_voiceovers
from pipeline.validate import validate_episode

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "hanzi_sample.json")
EPISODES_DIR = os.path.join(BASE_DIR, "episodes")

app = Flask(__name__)


def episode_dir(video_id: str) -> str:
    path = os.path.join(EPISODES_DIR, video_id)
    os.makedirs(path, exist_ok=True)
    return path


def list_episodes() -> list[dict]:
    items = []
    if not os.path.isdir(EPISODES_DIR):
        return items
    for video_id in sorted(os.listdir(EPISODES_DIR)):
        json_path = os.path.join(EPISODES_DIR, video_id, "episode.json")
        if os.path.exists(json_path):
            with open(json_path, encoding="utf-8") as f:
                episode = json.load(f)
            video_path = os.path.join(EPISODES_DIR, video_id, "video.mp4")
            items.append({
                "video_id": video_id,
                "title": episode.get("title", video_id),
                "chars": "".join(c["char"] for c in episode.get("characters", [])),
                "has_video": os.path.exists(video_path),
            })
    return items


@app.route("/")
def index():
    return render_template("index.html", episodes=list_episodes())


@app.route("/generate", methods=["POST"])
def generate():
    chars_raw = request.form.get("chars", "")
    chars = [c for c in chars_raw if not c.isspace()]
    api_key = request.form.get("api_key") or None

    try:
        episode = generate_episode(chars, DATA_PATH, api_key=api_key)
    except Exception as exc:
        return render_template("index.html", episodes=list_episodes(), error=str(exc)), 400

    out_dir = episode_dir(episode["video_id"])
    with open(os.path.join(out_dir, "episode.json"), "w", encoding="utf-8") as f:
        json.dump(episode, f, ensure_ascii=False, indent=2)

    return redirect(url_for("episode_detail", video_id=episode["video_id"]))


@app.route("/episodes/<video_id>")
def episode_detail(video_id):
    json_path = os.path.join(EPISODES_DIR, video_id, "episode.json")
    if not os.path.exists(json_path):
        return "Not found", 404
    with open(json_path, encoding="utf-8") as f:
        episode = json.load(f)
    video_exists = os.path.exists(os.path.join(EPISODES_DIR, video_id, "video.mp4"))
    return render_template(
        "episode.html",
        episode=episode,
        episode_json=json.dumps(episode, ensure_ascii=False, indent=2),
        video_exists=video_exists,
    )


@app.route("/episodes/<video_id>/validate", methods=["POST"])
def validate(video_id):
    json_path = os.path.join(EPISODES_DIR, video_id, "episode.json")
    with open(json_path, encoding="utf-8") as f:
        episode = json.load(f)
    errors = validate_episode(episode, DATA_PATH)
    return jsonify({"errors": errors})


@app.route("/episodes/<video_id>/render", methods=["POST"])
def render(video_id):
    out_dir = episode_dir(video_id)
    json_path = os.path.join(out_dir, "episode.json")
    with open(json_path, encoding="utf-8") as f:
        episode = json.load(f)

    errors = validate_episode(episode, DATA_PATH)
    if errors:
        return jsonify({"ok": False, "errors": errors}), 400

    try:
        voiceover_paths = build_voiceovers(episode, os.path.join(out_dir, "audio"))
        video_path = os.path.join(out_dir, "video.mp4")
        render_episode(episode, voiceover_paths, video_path)
    except Exception:
        return jsonify({"ok": False, "errors": [traceback.format_exc()]}), 500

    return jsonify({"ok": True})


@app.route("/episodes/<video_id>/video.mp4")
def episode_video(video_id):
    return send_from_directory(os.path.join(EPISODES_DIR, video_id), "video.mp4")


if __name__ == "__main__":
    app.run(debug=True, port=5050)

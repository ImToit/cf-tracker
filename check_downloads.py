import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

PROJECT_ID = "1667007"
BADGE_URL = f"https://img.shields.io/curseforge/dt/{PROJECT_ID}?style=flat"
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"]
HISTORY_PATH = Path(".cache/download-history.json")
SATURDAY_CRON = "0 9 * * 6"


def parse_badge_total(svg):
    text_nodes = [
        html.unescape(re.sub(r"<[^>]*>", "", value)).strip()
        for value in re.findall(r"<text\b[^>]*>([\s\S]*?)</text>", svg, re.I)
    ]
    for text in reversed(text_nodes):
        match = re.fullmatch(r"([\d,]+(?:\.\d+)?)\s*([KMB])?", text, re.I)
        if match:
            multiplier = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get(
                (match.group(2) or "").upper(), 1
            )
            total = round(float(match.group(1).replace(",", "")) * multiplier)
            if total < 0:
                raise ValueError("Shields returned a negative download total.")
            return total
    raise ValueError("Could not read the download total from the Shields badge.")


def load_history():
    if not HISTORY_PATH.exists():
        return []
    history = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    if not isinstance(history, list):
        raise ValueError("Download history must be a JSON list.")
    for snapshot in history:
        if (
            not isinstance(snapshot, dict)
            or not isinstance(snapshot.get("date"), str)
            or not isinstance(snapshot.get("total"), int)
        ):
            raise ValueError("Download history contains an invalid snapshot.")
    return history[-90:]


def save_history(history):
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(history[-90:], indent=2) + "\n",
        encoding="utf-8",
    )


def fetch_total():
    response = requests.get(
        BADGE_URL,
        headers={"Accept": "image/svg+xml"},
        timeout=30,
    )
    response.raise_for_status()
    return parse_badge_total(response.text)


def post_to_discord(content):
    response = requests.post(
        WEBHOOK_URL,
        json={"content": content, "allowed_mentions": {"parse": []}},
        timeout=30,
    )
    response.raise_for_status()


def format_change(value):
    if value < 0:
        return "counter decreased; baseline reset"
    return f"+{value:,}"


def send_daily_report():
    total = fetch_total()
    history = load_history()
    today = datetime.now(timezone.utc).date().isoformat()
    same_day = bool(history and history[-1]["date"] == today)
    previous = history[-2] if same_day and len(history) > 1 else (
        None if same_day else history[-1] if history else None
    )
    snapshot = {"date": today, "total": total}
    if same_day:
        history[-1] = snapshot
    else:
        history.append(snapshot)
    history = history[-90:]

    lines = [
        "**📊 Daily CurseForge download report**",
        f"Project total (approx.): **{total:,}**",
    ]
    if previous:
        lines.append(
            f"Estimated downloads since last report: **{format_change(total - previous['total'])}**"
        )
    else:
        lines.append("Daily trend: collecting the first baseline.")

    weekly_baseline = history[-8] if len(history) >= 8 else None
    if weekly_baseline:
        lines.append(
            f"Change over the last 7 report intervals: **{format_change(total - weekly_baseline['total'])}**"
        )
    else:
        lines.append("7-day trend: building history.")

    lines.append(
        "_Estimates use Shields' rounded project-wide total; they are not per-file counts._"
    )
    post_to_discord("\n".join(lines))
    save_history(history)


def send_release_reminder():
    post_to_discord(
        "🗓️ Saturday reminder: it's time to release the new version of the pack!"
    )


def main():
    history = load_history()
    save_history(history)
    if os.environ.get("GITHUB_EVENT_SCHEDULE") == SATURDAY_CRON:
        send_release_reminder()
    else:
        send_daily_report()


if __name__ == "__main__":
    main()

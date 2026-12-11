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


def format_change(value):
    if value < 0:
        return "counter decreased; baseline reset"
    if value == 0:
        return "➖ No change"
    return f"📈 +{value:,}"


def build_daily_embed(total, history, today):
    previous = history[-2] if len(history) > 1 else None
    week_baseline = history[-8] if len(history) >= 8 else None
    previous_week_baseline = history[-15] if len(history) >= 15 else None
    month_baseline = history[-31] if len(history) >= 31 else None
    today_label = datetime.fromisoformat(today).strftime("%A, %B %d, %Y")
    fields = [
        {
            "name": "📦 Project total",
            "value": f"**{total:,}** downloads",
            "inline": True,
        },
        {
            "name": "🕒 Since previous report",
            "value": (
                f"**{format_change(total - previous['total'])}**"
                if previous
                else "Collecting the first baseline"
            ),
            "inline": True,
        },
    ]

    if week_baseline:
        weekly_change = total - week_baseline["total"]
        elapsed_days = max(
            (
                datetime.fromisoformat(today).date()
                - datetime.fromisoformat(week_baseline["date"]).date()
            ).days,
            1,
        )
        fields.extend(
            [
                {
                    "name": "📅 Last 7 report intervals",
                    "value": f"**{format_change(weekly_change)}**",
                    "inline": True,
                },
                {
                    "name": "⚡ Average per day (7 intervals)",
                    "value": f"**{weekly_change / elapsed_days:,.1f}** downloads/day",
                    "inline": True,
                },
            ]
        )
        if previous_week_baseline:
            previous_week_change = (
                week_baseline["total"] - previous_week_baseline["total"]
            )
            momentum = weekly_change - previous_week_change
            momentum_label = (
                f"📈 +{momentum:,} vs prior interval"
                if momentum > 0
                else f"📉 {momentum:,} vs prior interval"
                if momentum < 0
                else "➖ Same as prior interval"
            )
            fields.append(
                {
                    "name": "🔄 Momentum vs previous 7 intervals",
                    "value": momentum_label,
                    "inline": True,
                }
            )
        else:
            fields.append(
                {
                    "name": "🔄 Momentum",
                    "value": "Building a second week of history",
                    "inline": True,
                }
            )
    else:
        fields.append(
            {
                "name": "📅 Weekly trend",
                "value": "Building history; available after 8 daily reports",
                "inline": False,
            }
        )

    if month_baseline:
        fields.append(
            {
                "name": "🗓️ Last 30 report intervals",
                "value": f"**{format_change(total - month_baseline['total'])}**",
                "inline": True,
            }
        )
    else:
        fields.append(
            {
                "name": "🗓️ Monthly trend",
                "value": "Building history; available after 31 daily reports",
                "inline": True,
            }
        )

    return {
        "title": "📊 CurseForge Download Report",
        "description": f"**Project {PROJECT_ID}**  •  {today_label}",
        "color": 0x5865F2,
        "fields": fields,
        "footer": {
            "text": "Rounded Shields.io project total · estimates, not per-file counts"
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def build_release_embed():
    return {
        "title": "🚀 Saturday Release Reminder",
        "description": "Time to release the new version of the pack!",
        "color": 0xFEE75C,
        "fields": [
            {
                "name": "Before publishing",
                "value": "Check the version, changelog, and pack files.",
                "inline": False,
            }
        ],
        "footer": {"text": "CurseForge pack release"},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def post_to_discord(content=None, embed=None):
    payload = {"allowed_mentions": {"parse": []}}
    if content:
        payload["content"] = content
    if embed:
        payload["embeds"] = [embed]
    response = requests.post(
        WEBHOOK_URL,
        json=payload,
        timeout=30,
    )
    response.raise_for_status()


def send_daily_report():
    total = fetch_total()
    history = load_history()
    today = datetime.now(timezone.utc).date().isoformat()
    same_day = bool(history and history[-1]["date"] == today)
    snapshot = {"date": today, "total": total}
    if same_day:
        history[-1] = snapshot
    else:
        history.append(snapshot)
    history = history[-90:]

    post_to_discord(embed=build_daily_embed(total, history, today))
    save_history(history)


def send_release_reminder():
    post_to_discord(embed=build_release_embed())


def main():
    history = load_history()
    save_history(history)
    if os.environ.get("GITHUB_EVENT_SCHEDULE") == SATURDAY_CRON:
        send_release_reminder()
    else:
        send_daily_report()


if __name__ == "__main__":
    main()

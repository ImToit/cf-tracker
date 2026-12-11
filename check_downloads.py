import os
import requests

MOD_IDS = [1667007]  # Replace with your CurseForge project IDs
WEBHOOK_URL = os.environ["DISCORD_WEBHOOK"]

response = requests.post(
    "https://fly.dev",
    json={"modIds": MOD_IDS},
    headers={"User-Agent": "DailyStatsBot/1.0"}
)
response.raise_for_status()
mods = response.json().get("data", [])

lines = ["**📊 Daily CurseForge Download Report**"]
total_downloads = 0

for mod in mods:
    name = mod["name"]
    downloads = mod["downloadCount"]
    total_downloads += downloads
    lines.append(f"• **{name}**: {downloads:,}")

lines.append(f"\n**Total Downloads:** {total_downloads:,}")

requests.post(WEBHOOK_URL, json={"content": "\n".join(lines)}).raise_for_status()

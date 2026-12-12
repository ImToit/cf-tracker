# cf-tracker

Sends a daily CurseForge download summary to Discord and a Saturday reminder to
release the pack. For this GitHub Actions setup, the only required secret is
`DISCORD_WEBHOOK`; the unused `worker/` prototype is not required.

## Setup

In the repository's **Settings → Secrets and variables → Actions**, add a
repository secret named `DISCORD_WEBHOOK` containing the Discord channel webhook
URL. No CurseForge API key or Discord bot is required.

The GitHub Actions workflow posts the report every day at **16:15 UTC** and the
release reminder every Saturday at **09:07 UTC**. GitHub Actions cron schedules
use UTC. The seven-minute offset avoids scheduling at the top of the hour, when
GitHub says scheduled runs are more likely to be delayed or dropped.

## Report limits

The report uses the public Shields.io downloads badge for project `1667007` (Toit PvP).
The Discord embed includes the approximate project total, change since the
previous report, 7- and 30-interval trends, average daily change, and weekly
momentum when enough history is available. It estimates these from a rounded
cumulative total, so the numbers are project-wide estimates, not exact or
per-file/version counts. GitHub Actions cache preserves the small history file
between runs. The first report establishes the baseline; longer trends appear
as history accumulates.

# cf-tracker

Sends a daily CurseForge download summary to Discord and a Saturday reminder to
release the pack. For this GitHub Actions setup, the only required secret is
`DISCORD_WEBHOOK`; the unused `worker/` prototype is not required.

## Setup

In the repository's **Settings → Secrets and variables → Actions**, add a
repository secret named `DISCORD_WEBHOOK` containing the Discord channel webhook
URL. No CurseForge API key or Discord bot is required.

The GitHub Actions workflow posts the report every day at **16:15 UTC** and the
release reminder every Saturday at **09:00 UTC**. GitHub Actions cron schedules
use UTC.

## Report limits

The report uses the public Shields.io downloads badge for project `1667007`.
It estimates the change since the previous report and the last seven report
intervals from a rounded cumulative total, so the numbers are project-wide
estimates and not exact or per-file counts. GitHub Actions cache preserves the
small history file between runs. The first report establishes the baseline.

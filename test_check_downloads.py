import os
import sys
import types
import unittest
from unittest.mock import patch


if "requests" not in sys.modules:
    try:
        import requests  # noqa: F401
    except ModuleNotFoundError:
        requests_stub = types.ModuleType("requests")
        requests_stub.get = lambda *args, **kwargs: None
        requests_stub.post = lambda *args, **kwargs: None
        sys.modules["requests"] = requests_stub

with patch.dict(os.environ, {"DISCORD_WEBHOOK": "https://example.invalid/webhook"}):
    import check_downloads


class DailyEmbedTests(unittest.TestCase):
    def test_builds_report_with_daily_weekly_monthly_and_momentum_fields(self):
        history = [
            {"date": f"2026-12-{day:02d}", "total": 1_000 + (day - 1) * 10}
            for day in range(1, 16)
        ]

        embed = check_downloads.build_daily_embed(
            total=1_140,
            history=history,
            today="2026-12-15",
        )

        self.assertIn("CurseForge Download Report", embed["title"])
        self.assertEqual(embed["color"], 0x5865F2)
        fields = {field["name"]: field["value"] for field in embed["fields"]}
        self.assertEqual(fields["📦 Project total"], "**1,140** downloads")
        self.assertEqual(fields["🕒 Since previous report"], "**📈 +10**")
        self.assertEqual(fields["📅 Last 7 report intervals"], "**📈 +70**")
        self.assertEqual(fields["⚡ Average per day (7 intervals)"], "**10.0** downloads/day")
        self.assertEqual(fields["🔄 Momentum vs previous 7 intervals"], "➖ Same as prior interval")
        self.assertTrue(any("Monthly trend" in name for name in fields))
        self.assertIn("not per-file counts", embed["footer"]["text"])

    def test_first_report_shows_baseline_instead_of_fabricating_daily_change(self):
        embed = check_downloads.build_daily_embed(
            total=654,
            history=[{"date": "2026-12-11", "total": 654}],
            today="2026-12-11",
        )

        fields = {field["name"]: field["value"] for field in embed["fields"]}
        self.assertEqual(fields["🕒 Since previous report"], "Collecting the first baseline")
        self.assertIn("Building history", fields["📅 Weekly trend"])

    def test_release_reminder_is_an_embed(self):
        embed = check_downloads.build_release_embed()

        self.assertIn("Saturday Release Reminder", embed["title"])
        self.assertIn("release the new version", embed["description"])
        self.assertTrue(embed["fields"])

    def test_webhook_posts_embed_payload_without_mentions(self):
        response = types.SimpleNamespace(raise_for_status=lambda: None)
        with patch.object(check_downloads.requests, "post", return_value=response) as post:
            check_downloads.post_to_discord(embed={"title": "Test"})

        self.assertEqual(
            post.call_args.kwargs["json"],
            {
                "allowed_mentions": {"parse": []},
                "embeds": [{"title": "Test"}],
            },
        )


if __name__ == "__main__":
    unittest.main()

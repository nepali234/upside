"""Tests for the scraper, using fake board responses (no network needed).

Run:  python3 -m unittest discover tests
"""
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scraper  # noqa: E402

CONFIG = json.loads((Path(__file__).resolve().parent.parent / "docs" / "companies.json").read_text())
FILTERS = CONFIG["filters"]


def j(title, location="Seattle, WA", jid="1"):
    return {"id": f"gh-x-{jid}", "title": title, "location": location, "url": f"https://x.test/{jid}"}


class FilterTests(unittest.TestCase):
    def keep(self, title, location="Seattle, WA"):
        return scraper.is_match(j(title, location), FILTERS)

    def test_keeps_right_level_software_roles(self):
        for t in ["Software Engineer", "Software Engineer II", "Backend Engineer, Core Technology",
                  "Member of Technical Staff - Systems", "2027 Early Career Software Engineer",
                  "Software Development Engineer - New Graduate", "Forward Deployed Engineer", "Forward-Deployed Engineer", "FDE, Healthcare", "Deployed Engineer",
                  "Site Reliability Engineer", "Embedded Software Engineer, Validation", "Autonomy Zip Perception SWE"]:
            self.assertTrue(self.keep(t), t)

    def test_drops_senior_and_non_software(self):
        for t in ["Senior Software Engineer", "Staff Software Engineer", "Sr. Backend Engineer",
                  "Engineering Manager", "Tech Lead, Platform", "Software Engineer Intern",
                  "Principal Engineer", "Software Engineer III", "Accounting Manager", "Fabricator",
                  "Propulsion Technician I", "Solutions Architect"]:
            self.assertFalse(self.keep(t), t)

    def test_seattle_area_is_home(self):
        for loc in ["Seattle, WA", "Bellevue, Washington", "US, WA, Redmond", "Kirkland, WA", "Everett, WA",
                    "Bothell", "Renton, WA", "Tacoma, WA", "SEA, SF, NY, Toronto", "NYC, Sea, SF, Tor",
                    "San Francisco · Seattle · Remote", "Seattle, WA · Atlanta · Costa Mesa"]:
            self.assertTrue(scraper.in_home(loc, FILTERS), loc)
            self.assertTrue(self.keep("Software Engineer", loc), loc)
        for loc in ["Remote (US)", "Austin, TX", "Washington, D.C.", "Everett, MA", "Kent, UK", ""]:
            self.assertFalse(scraper.in_home(loc, FILTERS), loc)

    def test_anywhere_in_the_us(self):
        for loc in ["Remote (US)", "US-Remote, Chicago", "San Francisco · Toronto", "Austin, TX", "Washington, D.C.",
                    "Everett, MA", "Costa Mesa, California, United States", "US, CA, Santa Clara", "NYC", "SF", "Remote",
                    "REMOTE", "Remote in USA", "Albuquerque, New Mexico", "Dublin, CA", "Vancouver, WA", "Portland, ME",
                    "Remote - US or Canada", "London · New York", "Indianapolis, Indiana", "Starbase, TX", "New York, NY (Hybrid)"]:
            self.assertTrue(self.keep("Software Engineer", loc), loc)
        for loc in ["3 Locations", "", "Kent, UK", "London, UK", "Toronto, ON", "Toronto, Ontario, CA", "Bangalore, IN",
                    "Bengaluru, Karnataka, India", "Berlin, DE", "Tel Aviv, IL", "Vancouver, BC", "Remote (EU)", "Remote in Canada",
                    "London · Remote", "Mexico City, Mexico", "Perth, WA, Australia", "San José Province, San José, Costa Rica", "Hybrid", "ONSITE OR HYBRID"]:
            self.assertFalse(self.keep("Software Engineer", loc), loc)

    def test_scope_home_goes_back_to_seattle_only(self):
        local = dict(FILTERS, location_scope="home")
        self.assertTrue(scraper.is_match(j("Software Engineer", "Seattle, WA"), local))
        self.assertFalse(scraper.is_match(j("Software Engineer", "Austin, TX"), local))


class FitCheckTests(unittest.TestCase):
    """The description filter: drop roles that ask for 4+ years, an active clearance, or a PhD."""
    def keep(self, description, title="Software Engineer"):
        return scraper.is_match(dict(j(title), description=description), FILTERS)

    def test_drops_roles_out_of_reach(self):
        for d in ["You have 5+ years of professional software engineering experience.",
                  "Minimum 4 years building distributed systems",
                  "At least five years of industry experience in backend development",
                  "4-6 years of experience with Go or Rust",
                  "8 or more years working on large-scale infrastructure",
                  "10+ years experience",
                  "Must possess an active U.S. Top Secret/SCI clearance.",
                  "Currently hold an active Secret security clearance",
                  "Active TS/SCI clearance is required",
                  "PhD in Computer Science or a related field is required.",
                  "This role requires a PhD."]:
            self.assertFalse(self.keep(d), d)

    def test_keeps_roles_within_reach(self):
        for d in ["1+ years of experience, or a strong internship.",
                  "2-4 years of experience building backend services",
                  "3+ years of experience; 5+ years is not needed",
                  "3 months - 2 years of technical work to include technical internship",
                  "Eligible to obtain and maintain an active U.S. Secret security clearance.",
                  "Must have the ability to obtain an active Top Secret clearance",
                  "BS, MS or PhD in Computer Science.",
                  "Founded 10 years ago, we have grown 4x in two years.",
                  "Salary range $140,000 - $190,000. 401(k) with 4% match.",
                  ""]:
            self.assertTrue(self.keep(d), d)

    def test_title_drops_phd_and_clearance_roles(self):
        self.assertFalse(scraper.is_match(j("Systems PhD - Software Engineer"), FILTERS))
        self.assertFalse(scraper.is_match(j("Software Engineer, Strategic Defense (Active Clearance)"), FILTERS))

    def test_why_not_names_the_reason(self):
        why = scraper.why_not(dict(j("Software Engineer"), description="Requires 6+ years of experience."), FILTERS)
        self.assertIn("6+ years of experience", why)


class FetcherTests(unittest.TestCase):
    def test_greenhouse(self):
        fake = {"jobs": [{"id": 5, "title": "Software Engineer", "location": {"name": "Seattle, WA"},
                          "absolute_url": "https://boards.greenhouse.io/x/jobs/5",
                          "first_published": "2026-10-20T09:00:00-04:00", "updated_at": "2026-10-21T10:00:00-04:00",
                          "content": "&lt;p&gt;You have &lt;strong&gt;2+ years&lt;/strong&gt; of experience &amp;amp; grit.&lt;/p&gt;"}]}
        with mock.patch.object(scraper, "http_json", return_value=fake) as call:
            out = scraper.fetch_greenhouse({"slug": "x"})
        self.assertIn("content=true", call.call_args[0][0])
        self.assertEqual(out, [{"id": "gh-x-5", "title": "Software Engineer", "location": "Seattle, WA",
                                "url": "https://boards.greenhouse.io/x/jobs/5", "postedAt": "2026-10-20T13:00:00Z",
                                "description": "You have 2+ years of experience & grit.."}])

    def test_lever(self):
        fake = [{"id": "abc", "text": "Software Engineer", "hostedUrl": "https://jobs.lever.co/x/abc", "createdAt": 1792076891429,
                 "categories": {"location": "San Diego", "allLocations": ["San Diego", "Boston"]}}]
        with mock.patch.object(scraper, "http_json", return_value=fake):
            out = scraper.fetch_lever({"slug": "x"})
        self.assertEqual(out[0]["location"], "San Diego · Boston")
        self.assertEqual(out[0]["postedAt"], "2026-10-15T15:08:11Z")
        self.assertEqual(out[0]["id"], "lv-x-abc")

    def test_lever_reads_requirement_lists(self):
        fake = [{"id": "abc", "text": "Software Engineer", "hostedUrl": "https://jobs.lever.co/x/abc",
                 "descriptionPlain": "Build drones.", "categories": {"location": "Seattle"},
                 "lists": [{"text": "What you'll need", "content": "<li>5+ years of C++ experience</li>"}]}]
        with mock.patch.object(scraper, "http_json", return_value=fake):
            out = scraper.fetch_lever({"slug": "x"})
        self.assertIn("5+ years of C++ experience", out[0]["description"])
        self.assertFalse(scraper.is_match(out[0], FILTERS))

    def test_ashby_skips_unlisted_and_merges_locations(self):
        fake = {"jobs": [
            {"id": "a1", "title": "MTS", "location": "New York", "isRemote": True, "publishedAt": "2026-07-31T18:56:39.246+00:00",
             "secondaryLocations": [{"location": "San Francisco"}], "jobUrl": "https://jobs.ashbyhq.com/x/a1"},
            {"id": "a2", "title": "Hidden", "isListed": False, "jobUrl": "https://jobs.ashbyhq.com/x/a2"}]}
        with mock.patch.object(scraper, "http_json", return_value=fake):
            out = scraper.fetch_ashby({"slug": "x"})
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["location"], "New York · San Francisco · Remote")
        self.assertEqual(out[0]["postedAt"], "2026-07-31T18:56:39Z")

    def test_workday_posted_text(self):
        now = datetime(2026, 10, 22, 13, 0, tzinfo=timezone.utc)
        day = lambda t: scraper.to_iso(scraper.workday_posted(t, now))[:10]
        self.assertEqual(day("Posted Today"), "2026-10-22")
        self.assertEqual(day("Posted Yesterday"), "2026-10-21")
        self.assertEqual(day("Posted 3 Days Ago"), "2026-10-19")
        self.assertEqual(day("Posted 30+ Days Ago"), "2026-09-22")
        self.assertIsNone(scraper.workday_posted("", now))
        self.assertIsNone(scraper.to_iso("not a date"))

    def test_workday_pages_and_builds_urls(self):
        page = {"jobPostings": [{"title": "Software Engineer", "locationsText": "US, CA, Santa Clara",
                                 "externalPath": "/job/US-CA-Santa-Clara/Software-Engineer_JR123"}]}
        with mock.patch.object(scraper, "http_json", return_value=page) as m:
            out = scraper.fetch_workday({"slug": "nvidia", "workday": {
                "host": "nvidia.wd5.myworkdayjobs.com", "tenant": "nvidia", "site": "Ext"}})
        self.assertEqual(m.call_count, 1)  # fewer than 20 results -> no second page
        self.assertEqual(out[0]["id"], "wd-nvidia-JR123")
        self.assertEqual(out[0]["url"], "https://nvidia.wd5.myworkdayjobs.com/en-US/Ext/job/US-CA-Santa-Clara/Software-Engineer_JR123")

    def test_workday_resolves_vague_locations(self):
        page = {"jobPostings": [{"title": "Software Engineer", "locationsText": "2 Locations",
                                 "externalPath": "/job/US-WA-Redmond/Software-Engineer_JR9"}]}
        detail = {"jobPostingInfo": {"location": "US, CA, Santa Clara", "additionalLocations": ["US, WA, Redmond"]}}
        calls = []
        def fake(url, body=None):
            calls.append(url)
            return detail if body is None else page
        with mock.patch.object(scraper, "http_json", side_effect=fake):
            out = scraper.fetch_workday({"slug": "nvidia", "workday": {
                "host": "nvidia.wd5.myworkdayjobs.com", "tenant": "nvidia", "site": "Ext"}})
        self.assertEqual(calls[1], "https://nvidia.wd5.myworkdayjobs.com/wday/cxs/nvidia/Ext/job/US-WA-Redmond/Software-Engineer_JR9")
        self.assertEqual(out[0]["location"], "US, CA, Santa Clara · US, WA, Redmond")
        self.assertTrue(scraper.is_match(out[0], FILTERS))


class RefreshTests(unittest.TestCase):
    CONF = {"filters": FILTERS, "companies": [
        {"name": "Acme", "board": "fake", "slug": "acme"},
        {"name": "Broken", "board": "boom", "slug": "b"},
        {"name": "Amazon", "board": "fake", "slug": "amzn"},
        {"name": "LinkOnly", "board": "link", "slug": "l"}]}

    def run_refresh(self, board_jobs, existing, now):
        def boom(c):
            raise TimeoutError("timed out")
        return scraper.refresh(self.CONF, existing, {"fake": lambda c: board_jobs, "boom": boom}, now=now)

    def test_new_seen_closed_and_errors(self):
        t1 = datetime(2026, 10, 22, 13, 0, tzinfo=timezone.utc)
        day1 = [j("Software Engineer", jid="1"), j("Senior Software Engineer", jid="2")]
        merged, new, errors = self.run_refresh(day1, [], t1)
        self.assertEqual([r["id"] for r in new], ["gh-x-1"])          # senior filtered out
        self.assertEqual(merged[0]["company"], "Acme")                 # Amazon never added
        self.assertEqual(len(errors), 1)                               # broken board reported, others continue
        self.assertIn("Broken", errors[0])

        t2 = t1 + timedelta(days=1)
        day2 = [j("Backend Engineer", jid="3")]                        # job 1 disappeared
        merged, new, _ = self.run_refresh(day2, merged, t2)
        self.assertEqual([r["id"] for r in new], ["gh-x-3"])
        old = next(r for r in merged if r["id"] == "gh-x-1")
        self.assertFalse(old["open"])
        self.assertEqual(old["firstSeen"], "2026-10-22T13:00:00Z")    # history kept

        t3 = t2 + timedelta(days=1)
        merged, new, _ = self.run_refresh([j("Software Engineer", jid="1"), j("Backend Engineer", jid="3")], merged, t3)
        self.assertEqual(new, [])                                      # reopened job isn't "new" again
        self.assertTrue(next(r for r in merged if r["id"] == "gh-x-1")["open"])

        # Posting dates: filled in when a board provides one, and the earliest date wins.
        with_date = [dict(j("Software Engineer", jid="1"), postedAt="2026-10-20T00:00:00Z"), j("Backend Engineer", jid="3")]
        merged, _, _ = self.run_refresh(with_date, merged, t3)
        self.assertEqual(next(r for r in merged if r["id"] == "gh-x-1")["postedAt"], "2026-10-20T00:00:00Z")
        later = [dict(j("Software Engineer", jid="1"), postedAt="2026-10-22T00:00:00Z"), j("Backend Engineer", jid="3")]
        merged, _, _ = self.run_refresh(later, merged, t3)
        self.assertEqual(next(r for r in merged if r["id"] == "gh-x-1")["postedAt"], "2026-10-20T00:00:00Z")

        # Saved jobs that no longer fit the filters (e.g. after narrowing locations) are dropped.
        stale = dict(merged[0], id="gh-x-99", location="London, UK")
        merged2, _, _ = self.run_refresh([], merged + [stale], t3)
        self.assertNotIn("gh-x-99", [r["id"] for r in merged2])

        # Fit Check: a saved job whose posting turns out to ask for 5+ years is dropped,
        # and descriptions are never written into jobs.json.
        too_senior = [dict(j("Software Engineer", jid="1"), description="5+ years of experience required."),
                      dict(j("Backend Engineer", jid="3"), description="New grads welcome.")]
        merged, new, _ = self.run_refresh(too_senior, merged, t3)
        self.assertEqual([r["id"] for r in merged], ["gh-x-3"])
        self.assertNotIn("description", merged[0])

        t4 = t3 + timedelta(days=61)
        merged, _, _ = self.run_refresh([], merged, t4)                # both close now...
        merged, _, _ = self.run_refresh([], merged, t4 + timedelta(days=61))
        self.assertEqual(merged, [])                                   # ...and are pruned after 60 days



class WiderNetTests(unittest.TestCase):
    """The Simplify feed adds roles beyond the watchlist without duplicating direct boards."""
    FEED = {"name": "Simplify New Grad", "type": "simplify", "url": "https://x.test/listings.json"}
    CONF = {"filters": FILTERS, "feeds": [FEED], "companies": [
        {"name": "Acme", "board": "fake", "slug": "acme"},
        {"name": "Microsoft", "board": "link", "slug": "microsoft"},
        {"name": "Helion", "board": "link", "slug": "helion", "aliases": ["Helion Energy"]}]}

    def listing(self, company, title="Software Engineer New Grad", loc="Seattle, WA", lid="1", **kw):
        return {"id": lid, "company_name": company, "title": title, "locations": [loc], "active": True,
                "is_visible": True, "url": f"https://x.test/{lid}", "date_posted": 1792800000, **kw}

    def run_feed(self, listings, existing=(), now=None):
        with mock.patch.object(scraper, "http_json", return_value=listings):
            return scraper.refresh(self.CONF, list(existing), {"fake": lambda c: []},
                                   now=now or datetime(2026, 10, 24, 13, tzinfo=timezone.utc))

    def test_adds_roles_from_any_company(self):
        merged, new, errors = self.run_feed([self.listing("Truveta")])
        self.assertEqual(errors, [])
        self.assertEqual([(r["company"], r["source"], r["id"]) for r in new], [("Truveta", "Simplify New Grad", "sf-simplify-1")])
        self.assertEqual(new[0]["postedAt"], "2026-10-24T00:00:00Z")   # feed dates are epoch seconds

    def test_filters_and_blocks_still_apply(self):
        listings = [self.listing("Truveta", title="Senior Software Engineer", lid="1"),
                    self.listing("Truveta", loc="London, UK", lid="2"),
                    self.listing("Truveta", lid="3", active=False),
                    self.listing("Amazon", lid="4"), self.listing("Zoox", lid="5"), self.listing("Twitch", lid="6")]
        _, new, _ = self.run_feed(listings)
        self.assertEqual(new, [])

    def test_no_duplicates_and_link_only_companies_get_filled(self):
        listings = [self.listing("Acme", lid="1"),             # read directly from its board already
                    self.listing("Microsoft", lid="2"),        # link-only card: the feed fills it in
                    self.listing("Helion Energy", lid="3")]    # matched through aliases
        _, new, _ = self.run_feed(listings)
        self.assertEqual(sorted(r["company"] for r in new), ["Helion", "Microsoft"])

    def test_roles_that_leave_the_feed_close_and_a_broken_feed_closes_nothing(self):
        merged, _, _ = self.run_feed([self.listing("Truveta")])
        merged, _, _ = self.run_feed([], merged)
        self.assertFalse(merged[0]["open"])
        merged, _, _ = self.run_feed([self.listing("Truveta")], merged)
        self.assertTrue(merged[0]["open"])
        with mock.patch.object(scraper, "http_json", side_effect=TimeoutError("down")):
            merged2, _, errors = scraper.refresh(self.CONF, merged, {"fake": lambda c: []})
        self.assertTrue(merged2[0]["open"])
        self.assertIn("Simplify New Grad", errors[0])

    def test_norm_name(self):
        self.assertEqual(scraper.norm_name("The Boeing Company"), "boeing")
        self.assertEqual(scraper.norm_name("WhatNot"), scraper.norm_name("Whatnot"))
        self.assertEqual(scraper.norm_name("Stripe, Inc."), "stripe")

    def test_watchlist_config_is_valid(self):
        for c in CONFIG["companies"]:
            self.assertIn(c.get("tier", "wild"), ("safe", "middle", "wild"), c["name"])
            self.assertTrue(c["careersUrl"].startswith("https://"), c["name"])
        self.assertTrue(CONFIG["feeds"] and CONFIG["feeds"][0]["url"].startswith("https://"))
        for name, who in CONFIG["backers"].items():
            self.assertTrue(name and who, name)

    def test_top_list_companies_are_all_on_the_watchlist(self):
        top, names = CONFIG["topList"]["companies"], {c["name"] for c in CONFIG["companies"]}
        self.assertEqual(len(top), 50)
        self.assertEqual(len(set(top)), 50)
        self.assertEqual([n for n in top if n not in names], [])
        keys = [scraper.norm_name(n) for c in CONFIG["companies"] for n in [c["name"]] + c.get("aliases", [])]
        self.assertEqual(len(keys), len(set(keys)), "two companies share a name or alias")

    def test_seed_dates_are_readable(self):
        # The page ranks freshly seeded startups first; it reads "seed": {"round", "date": "YYYY" or "YYYY-MM"}.
        names = [c["name"] for c in CONFIG["companies"]]
        self.assertEqual(len(names), len(set(names)), "duplicate company name")
        for c in CONFIG["companies"]:
            seed = c.get("seed")
            if seed:
                self.assertTrue(seed.get("round"), c["name"])
                self.assertRegex(seed.get("date", ""), r"^20\d\d(-(0[1-9]|1[0-2]))?$", c["name"])


class HackerNewsTests(unittest.TestCase):
    """'Ask HN: Who is hiring?' through the free Algolia API. Same filters as every other source."""
    FEED = {"name": "Hacker News Who's Hiring", "type": "hn", "url": "https://hn.test/api/v1"}

    def post(self, cid, header, body="<p>We ship fast. New grads welcome.", **kw):
        return {"id": cid, "text": header + body, "created_at": "2026-10-01T15:00:00.000Z", **kw}

    def api(self, posts):
        def fake(url, *a, **kw):
            if "search_by_date" in url:
                return {"hits": [{"objectID": "900", "title": "Ask HN: Who wants to be hired? (October 2026)"},
                                 {"objectID": "901", "title": "Ask HN: Who is hiring? (October 2026)"}]}
            self.assertTrue(url.endswith("/items/901"), url)
            return {"id": 901, "children": posts}
        return fake

    def fetch(self, posts):
        with mock.patch.object(scraper, "http_json", side_effect=self.api(posts)):
            return scraper.fetch_hn(self.FEED)

    def test_reads_post_headers(self):
        jobs = self.fetch([
            self.post(1, "Acme Robotics (YC W22) | Software Engineer, Backend | Seattle, WA (ONSITE) | Full-time"),
            self.post(2, "Beta | https:&#x2F;&#x2F;beta.io | Founding Engineer (Bellevue)"),
            self.post(3, "Just a reply with no header"),
            {"id": 4, "text": None},                                  # deleted comment
            self.post(5, "Gamma | Marketing Lead | Seattle"),          # no engineering role
        ])
        self.assertEqual([(x["company"], x["title"], x["location"]) for x in jobs], [
            ("Acme Robotics", "Software Engineer, Backend", "Seattle, WA (ONSITE)"),
            ("Beta", "Founding Engineer (Bellevue)", "Founding Engineer (Bellevue)")])
        self.assertEqual(jobs[0]["id"], "hn-hn-1")
        self.assertEqual(jobs[0]["url"], "https://news.ycombinator.com/item?id=1")
        self.assertEqual(jobs[0]["postedAt"], "2026-10-01T15:00:00Z")
        self.assertIn("New grads welcome", jobs[0]["description"])

    def test_same_rules_apply(self):
        conf = {"filters": FILTERS, "feeds": [self.FEED], "companies": []}
        posts = [self.post(1, "Acme | Software Engineer | Seattle, WA"),
                 self.post(2, "Remote Co | Software Engineer | Remote (EU)"),                        # not in the US
                 self.post(3, "Senior Co | Senior Software Engineer | Seattle"),                    # too senior
                 self.post(4, "Fit Co | Software Engineer | Seattle", "<p>You have 6+ years of experience building APIs."),
                 self.post(5, "Amazon | Software Engineer | Seattle, WA")]                          # never
        with mock.patch.object(scraper, "http_json", side_effect=self.api(posts)):
            merged, new, errors = scraper.refresh(conf, [], {}, now=datetime(2026, 10, 24, tzinfo=timezone.utc))
        self.assertEqual(errors, [])
        self.assertEqual([(r["company"], r["source"]) for r in new], [("Acme", "Hacker News Who's Hiring")])
        self.assertNotIn("description", merged[0])

    def test_no_thread_is_an_error_not_a_crash(self):
        conf = {"filters": FILTERS, "feeds": [self.FEED], "companies": []}
        with mock.patch.object(scraper, "http_json", return_value={"hits": []}):
            _, _, errors = scraper.refresh(conf, [], {})
        self.assertIn("Hacker News", errors[0])


class GoogleTests(unittest.TestCase):
    """Google has no API: we read job links off its careers search page."""
    PAGE = (
        '<a href="jobs/results/84680705375642310-software-engineer-early-career-multiple-teams?q=software">x</a>'
        '<a href="jobs/results/84680705375642310-software-engineer-early-career-multiple-teams?q=software">dup</a>'
        '<a href="./jobs/results/123087196289671878-software-engineer-iii-google-cloud">y</a>'
        '<script>AF_initDataCallback({data:[["123087196289671878","Software Engineer III, Google Cloud",'
        '"https://www.google.com/about/careers/applications/signin?jobId=123"]]});</script>')

    def test_reads_links_and_titles(self):
        jobs = scraper.google_jobs(self.PAGE, "Seattle, WA, USA")
        self.assertEqual([(x["id"], x["title"], x["location"]) for x in jobs], [
            ("go-google-84680705375642310", "Software Engineer Early Career Multiple Teams", "Seattle, WA, USA"),
            ("go-google-123087196289671878", "Software Engineer III, Google Cloud", "Seattle, WA, USA")])
        self.assertTrue(jobs[0]["url"].startswith("https://www.google.com/about/careers/applications/jobs/results/846"))
        # Same filters: the level-III role is dropped, the early-career one kept.
        self.assertEqual([x["id"] for x in jobs if scraper.is_match(x, FILTERS)], ["go-google-84680705375642310"])

    def test_searches_each_office_and_fails_loudly_on_a_new_layout(self):
        urls = []
        def fake(url, timeout=30):
            urls.append(url)
            return self.PAGE if "Seattle" in url else ""
        with mock.patch.object(scraper, "http_text", side_effect=fake):
            jobs = scraper.fetch_google({"name": "Google", "slug": "google"})
        self.assertEqual(len(jobs), 2)
        self.assertTrue(any("Kirkland" in u for u in urls) and all("target_level=EARLY" in u for u in urls))
        with mock.patch.object(scraper, "http_text", return_value="<html>nothing</html>"):
            with self.assertRaises(ValueError):
                scraper.fetch_google({"name": "Google", "slug": "google"})


if __name__ == "__main__":
    unittest.main()

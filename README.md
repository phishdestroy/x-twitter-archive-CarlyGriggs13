# PhishDestroy · @CarlyGriggs13 Twitter archive

[![PhishDestroy. Search 163,921 records from November 2022 through February 2026.](assets/archive-readme/timeline.svg)](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/)

**[Search the archive](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/)** &nbsp; · &nbsp; [Download JSONL, gzip, 14.8 MB](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/archive/posts.jsonl.gz) &nbsp; · &nbsp; [SHA-256](archive/SHA256SUMS) &nbsp; · &nbsp; [Data guide](#data-guide)

Looking for a report we posted years ago? Enter a domain, a hashtag or a post ID. Select a month on the chart to narrow the results. Open a record to see the original text and, where available, its urlscan report. Download the matching rows in CSV, JSON, JSONL or TXT. No X account required.

**[Screenshots](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/) · [Posts](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/#view=posts) · [Domains](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/#view=domains) · [Numbered pages](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/web/page1.html)**

The gallery indexes 155,282 distinct urlscan references. It includes 155,015 unique report IDs from the main URL field and 267 additional references from post text and earlier collections. Images load directly from urlscan.io as you browse, so your browser contacts that service. Some historical images may be unavailable. Select a screenshot to enlarge it and use the arrow keys to move between images on the page. A screenshot is a record of a past scan.

## Three approvals later

Three times, X’s automated appeals system told us we’d done nothing wrong. Three times, we tried to log in. Still locked out.

After more than six months, even our main account, **[@Phish_Destroy](https://x.com/Phish_Destroy)**, is finally back.

Do we still need Twitter? Maybe the better question is whether Twitter wants us around.

We do owe X a thank-you, though. **The export finally worked.** We got our own posts back.

If you’ve been looking for an old **@CarlyGriggs13** report, or if you need the data for research, we can finally share it in a form you can use. Read one post, save a few hundred matching rows, or take the whole archive.

[Appeal history](https://phishdestroy.io/namesilo-killed-our-twitter) · [Mastodon](https://mastodon.social/@phishdestroy) · [Telegram](https://t.me/destroy_phish) · [Current threat feed](https://github.com/phishdestroy/destroylist)

## What’s here

The December 20, 2026 X export for **@CarlyGriggs13** contained 163,958 distinct records across nine files. We matched every ID against the export’s post headers and excluded 37 records marked as withheld. The remaining **163,921 records** span **November 22, 2022 to February 1, 2026** (UTC). Some months have no records.

| Contents | Count |
| --- | ---: |
| Posts | 157,819 |
| Replies | 57 |
| Reposts | 6,045 |
| Records with a recognized urlscan report | 155,535 |
| Distinct domain names extracted from the text | 139,935 |

This is a historical snapshot. The account restoration above concerns @Phish_Destroy. The dataset covers @CarlyGriggs13 only. The old 138,000+ figure described publication volume at an earlier point in time.

The new download contains post fields only. It excludes direct messages, deleted posts, account settings, contact lists and media files. Public mentions and shortened links remain in post text. In 23 records we replaced query values for `token` or `session` with `[redacted]`. Some reposts were already truncated in the export.

**Treat addresses as potentially unsafe.** A mention here does not establish a domain’s current status. The reader displays reported domains with `[.]` and leaves post text unlinked. Dataset fields contain plain domain names. X and urlscan links may stop working.

## Data guide

- **Spreadsheets** — In [the reader](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/), choose **Download data → All records** or **Unique domains with dates**. **Export** saves all matching rows across pages. Gallery exports include PNG links. TXT contains one image URL or one domain per line in the respective views. CSV uses UTF-8 with a BOM, and prefixes long numeric IDs and potential formula cells with an apostrophe.
- **Research** — [posts.jsonl.gz](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/archive/posts.jsonl.gz) contains one UTF-8 JSON object per line, newest first. IDs are strings. Use this version for the published text without spreadsheet escaping.
- **Offline** — Open `index.html` in a recent browser and choose `archive/posts.jsonl.gz` when prompted. The file stays on your device. The first page is available immediately. Remote screenshots still require an internet connection.

| Field | Meaning |
| --- | --- |
| `id`, `created_utc` | X record ID and UTC time in ISO 8601 |
| `type` | `repost` for text beginning with `RT @`, otherwise `reply` if a parent ID exists, or `post` |
| `text` | X’s exported `full_text` with the query redactions described above, including any t.co links |
| `domain` | First recognized name written with `[.]`, lowercased with ordinary dots. IP addresses and unrecognized patterns are left in text only |
| `urlscan` | First matching urlscan.io result URL from expanded links |
| `reply_to` | Parent post ID when supplied |
| `media_count` | Number of media entries listed by X |

Missing string fields are empty. The domain CSV gives the record count and earliest and latest UTC mention timestamps for each extracted name. Only one post explicitly states both registrar and registration date. These are attributed to that post and have not been verified against registry records. Empty fields indicate missing information. Mentions of registrars are not used as proof. It counts mentions in records, including reposts.

<details>
<summary><strong>Read the compressed data with Python</strong></summary>

```python
import gzip
import json

with gzip.open("archive/posts.jsonl.gz", "rt", encoding="utf-8") as source:
    for line in source:
        post = json.loads(line)
        if post["domain"] == "example.org":
            print(post["created_utc"], post["id"])
```

</details>

<details>
<summary><strong>Rebuild and verify this snapshot</strong></summary>

Use Python 3.10 or later. Keep the original unpacked X export outside the repository.

```sh
python tools/build.py "/path/to/unpacked-x-export"
python tools/verify.py
python tools/gallery.py
python tools/pages.py
```

The static pages use the original repository history at commit 87cca1e to preserve all 80,405 older card IDs. Run the scripts from the repository root. For local preview, run `python tools/preview.py` and open http://127.0.0.1:18746/. The optional `--export` argument takes the original export folder. It lets the local reader display the X attachment with a separate label if a report image fails to load. X attachments can differ from urlscan screenshots.

The builder checks the handle, rejects duplicate or missing IDs and reads only the account handle, tweet headers and tweet parts. It writes the gzip file, checksum and summary with a 20-row preview. The browser fetches the compressed file when needed and creates CSV downloads locally. Review the generated files and update the snapshot counts before publishing another export.

</details>

<details>
<summary><strong>Earlier collections and screenshots</strong></summary>

These historical files predate the X export and may overlap. They remain available for old links and comparisons.

[Preserved report pages](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/web/page1.html) · [CSV sample](CarlyGriggs13_tweets.csv) · [Domain list](domains.json) · [Wayback references](webarchive.json) · [Screenshot references](tweets_with_screenshots.txt) · [Tweet log](tweetfeed) · [Account screenshot](screen.png) · [Activity screenshot](screen2.png) · [Previous profile mirror](https://vanlett1.net/Phish_Destroy)

</details>

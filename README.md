# PhishDestroy · The @CarlyGriggs13 Twitter archive

[![Monthly activity from November 2022 to February 2026 · 163,921 records and 139,935 distinct names](assets/archive-readme/timeline.svg)](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/)

**[Get the plain domain list](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/archive/domains.txt)** · [Search posts](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/#view=posts) · [Browse screenshots](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/) · [Look up a domain](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/#view=domains)

## Three successful appeals. Still locked out.

Three times, X’s automated system approved our appeal. Three times, we tried to log in. Same locked account.

After more than six months, our main account **[@Phish_Destroy](https://x.com/Phish_Destroy)** is finally back. We spent a while asking ourselves whether we still needed Twitter. By the third approval, we were wondering whether Twitter wanted us around.

We do owe X a thank-you. The export finally worked, and we got our **@CarlyGriggs13** posts back.

Here’s what bothers us about leaving this work on a social network. Someone looking into a scam today might need a screenshot we posted two years ago. Whether they can find it shouldn’t depend on whether we can log in.

So we’ve put the reports here. You can look up a single name, check when it appeared, or take the whole dataset for your own research. You don’t need an X account.

## Take the data

| What you need | File | Size |
| --- | --- | ---: |
| 139,935 distinct names, one per line | [domains.txt](archive/domains.txt) | 2.8 MB |
| Mention counts, first and last dates, reported registration details where available | [domains.csv.zip](archive/domains.csv.zip) | 2.4 MB |
| 155,282 distinct urlscan screenshot URLs, one per line | [screenshots.txt.gz](archive/screenshots.txt.gz) | 3.2 MB |
| 163,921 posts, replies and reposts, newest first | [posts.jsonl.gz](archive/posts.jsonl.gz) | 14.8 MB |

[Verify the four downloads with SHA-256](archive/SHA256SUMS) · [Open the numbered HTML pages](https://phishdestroy.github.io/x-twitter-archive-CarlyGriggs13/web/page1.html)

**Just need the names?** `domains.txt` is sorted, deduplicated and lowercase. It keeps subdomains. Each line contains just the name, without a protocol, path or comment. The file uses ordinary dots. Treat the names as potentially unsafe.

**Looking for repeat mentions?** Open the CSV and filter `records` above 1. That gives you **13,398 names**. The two mention dates come from posts in this archive. A long gap between them tells you nothing about whether a site stayed online in between.

**Please check before blocking.** This list records what appeared in historical posts. Domains can change hands, and some posts quote other accounts. For current reports, see [PhishDestroy’s maintained feed](https://github.com/phishdestroy/destroylist).

## Find the evidence behind a report

- **Screenshots** — Select an image to enlarge it. Use the arrow keys to browse the page, or follow the urlscan link to the report. The browser requests images from urlscan.io. Some may no longer be available.
- **Posts** — Search for a domain, hashtag, mention or post ID. Both `example.org` and `example[.]org` work. Select a month on the chart to filter by date.
- **Domains** — Select a name to see matching posts. Choose **Registrar stated** to see the one record that explicitly supplies both registrar and registration date. It’s a repost. We haven’t independently verified that attribution.
- **Export** — Save all matches across pages as CSV, JSON, JSONL or TXT. TXT gives you names in the domain view, PNG links in the gallery and dated text in the post view.

## What the archive covers

The data comes from the December 20, 2026 export of **@CarlyGriggs13**. The account that regained access was **@Phish_Destroy**. Its timeline is separate.

We matched all 163,958 IDs in nine export files against X’s post headers. We excluded 37 records marked as withheld. The remaining **157,819 posts, 57 replies and 6,045 reposts** span November 22, 2022 through February 1, 2026 UTC. Some months have no entries.

The export contains 155,535 records with a recognized urlscan link. Several posts point to the same report. The gallery combines 155,015 distinct IDs from that field with 267 additional references from post text and earlier collections.

## Data guide

<details>
<summary><strong>Data fields and limitations</strong></summary>

The JSONL file contains one UTF-8 JSON object per line. IDs are strings. Unavailable string fields are empty.

| Field | Meaning |
| --- | --- |
| `id`, `created_utc` | X record ID and UTC timestamp |
| `type` | Text starting with `RT @` is classified as a repost. A remaining record with a parent ID is a reply. The rest are posts |
| `text` | Exported text including shortened links. X truncated some reposts. We masked token or session values in 23 records |
| `domain` | First recognized name written with `[.]` in the text, normalized to ordinary dots. IP addresses stay in the post text |
| `urlscan` | First matching urlscan result URL in expanded links |
| `reply_to`, `media_count` | Parent post ID if supplied and number of media entries listed by X |

The domain files cover 157,347 records with an extracted name. Three of the extracted names contain underscores. We kept them as written. The CSV counts one occurrence per record, including reposts. The dates `first_mention_utc` and `last_mention_utc` describe the archive. Only `registered_utc_as_posted` refers to registration. Blank fields mean we lack explicit information. An @mention alone doesn’t identify a registrar.

CSV uses UTF-8 with a BOM. We prefix long numeric IDs and potential formula cells with an apostrophe for spreadsheets. The JSONL preserves string IDs without that prefix.

The downloads exclude direct messages, deleted posts, account settings, contacts and media binaries. Public mentions and historical links remain in post text.

</details>

<details>
<summary><strong>Use the files locally</strong></summary>

Open `index.html` in a recent browser and choose `archive/posts.jsonl.gz` when prompted. The file stays on your device. Remote screenshots still require a connection. Alternatively, run `python tools/preview.py` from the repository root and open [the local reader](http://127.0.0.1:18746/).

To check one name in the compressed export with Python, run this from the repository root.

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

Use Python 3.10 or later and a Git clone containing commit `87cca1e`. Keep the unpacked X export outside the repository. Run these commands from the repository root.

```sh
python tools/build.py "/path/to/unpacked-x-export"
python tools/gallery.py
python tools/verify.py
python tools/pages.py
```

The builder checks the account and IDs. The gallery script writes the domain files, screenshot links and checksums. The verifier compares the files with the post data and gallery index. The page generator preserves 80,405 earlier card IDs. The local preview accepts an optional `--export` folder to show X attachments when a remote image fails. The reader labels these separately because the two images can differ.

</details>

<details>
<summary><strong>Earlier collections and screenshots</strong></summary>

These files predate the full export and overlap with it. For a clean list of names, use [domains.txt](archive/domains.txt) above.

[Earlier CSV](CarlyGriggs13_tweets.csv) · [Legacy URL list](domains.json) · [Wayback references](webarchive.json) · [Screenshot references](tweets_with_screenshots.txt) · [Tweet log](tweetfeed) · [Account screenshot](screen.png) · [Activity screenshot](screen2.png)

</details>

[Appeal history](https://phishdestroy.io/namesilo-killed-our-twitter) · [Mastodon](https://mastodon.social/@phishdestroy) · [Telegram](https://t.me/destroy_phish)

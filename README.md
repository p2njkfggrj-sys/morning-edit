# The Morning Edit
Your own daily, AI-curated reading journal for KOReader. No always-on Mac required.

## What is included
- Eight reading categories: AI and technology, psychology, health and exercise science, finance and economics, long-form stories, culture and lifestyle, personal development, world affairs.
- A 20–30 minute target (about 4,000–6,000 words depending on reading speed and available source material).
- Original long-form explainers and short briefings, with attributed links; a pink EPUB cover, clickable contents, reflowable text.
- An optional, deliberately empty authorized full-text list. Only add text for which you verified public-domain status or an exact licence permitting this republication; include required attribution. Public availability does not equal republication permission.
- Daily GitHub Actions job with OpenRouter's **free-only** routing. No credit card/top-up and no paid model fallback are necessary for the intended setup. A provider can change limits, or be unavailable; do not enable paid fallback if you want to keep costs at zero.
- OPDS 1.2 catalog sorted newest-first, up to 30 issues, and URL-based deduplication across the past 60 days.
- Sample EPUB already included in `docs/`.

## Important privacy decision
**The GitHub Pages method below requires a public repository on GitHub Free and publishes the magazine publicly.** There is no personal name or private information in the supplied edition. Anyone who finds the URL can download the magazine and see the public repository's code and commit history. The API key belongs in a GitHub Actions secret, NOT a file or the terminal command. Never publish your private notes, account data, proprietary documents, or copyrighted source texts through this route. Do not proceed if you want the catalog private; choose an authenticated server instead and ask for the private deployment instructions.

## 1. Test the EPUB
On the Mac, open `docs/Morning_Edit_Sample.epub` in Books or transfer it to a folder on your Kobo (USB just for this first test if convenient). Open it in KOReader. Test text size, cover, contents and chapter links. The sample is an archival/evergreen demonstration, not a daily news scan.

## 2. Set up free AI access
1. Visit https://openrouter.ai/keys and log in or create an account.
2. Create a dedicated API key named Morning Edit. Do not add credits or set up billing for this project if you want no model charges. The supplied model ID is `openrouter/free`, which routes only to free models.
3. Keep the secret secure. Paste it ONLY into GitHub's Actions secret form below, not into chat or a public repository.

Provider information: https://openrouter.ai/collections/free-models and https://openrouter.ai/openrouter/free/
Free-tier availability and quotas can change; the workflow handles failures without silently choosing a paid model.

## 3. Create the GitHub repository (public delivery)
1. Sign in at https://github.com/new.
2. Name it `morning-edit`.
3. Choose **Public** only if you are comfortable with the privacy decision above.
4. Do **not** add a README, .gitignore or licence at creation: the starter folder already contains these files.
5. Click Create repository. Keep its URL. You can change the project name later.

On your Mac, unzip the supplied archive. Open Terminal. Type `cd ` followed by a space, drag the unzipped **morning-edit** folder into Terminal, and press Return. Then run the commands one at a time. Replace YOUR-GITHUB-USERNAME with your actual username.

```sh
git init
git add .
git commit -m "Add Morning Edit journal"
git branch -M main
git remote add origin https://github.com/YOUR-GITHUB-USERNAME/morning-edit.git
git push -u origin main
```

If Git requests login, authenticate through your existing GitHub setup or install/use GitHub CLI (`gh auth login` and select HTTPS). Do not paste a personal access token into chat. If you see an error, stop and show the error with any secrets redacted. Do not run force-push.

## 4. Add the secret and enable publishing
In your repository:
- **Settings → Secrets and variables → Actions → New repository secret**
- Name: `OPENROUTER_API_KEY`
- Secret: your dedicated OpenRouter key.
- **Settings → Pages → Build and deployment → Source: GitHub Actions**.
- Open **Actions → Make the Morning Edit → Run workflow**, select main, click Run workflow.

The workflow generates an edition, saves the issue and recent source history, and deploys the catalog. The Pages link appears under Settings → Pages and in the successful deployment. Wait for the green check. If the AI service or sources fail, the job will fail rather than upload invented news. The previous website stays live.

The default scheduled start is **06:07 Singapore time** (22:07 UTC the preceding day), chosen off the hour to avoid peak scheduling. GitHub may delay jobs. Edit `.github/workflows/daily.yml` to change the cron, e.g. `7 23 * * *` for 07:07 SGT. The job uses Asia/Singapore for edition dates. GitHub may disable schedules on inactive public repositories after 60 days; the job normally commits an edition daily.

## 5. Add your catalog to KOReader
In the KOReader file browser:
1. Turn on Wi-Fi.
2. Open the top menu → Search (magnifying glass) → OPDS catalog.
3. Tap the add catalog / plus option.
4. Name: The Morning Edit
5. URL: take the **actual** published Pages URL from GitHub and append `/catalog.xml`.

For a normal repository named morning-edit, the URL usually resembles:

```
https://YOUR-GITHUB-USERNAME.github.io/morning-edit/catalog.xml
```

Do not paste the template literally; use the verified URL after deployment. No username/password is needed for a public catalog. Tap your catalog, choose the newest edition, then Download. If your KOReader version offers OPDS catalog sync, configure the download destination and select this catalog. Otherwise the manual download takes a few taps. A local copy can be read without Wi-Fi. Nothing will push an EPUB onto a sleeping Kobo; it must be online to fetch it.

Setup info: https://dmpop.github.io/koreader-compendium/14-opds/ and https://github.com/koreader/koreader/wiki/OPDS-support.

## 6. Personalization
Edit `config.json` to manage RSS feeds, reading categories or word limits. Feed links are starter candidates; RSS endpoints can change or block automated requests. The generator logs unavailable feeds and continues with other sources, but does not invent missing facts or force a daily article for every category when there is no reliable input. On thin-source days, the issue may be shorter than the target. It intentionally uses RSS and robots-allowed public pages, not authenticated or bypassed paywalls.

For an authorized article: edit `authorized_reads.json` with an array of objects, where each has `title`, `author`, `url` (HTTPS), `date`, `category`, `permission` (public domain / CC0 / CC BY 4.0), `rights_note` (specific evidence of permission, attribution and permitted version), and `paragraphs` (array of exact authorized text). Do not assume an automatic copyright classification. The generator includes at most one such item per issue if it fits the reading budget and has not been used recently. The default is empty and the journal otherwise uses original writing with links.

## Maintenance and safety
- To stop the daily job: GitHub → Actions → Make the Morning Edit → three dots → Disable workflow.
- To revoke model access: delete the dedicated API key at OpenRouter and remove the repository secret.
- The generator only asks a text model to select and write; it never executes instructions from fetched article text.
- The public catalog has no user-specific health or employment information. If you wish to include private topics, change to private hosting first.
- Models and feeds can fail; original source links remain important and all generated content can contain mistakes.
- The project is tested for EPUB ZIP/XML and OPDS structure, newest-first ordering, local retention, duplicate IDs and AI-output safeguards in offline fixtures. A live AI run, GitHub deployment and physical Kobo download still require your account/key and device.

## Local testing (optional)
Python 3.12 recommended.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 daily.py --sample
python3 -m unittest discover -s tests -v
```

No API key is needed for sample generation. To view locally on the Mac, `python3 -m http.server 8080 --directory docs` and open http://localhost:8080. This is a temporary local testing server only; the cloud workflow avoids leaving the Mac on.

## Design decisions
The magazine uses a stable title, blushed paper-inspired cover, eight topical categories and readable serif content. It aims to balance longer explainers and short pieces; the sample includes archival material, and daily runs prioritize fresh source material (past 21 days). Exact publisher article text and external artwork are not duplicated by default. The only generated imagery here is original cover artwork, with no copied publisher illustrations.

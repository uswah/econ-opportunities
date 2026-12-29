# Econ opportunities Australia

A directory of economics internships, research roles, PhD places, scholarships, conferences and grants. Australia first, with other countries added over time. Independent project, not run by any organisation listed.

## Website

https://uswah.github.io/econ-opportunities/

## Open it on your computer

Double-click `index.html`. It needs no installation and no server.

## Files

| File | Purpose |
|---|---|
| `index.html` | The page and the application guide |
| `listings.js` | All listings, one per line |
| `tools/` | Error check and weekly page check |
| `local.js` | Allows editing on your computer, read only on the website |
| `FEEDBACK.md` | Questions for reviewers |

## Update the listings

1. Open the page and use Add, Edit or Delete.
2. Select **Save listings file**.
3. Replace `listings.js` in this folder with the downloaded file.
4. Select **Undo my changes**, then reload. The page now reads the new file.

You can also edit `listings.js` in a text editor.

## Publish a change

1. Replace `listings.js` as above and check the page on your computer.
2. In GitHub Desktop, write a short summary, select **Commit to main**, then **Push origin**.
3. The public site updates within a few minutes.

You can also open `listings.js` on GitHub and select the pencil icon to edit it there.

Everything in this repository is public. Do not add private notes or application plans.

## Automatic checks

- **Every change:** `check_listings.py` looks for missing fields, wrong dates, bad links and duplicates. A red cross beside a commit means a mistake was found.
- **Every Monday:** `watch_pages.py` visits the official pages and compares their dates with the last visit. It lists changes in an issue called "Weekly page check". It never edits a listing.

- **Every update:** `python3 tools/check_listings.py --against OLD_FILE` stops an update that deletes listings, changes more than 25 at once, or changes a date without a new checked date.

- **Finding new pages:** `data/sources.json` lists organisations whose jobs, scholarship or events pages are searched in turn, with the date last checked. Add a line to have a new organisation included.

To run the weekly check now, open **Actions**, choose **Weekly page check**, then **Run workflow**.

## Past listings

Do not delete a listing when it closes. Set it to closed and fill in the usual window. When the next round opens, update the same entry.

## Rules for listings

- Link to the official page and write your own short summary.
- Mark unclear dates or work rights as not confirmed.
- Update the last checked date only after opening the official page.

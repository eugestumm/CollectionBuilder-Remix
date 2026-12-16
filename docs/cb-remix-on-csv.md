# CB-Remix on CollectionBuilder-CSV

CollectionBuilder-Remix started as a bilingual remix of [CollectionBuilder-GH](https://github.com/CollectionBuilder/collectionbuilder-gh). It now runs on top of the latest [CollectionBuilder-CSV](https://github.com/CollectionBuilder/collectionbuilder-csv) (December 2026, commit `59c55f9`).

This repository is built on CollectionBuilder-CSV's own git history. CB-Remix's changes sit on top of it as ordinary commits, so new CollectionBuilder-CSV versions can be **merged in** later rather than copied over by hand.

- [What CB-Remix adds](#what-cb-remix-adds)
- [How the two languages work](#how-the-two-languages-work)
- [Spreadsheet fields and CollectionBuilder-CSV fields](#spreadsheet-fields-and-collectionbuilder-csv-fields)
- [How the site is built](#how-the-site-is-built)
- [Updating from CollectionBuilder-CSV](#updating-from-collectionbuilder-csv)
- [Differences from the CollectionBuilder-GH version](#differences-from-the-collectionbuilder-gh-version)
- [Files CB-Remix changes](#files-cb-remix-changes)

## What CB-Remix adds

- **A second site language.** Every page and every item page exists twice: `/browse.html` and `/es/browse.html`, `/items/mapamundi.html` and `/es/items/mapamundi.html`. A language button at the top right switches between them and keeps you on the same page.
- **Spreadsheet-driven content.** `run_updates.py` and `CB-Remix-scripts/` turn the published Google Sheet into `_config.yml`, `_data/theme.yml`, the `_data/*.csv` files and the pages in `pages/` and `es/`. The **Sync content from spreadsheet** workflow runs it on GitHub.
- **Up to four map locations per item** (`latitude_first` … `latitude_fourth`, with a location name in each language).
- **Web page items** (`format: application/html`): shown in an embedded frame with an "Open Webpage" button (`_layouts/item/webpage.html`).
- **Build and deploy on GitHub Actions**, including small and thumbnail images, plus a monthly check for CollectionBuilder-CSV updates.

## How the two languages work

| Piece | Where | What it does |
|---|---|---|
| Site languages | `_config.yml` → `site_languages` | First entry is the default language (site root). The second has its own folder, title, tagline and description. Set `lang_id: 'none'` on the second to turn it off. |
| Page language | `page.lang` | Set for `pages/` and `es/` by `defaults:` in `_config.yml`, and for item pages by `page_gen`. |
| Item pages | `_config.yml` → `page_gen` | One entry per language (`items/` and `es/items/`). `lang` and `title_field` are CB-Remix additions to `_plugins/cb_page_gen.rb`. |
| Interface text | `_data/config-translation.csv` | One row per piece of text (`translate_id`, `description`, `en`, `es`). Templates use `{% include translate.html id="home-learn" default="Learn More" %}`; the `default` shows when a row is missing. |
| Which fields show | `lang` column in `config-browse`, `config-metadata`, `config-search`, `config-map`, `config-table` | A field shows on pages whose language is listed, e.g. `subject-es` → `es`, `date` → `en;es`. Labels come from the `translate_id_*` column. |
| Links | `_plugins/cb_multilingual.rb` | `{{ '/browse.html' \| lang_url }}` works like `relative_url` but adds `/es` on Spanish pages. Also `lang_title` (an item's `title-es` on Spanish pages), `lang_site` (site title/tagline/description) and `translate`. |
| Language button | `_includes/language-button.html`, `_includes/js/lang-js.html` | Added from the banner and foot. |

Spanish pages get the same address as the English page with `/es` in front (`/search/` → `/es/search/`). `build_pages_from_sheet.py` writes that `permalink` into each Spanish page.

## Spreadsheet fields and CollectionBuilder-CSV fields

CollectionBuilder-CSV finds each item's files through `object_location`, `image_small`, `image_thumb` and `display_template`. The spreadsheet keeps the CollectionBuilder-GH columns. `CB-Remix-scripts/add_csv_object_fields.py` fills in the CSV fields during each sync, **only where they're blank**, so a value typed into the spreadsheet always wins:

| CSV field | Filled from |
|---|---|
| `object_location` | `filename` (`Diaz.jpg` or `objects/Diaz.jpg` → `/objects/Diaz.jpg`; full links unchanged), or a YouTube/Vimeo link from `youtubeid`/`vimeoid` |
| `image_small`, `image_thumb` | For images and PDFs in `objects/`: `/objects/small/<name>_sm.jpg` and `/objects/thumbs/<name>_th.jpg`, which the build makes. For images on the web: the image itself. For YouTube: the video's thumbnail. |
| `display_template` | `format`: `image/*` → image, `application/pdf` → pdf, `video/*` or a video id → video, `audio/*` → audio, `application/html` → webpage, plus record / compound_object / multiple |
| `latitude`, `longitude` | The first location (CSV uses these for item-page map buttons and `geodata.json`) |

To use CSV-only features (image comparison, panoramas, transcripts, alt text), add columns with CSV's names (`object_transcript`, `image_alt_text`, `display_template`…) to the spreadsheet's metadata tab. Columns the scripts don't recognize pass straight through.

## How the site is built

CollectionBuilder-CSV uses Jekyll plugins (`_plugins/`) that GitHub Pages' built-in build doesn't run. So `.github/workflows/deploy.yml` builds the site and publishes it:

1. installs ImageMagick and Ghostscript, and lets ImageMagick read PDFs
2. runs `rake generate_derivatives` to make `objects/small/` and `objects/thumbs/` (cached between runs; not committed)
3. runs `jekyll build` with the GitHub Pages address as `baseurl`, then publishes

It runs after every successful spreadsheet sync, on every push to `main`, and from the Actions tab. **Settings → Pages → Source must be "GitHub Actions".**

## Updating from CollectionBuilder-CSV

### Automatically

`.github/workflows/csv-updates.yml` runs on the 3rd of each month (or from the Actions tab).

- **Nothing new:** it stops.
- **New changes that merge cleanly:** it opens a **pull request**. Your site doesn't change until you merge it; after merging, the site rebuilds.
- **New changes that touch the same lines as CB-Remix:** it opens an **issue** listing the files. Follow the manual steps below for those.

One-time setting: **Settings → Actions → General → Workflow permissions →** tick **Allow GitHub Actions to create and approve pull requests**.

### By hand

```bash
git remote add upstream https://github.com/CollectionBuilder/collectionbuilder-csv.git   # once
git fetch upstream
git merge upstream/main
```

If git reports conflicts, open each listed file. Git marks the spot like this:

```
<<<<<<< HEAD
        <p>{% include translate.html id="item-pdf-render" default="The PDF is not rendering..." %}</p>
=======
        <p>Your browser cannot show this PDF. Use the button below to download it.</p>
>>>>>>> upstream/main
```

The top half is CB-Remix's version and the bottom half is the new CollectionBuilder-CSV version. Keep the CB-Remix approach, using the new text or code where it matters:

```
        <p>{% include translate.html id="item-pdf-render" default="Your browser cannot show this PDF. Use the button below to download it." %}</p>
```

Then `git add -A`, `git commit`, `git push`.

Tips:

- CB-Remix's changes are small and usually marked with a `CB-Remix` comment. Most are one of three patterns: `relative_url` → `lang_url` on page links, English text → `{% include translate.html … %}`, and a `| where_exp: 'f', 'f.lang == nil or f.lang contains page.lang'` filter on config fields.
- If a new CollectionBuilder-CSV version adds new English text, it shows in English on Spanish pages until you wrap it in `translate.html` and add a row to the spreadsheet's translation tab.
- `git log upstream/main` shows what changed in CollectionBuilder-CSV. `git diff upstream/main -- _includes/item/` shows everything CB-Remix changes in a folder.

## Differences from the CollectionBuilder-GH version

- **Item addresses changed** from `item.html?id=<objectid>` to `items/<objectid>.html` (and `es/items/…`). `utilities/item-redirect*.html` forward old links to the new pages.
- **Spanish page addresses** now match the English ones, e.g. `/es/search/` (it was `/es/search`, which the old navbar search box didn't reach).
- **The home page** lives in `pages/index.md`, as in CollectionBuilder-CSV (it was a root `index.md`).
- **The "item" row** in the spreadsheet's pages tab is skipped, since CollectionBuilder-CSV makes the item pages.
- **New in CollectionBuilder-CSV and translated:** faceted and advanced search on Browse, date-range filters, citation and rights boxes, compound object galleries, a home "Content" box, and more. Their text has 32 new translation ids (see `_data/config-translation.csv`). **Add those rows to the spreadsheet's translation tab**, or the next sync removes them and those strings show in English on Spanish pages.
- **Theme options:** the sync now writes real `true`/`false` and numbers to `_data/theme.yml` (CollectionBuilder-CSV checks `map-search == true`, which a spreadsheet `1` would fail). `navbar-color` is now `dark`/`light`; `navbar-dark` from the spreadsheet is converted.
- **Not carried over:** the creator/illustrator maps (`creatormap`, `illustratormap`), which came from the Piñata Catalog and weren't linked from this site. `_includes/collection-side-nav.html`, CSV's optional sidebar menu, isn't translated (the default top navbar is).

## Files CB-Remix changes

Everything else is unchanged CollectionBuilder-CSV.

**New files:** `_plugins/cb_multilingual.rb`, `_includes/translate.html`, `_includes/language-button.html`, `_includes/js/lang-js.html`, `_layouts/item/webpage.html`, `utilities/item-redirect.html`, `utilities/item-redirect-es.html`, `run_updates.py`, `CB-Remix-scripts/`, `PASTE_YOUR_GOOGLE_SPREADSHEET_LINK_HERE.txt`, `.github/workflows/` (`main.yml` sync, `deploy.yml`, `csv-updates.yml`), and `es/` plus your content and data.

**Changed CollectionBuilder-CSV files** (mostly a few lines each):

- Config and plugin: `_config.yml`, `_plugins/cb_page_gen.rb`, `.gitignore` (`objects/` is committed), `_sass/_custom.scss`, `assets/js/metadata.min.json`
- Site frame: `_layouts/default.html`, `_includes/head/head.html`, `collection-banner.html`, `collection-nav.html`, `footer.html`, `foot.html`, `nav-search-lunr.html`, `scroll-to-top.html`, `cb/credits.html`, `feature/nav-menu.html`
- Home: `_layouts/home-infographic.html`, `_includes/index/` (carousel, content, data-download, description, featured-terms, time)
- Browse/search/data/map/timeline/clouds: `_layouts/browse.html`, `search.html`, `data.html`, `timeline.html`, `_includes/advanced-search-modal.html`, `data-download-modal.html`, `_includes/js/` (browse-js, browse-simple-js, cloud-js, lunr-js, map-js, table-js)
- Item pages: `_layouts/item/` (item-page-base, item-page-full-width, multiple, image_comparison), `_includes/item/` and `_includes/item/child/` (breadcrumbs, browse-buttons, metadata, download-buttons, citation and rights boxes, media players, compound object pieces)
- Feature includes (links only): `_includes/feature/` (audio, audio-modal, image, image-comparison, mini-map, pdf, video, video-modal)

# InkFolio for reMarkable Paper Pro

An independent, offline planner collection based on the publicly described [All-in-One workflows](https://rmkly.com/products/all-in-one-bundle). Original stationery and pen paths. No developer mode, background service or tablet modifications.

## Get started

1. Download [the latest release](https://github.com/shalakolee/InkFolio/releases/latest) and extract it on your computer.
2. Pick one year folder and your preferred first weekday. Start with **Ultimate**. Add the journals and Meals from that folder and any undated books from **Library**. Import individual files, not the ZIP. Each PDF keeps its own handwriting. The standalone planners do not mirror entries from Ultimate.
3. Connect the Paper Pro by USB, enable the USB web interface in the tablet's settings and open http://10.11.99.1 in your computer browser. Drag the PDFs and the sticker .rmdoc into the interface. PDFs can also go through the paired desktop app. See [reMarkable import instructions](https://support.remarkable.com/articles/Knowledge/Importing-and-exporting-files).
4. Open a planner. Tap a month heading or a date with a finger. Tap a W number for a week, then the day label. The header logo and center footer return to the index. Previous and Next keep your current type of page. Use the Marker for writing and checking boxes. Hide the toolbar for maximum writing room.
5. In InkFolio Stickers, swipe between black, blue, red and green sheets. Lasso one drawing with Selection, copy, return to your planner and paste. Move or resize before deselecting.

## What's included

All dated volumes include a linked year, twelve monthly calendars, partial weeks at year boundaries, and every day of 2026, 2027 or 2028. Both Sunday and Monday starts are provided.

| Work | Pages and tools |
| --- | --- |
| Daily Planner | Goals, top three, half-hour schedule from 05 to 23, tasks and notes |
| Meeting Notes | Four meetings per date, monthly follow-ups, attendees, agenda, discussion, decisions, owner and due date |
| Undated Meetings | 12 directories of 32 meetings, each with a full extra notes page |
| To-Do | One large, three medium and five small tasks, carryover and rolling monthly list |
| Productivity | Inbox, clarification, next actions, projects, delegates, someday, reference and weekly reviews |
| Projects | 16 indexed projects with scope, milestones, risks, actions, deliverables, sign-off and notes |
| Budget | Monthly targets, actuals, expense logs, savings bars, review and notes |

| Life | Pages and tools |
| --- | --- |
| Daily Journal | A line for each day, full entries and monthly reviews |
| Gratitude | Morning and evening prompts, intentions, affirmations and reviews |
| Meals | Weekly menus, daily meals, prep, grocery lists and food budgets |
| Selfcare | Life wheel, eight habits across 31 days, routines, check-ins and reflection |
| Recipes | 320 indexed recipes across ten categories with ingredients, method, storage and variations |
| Pets | Six profiles, contacts, vaccines, visits, care, weight and expenses |
| Emergency Binder | 15 sections covering contacts, health, dependents, utilities, insurance, documents, evacuation and more |

**Ultimate** combines the daily planner, two meeting slots per day, 1-3-5 tasks and monthly rolling lists. **Stickers** includes 24 pen drawings in four colors. For more writing space use the tablet's add-note-page feature. The fixed links continue to refer to the original pages. Written values, totals and carryovers are manual. Avoid storing secrets in documents synced or shared with others.

## Build and verify

Use Python 3.12 in a fresh virtual environment and a clean output directory.

```sh
python -m pip install -r requirements.txt
python build.py
python verify.py
```

For a single edition use `python build.py --years 2029 --week Sunday`. Outputs are in dist. GitHub Actions builds on pushes, pull requests and manual runs. Push a new v-prefixed version tag to publish a verified archive. Back up marked-up documents before importing new editions. Builds do not migrate handwriting.

The verifier follows PDF object references, checks hit boxes and reachability, and checks dates against the day, month and week navigation. The sticker generator reads the serialized pen strokes back through rmscene. Physical tablet verification is pending. On device, check a six-row month, February 29, 2028, adjacent meetings, annotation persistence after closing, and a lasso transfer between notebooks. The public product descriptions establish the scope. No purchased originals were available for a page-by-page comparison.

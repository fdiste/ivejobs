# Michigan Title IV-E Eligible Job Postings

A simple website listing open MDHHS, private agency, and tribal agency jobs that match the
[Michigan Title IV-E Child Welfare Fellowship eligible positions list](https://michildwelfare.org/employment/).

Each posting shows: job title (linked to the posting), employer, county, city, posted date,
closing date, whether it is continuous, and which eligible position it matches.

## Updating the site

The site updates itself every morning through GitHub Actions (`.github/workflows/update.yml`). The automatic
update uses the saved eligible positions list, since michildwelfare.org blocks GitHub's servers. To run it right
away, go to the repository's **Actions** tab → **Update job postings** → **Run workflow**.

To update by hand (this also refreshes the eligible positions list):
Double-click **`update.bat`**. A Chrome window opens briefly off-screen to read michildwelfare.org, which blocks
simple scrapers. When it finishes, the updated site is committed and pushed to GitHub, and you can open
**`docs/index.html`** to view it locally. (`py -m ivejobs.build` rebuilds the site without pushing.)

Each update:

1. Reads the eligible positions list from michildwelfare.org/employment. If the site can't be reached, the
   last saved copy (`data/eligible_positions.json`) is used, and you'll see a warning.
2. Downloads every MDHHS posting from the State of Michigan's job feed (governmentjobs.com).
3. Downloads postings from each private and tribal agency in `config/agencies.json`.
4. Keeps only postings that match an eligible position (rules in `config/match_rules.json`).
5. Works out the county from the posting title or city (city lookups are cached in `data/city_county.json`).
   It also looks up map coordinates for each city, or the county center when no city is listed (cached in
   `data/place_coords.json`), for the site's distance search.
6. Writes `docs/index.html` (the site), `docs/jobs.csv`, and `docs/jobs.json`.
7. `update.bat` only: commits the changes and pushes them to GitHub.

Setup on a new computer: install Python 3 and Google Chrome, then run `py -m pip install -r requirements.txt`.

## What's covered

- **MDHHS:** all county and central-office postings, filtered by civil-service classification and description
  (for example Services Specialist CPS/Foster Care, Centralized Intake, and Services Specialist Assistant on
  Family Team Support). Adult Services, Assistance Payments, and hospital jobs are excluded.
- **Private agencies:** about 40 Michigan child-placing agencies whose job boards can be read automatically.
  Some agencies have no readable job board (they post only on Indeed, or have no careers page). They're listed
  under "Employers checked" on the site with a link to check directly.
- **Tribal agencies:** the governments of Michigan's 12 federally recognized tribes, matched against the Fellowship's
  Tribal Agencies positions (Foster Care, Adoption, Supervised Independent Living, CPS, Foster Home Licensing, and
  Program Supervisor). Tribal titles vary (for example "ICWA Worker" or "Social Services Case Manager"), so
  general case-manager titles are matched when the description mentions child welfare, ICWA, or foster care. Tribal
  "licensing" jobs are often gaming licensing, so licensing jobs only match when the description mentions foster
  homes. Some tribal boards also list casino jobs; those are filtered out like any other non-matching posting.
  The Sault Ste. Marie Tribe's online board covers only its casinos, so it is listed with a link to check directly.

## Searching by distance

Students can type an address, city, or ZIP code (or use their device's location) and see only postings within a
chosen distance (25, 50, or 75 miles; 75 by default), sorted nearest first. The address is looked up in the student's browser with
OpenStreetMap's free Nominatim service. Distances are straight-line, measured to the posting's city, or to the
county center when the posting lists no city. Postings with no known location are left out of distance results,
and the page says how many.

## Openings by county

The site's second tab, **Openings by county**, shows a map of Michigan with each county shaded by its number of open
postings, a list of the counties with the most openings, and counts by employer type when you point to a county.
Clicking a county shows its postings.
A posting that serves several counties counts in each one, and postings past their closing date aren't counted.
The county outlines come from the US Census Bureau and are saved in `data/mi_county_paths.json`
(made once with `tools/make_county_map.py`; there's no need to run it again).

## Data limitations

- Private agency boards often don't publish a closing date or say whether a posting is continuous. These show
  as "Not listed" or "Not stated". Some boards (UKG Ready, Paycor, Paycom, plain web pages) don't give a
  posted date either.
- Matching is automatic and based on titles and descriptions. Always verify a position with your university's
  Title IV-E Program Coordinator before accepting.

## Maintaining it

- **An agency changed job systems, or shows "Couldn't read this update":** fix its entry in
  `config/agencies.json`. Test it with `py tools/check_agency.py "Agency Name"`, which lists every posting and
  whether it matched.
- **Add an agency:** add an entry to `config/agencies.json` (add `"type": "tribal"` for a tribal agency). Supported
  systems: Paylocity, UKG Pro (UltiPro), UKG Ready, ClearCompany, Paycom, Paycor, iCIMS, Workday, AppOne/Paychex,
  ApplicantPro, BambooHR, ADP Workforce Now, WordPress job posts, and plain HTML pages.
  Use `"ats": "manual"` to only list the careers link.
- **A wrong job appears, or a right one is missing:** adjust the patterns in `config/match_rules.json`. Tribal
  agencies use the rules whose names start with `tribal: `.
- **The Fellowship adds a new eligible position:** the update will warn you and fall back to a simple rule built
  from the title. Add a proper rule to `config/match_rules.json`.

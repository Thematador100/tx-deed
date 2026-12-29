# Lee County buyer workbench

This separate offline tool takes existing dated sale evidence and creates a private local HTML file. It does not use the simulated dossier or the tax lien scraper. It neither sends mail nor starts a lookup when opened. Keep all real inputs, generated files, contacts and backups outside Git.

## Run locally

Python 3.10+ with its standard library is sufficient for the builder. From this folder run

    python build.py /path/to/private-data /path/to/report.pdf /path/to/private-output.html --campaign /path/to/campaign.json

Omit the optional campaign file for a generic message. Its JSON string fields are subject, cape, other and body. The tool prepends the greeting and uses the cape introduction for Cape Coral matches and other for the rest of Lee County. Include any needed spacing, signature and opt-out in body. Review and edit per record. Attach the PDF manually when using an exported merge file.

The input directory must have these UTF-8 CSV files and headers.

* Individual-name-matches.csv — Reference, Roll name • confirm deed grantee, Observed purchases, FL real estate license candidate, Action
* Sale-evidence.csv — Reference, Type, Date, Sale case, Record spelling, Auction site, City, Recorded instrument, Folio, Roll STRAP, Auction parcel, SaleRolls result, County record, County sales layer
* Business-emails-and-sends.csv — Published business email. Use a header-only file for a new list with no previous sends.

Use references like I001. The builder filters for one or two observed sales per name, checks instrument uniqueness and validates counts. The prior business addresses are included as digest comparisons. This does not connect to a CRM, verify permissions or refresh any external records.

## Bring in results

Open the built file and download the research template. Use one row per buyer or multiple rows with the same Reference. CSV, TSV, JSON, JSON Lines and Creator Finder routes are supported. Data stays in the browser. Match by Reference, recorded instrument or sale case. Manual assignment is available in Resolve matches. Confirm each row in the preview. Original imported rows remain in the backup. Reimports of exact rows are skipped. Use stable text fields for case numbers, international dialing prefixes and leading zeroes.

For a spreadsheet use the optional converter after installing requirements. It processes all sheets and reads values without running macros or evaluating formulas. Spreadsheet display formats cannot recover digits lost by storing an identifier as a number.

    python convert.py /path/to/contacts.xlsx /path/to/new-output.json

## Optional Scrapy feed

Install dependencies in a virtual environment if you use this module. The spider reads only user-selected public HTTP(S) contact page URLs in the Source column, one URL per row. Only use trusted URLs you have permission to process. It does not follow page links, redirects or sign-in prompts. Scrapy observes robots.txt. It extracts mailto, tel, fax, SMS, JSON-LD and common visible contact formats. It keeps the input row and records unsuccessful pages. No identity verification is implied. Inspect the extracted values and record their source before using them.

    python -m pip install -r requirements.txt
    python -m scrapy runspider contact_pages.py -a seeds=/path/to/research.csv -O /path/to/new-results.jsonl

Import that JSONL file with Import results. Use a fresh output path because -O overwrites. For your existing tools use their normal exports without changing those tools. For one page paste the text under Contacts and review the results.

## Reviewing and exporting

Set a primary email, source, identity check and prior-contact review before exporting a message for your own email system. Shared addresses, held records and blocked entries are excluded. Marking an address Do not use or a buyer Already contacted or Do not contact also suppresses the relevant addresses in this working file. The all-contacts export includes unreviewed results. Keep it private. Save a JSON backup before switching machines or file locations. The original HTML is the base dataset and does not change when you edit. Use a current browser that supports local storage and Web Crypto.

## Offline tests

    python -m unittest test_contact_pages
    python -m pip install playwright
    python -m playwright install chromium
    python test_desk.py

Set CHROMIUM to use an existing Chromium executable. Browser tests run with fictional records and block all external requests.

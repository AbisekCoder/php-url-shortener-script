# Import links and move from Bitly or YOURLS

How to bring existing short links into Short Link, either with a CSV file in the panel or through the API. The [converter in this repository](../tools/convert_links_csv.py) prepares the files for you.

## The import file

In Short Link open **Links**, press **Many at once**, choose the file, pick the domain and press **Shorten all**. You see the result for each line.

The first line names the columns. Other columns may be present; they are not read.

| Column | Required | Meaning | Also accepted |
|---|---|---|---|
| `url` | Yes | The long address | `long_url` |
| `slug` | No | The ending without the domain, such as `sale`. Empty gives a random ending. | `alias`, `ending` |
| `title` | No | A name only you see | `name` |
| `campaign` | No | The name of a campaign that already exists in Short Link | |

```csv
url,slug,title
https://example.com/spring-sale,spring-sale,Spring sale landing page
https://example.com/menu,menu,Restaurant menu
https://example.com/contact,,Contact page with a random ending
```

Limits and rules:

- Up to 250 links per file. Split larger lists and keep the first line in every part.
- An ending needs at least 2 characters: letters, numbers, hyphens and underscores.
- An ending that is already taken is refused. The other lines still go through.
- A few words such as `login` and `admin` are reserved and cannot be endings.

You can also paste up to 100 addresses under **Many at once**, one per line, each optionally followed by a space and an ending.

A starter file is in [`examples/import-template.csv`](../examples/import-template.csv).

## Convert an export automatically

`tools/convert_links_csv.py` reads the export of your old shortener, finds the right columns, checks every row and writes import files of at most 250 links. It runs on your computer and sends nothing anywhere.

```bash
python3 tools/convert_links_csv.py export.csv --out converted/
```

```text
long address: column 'url'
ending: column 'keyword'
title: column 'title'
412 link(s) ready, 3 row(s) skipped.
  converted/shortlink-import-001.csv
  converted/shortlink-import-002.csv
  converted/skipped-rows.csv
Open skipped-rows.csv to see why each row was left out.
```

Rows are skipped, with the reason, when the address is not `http` or `https`, when the ending is shorter than 2 characters or holds other characters, or when the same ending appears twice. Add `--random-endings` to keep such rows and let Short Link choose a new ending.

If your export uses unusual column names, name them:

```bash
python3 tools/convert_links_csv.py export.csv --url-column "Destination" --slug-column "Code"
python3 tools/convert_links_csv.py export.csv --short-url-column "Short Link"   # ending = last part of the short address
```

Only `url`, `slug` and `title` are written. Anything else in the export, such as IP addresses or click counts, is left behind.

## Thousands of links: use the API

The panel takes 250 links per file. For larger moves, the Python client sends the same CSV through the API, 50 links per request:

```bash
export SHORTLINK_URL='https://go.example.com'
export SHORTLINK_API_KEY='sl_your_key'

python3 examples/shortlink.py bulk converted/shortlink-import-001.csv --dry-run
python3 examples/shortlink.py bulk converted/shortlink-import-001.csv
```

Each line reports the new short address or the reason it failed, and the run ends with a count of both. Details: [API reference](api.md#create-many-links-at-once).

## Move from YOURLS

1. Install Short Link on a subdomain and leave YOURLS running.
2. In phpMyAdmin, export the `yourls_url` table as CSV with the column names in the first row.
3. Convert it. The `keyword` column becomes `slug`; `url` and `title` already fit.

   ```bash
   python3 tools/convert_links_csv.py yourls_url.csv --out converted/
   ```

4. Import the files, or use the API for thousands of links.
5. Make a backup, point the old domain to the Short Link folder and test some old links. If something is wrong, point it back.

Not carried over:

- Click counts restart at zero.
- One-character endings such as `/1` or `/a`.
- Reserved words such as `/login` or `/admin`.
- The `+` suffix. In YOURLS it opens statistics; in Short Link it shows the destination.

More: [Short Link and YOURLS compared](https://shortlink.abisektamang.com/yourls-alternative).

## Move from Bitly

1. Leave `bit.ly` links where they are. They belong to Bitly's domain and cannot move.
2. Get your list. Bitly offers a data export on its higher plans; on smaller plans, copy your long addresses by hand.
3. Convert the export and import it. With `--short-url-column` the converter takes each ending from the old short address, so the endings stay the same.
4. If your old links used your own custom domain, connect that domain to Short Link and import the links with the same endings. The old short links then work again.

Between pointing the domain and finishing the import, the old links do not open. Pick a quiet hour.

Click history from Bitly cannot be imported.

More: [Short Link and Bitly compared](https://shortlink.abisektamang.com/bitly-alternative).

## Export from Short Link

**Links**, then **Export CSV**, gives you a file with the short link, long address, ending, name, campaign and click count. Your data is never locked in.

---

Official page: [Links](https://shortlink.abisektamang.com/docs/links) · [Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)

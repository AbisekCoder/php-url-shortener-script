# Free tools for link shortening

Two small command-line tools. They need Python 3.8 or newer and nothing else, run on your own computer and never contact a server. You can use them with Short Link or with any other shortener.

## convert_links_csv.py: move links from Bitly, YOURLS or any CSV

Reads the CSV export of your old shortener, finds the columns with the long address, the ending and the title, checks every row, and writes import files of at most 250 links each.

```bash
python3 convert_links_csv.py export.csv --out converted/
```

| Option | Meaning |
|---|---|
| `--out FOLDER` | Where to write the files (default `shortlink-import`) |
| `--url-column NAME` | Column with the long address, if it is not found by itself |
| `--slug-column NAME` | Column with the ending, such as `keyword` |
| `--short-url-column NAME` | Take the ending from the last part of a short address such as `https://bit.ly/abc` |
| `--title-column NAME` | Column with the title |
| `--random-endings` | Keep rows whose ending would be refused and let Short Link pick a new one |
| `--encoding NAME` | Text encoding of the export, such as `cp1252` for old Excel files |
| `--force` | Overwrite files from an earlier run |

It understands comma, semicolon, tab and pipe separated files. Rows it cannot use go into `skipped-rows.csv` with the reason. Only the address, ending and title are written, so IP addresses and other personal data in the export are left behind.

Full walk-through: [import and migration](../docs/import-and-migration.md).

## campaign_url.py: UTM link builder

Adds `utm_source`, `utm_medium`, `utm_campaign` and optionally `utm_content` and `utm_term` to an address, without breaking what is already there.

```bash
python3 campaign_url.py 'https://example.com/product?color=blue' \
  --source newsletter --medium email --campaign launch
```

```text
https://example.com/product?color=blue&utm_source=newsletter&utm_medium=email&utm_campaign=launch
```

Full walk-through: [campaigns and UTM tags](../docs/campaigns-and-utm.md).

## Tests

```bash
python3 -m unittest discover -s tools -v
```

---

[Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)

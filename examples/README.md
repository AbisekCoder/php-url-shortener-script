# API client examples for Short Link

Small, dependency-free clients for the [Short Link REST API](../docs/api.md). Copy the one file you need into your project.

| File | Language | Needs |
|---|---|---|
| [`ShortLink.php`](ShortLink.php), [`create-link.php`](create-link.php) | PHP | PHP 8.1+ with the cURL extension |
| [`shortlink.py`](shortlink.py) | Python | Python 3.9+, standard library only |
| [`shortlink.mjs`](shortlink.mjs) | Node.js | Node.js 18+, built-in `fetch` |
| [`quickstart.sh`](quickstart.sh) | cURL | bash and curl 7.76+ |
| [`import-template.csv`](import-template.csv) | CSV | A starter file for the import |

## Set up

Create a key in your Short Link site under **Developer API**, then set two environment variables:

```bash
export SHORTLINK_URL='https://go.example.com'   # address of your Short Link site
export SHORTLINK_API_KEY='sl_your_key'
```

On Windows PowerShell:

```powershell
$env:SHORTLINK_URL = 'https://go.example.com'
$env:SHORTLINK_API_KEY = 'sl_your_key'
```

## PHP

```php
<?php
require 'ShortLink.php';

$client = ShortLink::fromEnv();

$link = $client->createLink('https://example.com/spring-sale', [
    'slug' => 'spring-sale',
    'title' => 'Spring sale',
]);
echo $link['short_url'], PHP_EOL;

$stats = $client->stats($link['id']);
echo $stats['clicks'], ' clicks', PHP_EOL;

file_put_contents('spring-sale.png', $client->qr($link['id'], ['format' => 'png', 'size' => 1000]));
```

From the command line:

```bash
php create-link.php https://example.com/spring-sale spring-sale "Spring sale"
```

Errors are thrown as `ShortLinkException` with `status`, `errorCode` and `fields`:

```php
try {
    $client->createLink('https://example.com/', ['slug' => 'a']);
} catch (ShortLinkException $e) {
    echo $e->status, ' ', $e->errorCode, PHP_EOL;   // 422 validation
    print_r($e->fields);                             // ['slug' => '...']
}
```

## Python

```python
from shortlink import ShortLink, ShortLinkError

client = ShortLink()

link = client.create_link("https://example.com/spring-sale", slug="spring-sale", title="Spring sale")
print(link["short_url"])

for item in client.iter_links(sort="clicks"):
    print(item["clicks"], item["short_url"])

with open("spring-sale.svg", "wb") as handle:
    handle.write(client.qr(link["id"]))
```

From the command line:

```bash
python3 shortlink.py me
python3 shortlink.py create https://example.com/spring-sale --slug spring-sale
python3 shortlink.py list --sort clicks
python3 shortlink.py stats 7 --from 2027-01-01 --to 2027-01-31
python3 shortlink.py qr 7 spring-sale.png --format png --size 1000
python3 shortlink.py bulk links.csv --dry-run
python3 shortlink.py bulk links.csv
```

`bulk` reads a CSV file with `url`, `slug` and `title` columns and creates the links 50 per request. Use it to move thousands of links.

## Node.js

```js
import { ShortLink } from './shortlink.mjs';

const client = new ShortLink();

const link = await client.createLink('https://example.com/spring-sale', { slug: 'spring-sale' });
console.log(link.short_url);

const stats = await client.stats(link.id);
console.log(stats.clicks, 'clicks');
```

From the command line:

```bash
node shortlink.mjs me
node shortlink.mjs create https://example.com/spring-sale --slug spring-sale
node shortlink.mjs qr 7 spring-sale.svg
```

Run it on a server. A key inside browser JavaScript can be read by every visitor.

## cURL

```bash
bash quickstart.sh
```

Creates one link, reads it back, shows its clicks and saves its QR code.

## How the clients protect your key

- The key is read from the environment, not from a command argument, so it stays out of shell history and the process list.
- Plain `http` is refused, except for `localhost`.
- Redirects are never followed, so the key cannot be passed on to another address.
- Certificate checks stay on, and every request has a timeout.
- Only a `429` answer is retried, after the wait the server asks for. Other failed requests are not repeated, so a link is never created twice by accident.
- `create-link.php` runs from the command line only. Opened in a browser it answers 404.

## Tests

The tests start a small fake API on your own computer, so they need no Short Link site and no real key:

```bash
python3 -m unittest discover -s examples -v
```

The PHP, Node.js and cURL tests are skipped when that program is not installed.

---

[Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)

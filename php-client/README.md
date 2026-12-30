# PHP client for the Short Link API

One file, no Composer. Needs PHP 8.1+ with the cURL extension. Copy [`ShortLink.php`](ShortLink.php) into your project.

## Set up

Create a key in your Short Link site under **Developer API**, then set two environment variables on your server:

```bash
export SHORTLINK_URL='https://go.example.com'   # address of your Short Link site
export SHORTLINK_API_KEY='sl_your_key'
```

## Use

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

## Methods

| Method | What it does |
|---|---|
| `me()` | Your plan, usage and the key in use |
| `domains()` | Domains you can use |
| `links($filters)` | List links, with `q`, `sort`, `page`, `per_page` and more |
| `createLink($url, $fields)` | Create a link. Only the address is required. |
| `bulkCreate($links)` | Create 1 to 50 links in one request |
| `lookup($short)` | Find a link by its short address or ending |
| `getLink($id)`, `updateLink($id, $changes)`, `deleteLink($id)` | Read, change or delete a link |
| `stats($id, $from, $to)` | Clicks of a link |
| `qr($id, $options)` | The QR code image as a string |
| `campaigns()`, `createCampaign($name, $color)`, `updateCampaign()`, `deleteCampaign()` | Campaigns |
| `bioPages()`, `bioStats($id)` | Bio pages and their visits |

Every field and error code is in the [API reference](../docs/api.md).

## Errors

Errors are thrown as `ShortLinkException` with `status`, `errorCode` and `fields`:

```php
try {
    $client->createLink('https://example.com/', ['slug' => 'a']);
} catch (ShortLinkException $e) {
    echo $e->status, ' ', $e->errorCode, PHP_EOL;   // 422 validation
    print_r($e->fields);                             // ['slug' => '...']
}
```

## How it protects your key

- The key is read from the environment, never from a web request.
- Plain `http` is refused, except for `localhost`.
- Redirects are never followed, so the key cannot be passed on to another address.
- Certificate checks stay on, and every request has a timeout.
- Only a `429` answer is retried, after the wait the server asks for.
- `create-link.php` runs from the command line only. Opened in a browser it answers 404.

Clients for Python, Node.js and cURL are in the [examples folder](../examples/).

---

[Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)

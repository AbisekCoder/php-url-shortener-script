# Short Link: Self-Hosted PHP URL Shortener Script with QR Codes, Bio Pages and Analytics

Run your own link shortener on your own domain. **Short Link** is a PHP script for ordinary hosting (cPanel, HestiaCP or a VPS). It gives you branded short links, QR codes, link-in-bio pages, click statistics, a REST API, and an admin panel with user accounts and paid plans. You pay once, from $29, and the click data stays on your server.

<p align="center">
  <a href="https://shortlink.abisektamang.com/demo/"><b>Try the live demo</b></a> &nbsp;·&nbsp;
  <a href="https://abisekta.gumroad.com/l/nynvfy"><b>Get the script, from $29 once</b></a> &nbsp;·&nbsp;
  <a href="https://shortlink.abisektamang.com/docs/"><b>Read the guide</b></a> &nbsp;·&nbsp;
  <a href="docs/api.md"><b>API reference</b></a>
</p>

<p align="center">
  <a href="https://shortlink.abisektamang.com/"><img src="https://shortlink.abisektamang.com/img/og.png" alt="Short Link, a self-hosted PHP URL shortener script: run your own link shortener on your own domain" width="820"></a>
</p>

<p align="center">
  <img alt="PHP 8.1 or newer" src="https://img.shields.io/badge/PHP-8.1%2B-777BB4?logo=php&logoColor=white">
  <img alt="MySQL 5.7 or MariaDB 10.2 or newer" src="https://img.shields.io/badge/MySQL%20%2F%20MariaDB-5.7%2B%20%2F%2010.2%2B-4479A1?logo=mysql&logoColor=white">
  <img alt="Works on cPanel shared hosting" src="https://img.shields.io/badge/hosting-cPanel%20%C2%B7%20HestiaCP%20%C2%B7%20VPS-FF6C2C">
  <img alt="One-time license from 29 US dollars" src="https://img.shields.io/badge/license-one--time%20from%20%2429-2ea44f">
  <a href="https://github.com/AbisekCoder/php-url-shortener-script/actions/workflows/tests.yml"><img alt="Tests of the example code" src="https://github.com/AbisekCoder/php-url-shortener-script/actions/workflows/tests.yml/badge.svg"></a>
</p>

> **What is in this repository:** documentation, API clients for PHP, Python, Node.js and cURL, and free tools for moving links from Bitly or YOURLS. Everything here is MIT-licensed and tested.
>
> **What is not:** the Short Link application itself. It is a commercial product and its source code is not published here. [See it running in the demo](https://shortlink.abisektamang.com/demo/) or [get a license](https://abisekta.gumroad.com/l/nynvfy).

## Contents

- [Why run your own URL shortener](#why-run-your-own-url-shortener)
- [Features](#features)
- [Screenshots](#screenshots)
- [Requirements](#requirements)
- [Install](#install)
- [REST API in 60 seconds](#rest-api-in-60-seconds)
- [Free tools in this repository](#free-tools-in-this-repository)
- [Pricing](#pricing)
- [How it compares](#how-it-compares)
- [FAQ](#faq)
- [Support and security](#support-and-security)
- [License](#license)

## Why run your own URL shortener

- **Your domain is on every link.** `go.yourbrand.com/sale` instead of a shortener's domain, from the first link.
- **Nothing is counted.** No monthly cap on links, QR codes or changes. The only limit is your hosting.
- **The data is yours.** Clicks are stored in your own database, and visitor IP addresses are not stored with them.
- **You pay once.** No subscription. Every 1.x update is included.
- **You can offer it to others.** Give accounts to your team or clients, or sell plans with the Unlimited license.

## Features

| Area | What you get |
|---|---|
| **Short links** | Custom endings, start and end dates, click limits and passwords. A/B rotation across up to 10 destinations. Different destinations by country, device, operating system or language. |
| **QR codes** | Custom shapes, colors and your logo. SVG or PNG export up to 2048 px. Also Wi-Fi, contact card, email and phone codes. |
| **Bio pages** | Link-in-bio pages with buttons, pictures, video and Q&A, in eight looks, at `go.example.com/@yourname` or on a custom domain. |
| **Statistics** | Daily clicks and unique visitors, devices, countries, referring sites and QR scans. CSV export. |
| **Campaigns and pixels** | Group links into campaigns. Fire Google Analytics 4, Google Tag Manager, Meta, TikTok, LinkedIn, X, Pinterest or Snapchat pixels. Visitors who send a Global Privacy Control signal get no pixels. |
| **REST API** | Create and manage links, campaigns, QR codes and statistics from your own programs. Keys, per-plan rate limits and an OpenAPI 3.1 description. |
| **Custom domains** | Your users can connect their own domains, once you add them to your hosting. |
| **Bulk import** | Up to 250 links per CSV file in the panel, or 50 links per API request. |
| **Admin panel** | Users, links, abuse reports, blocklist, pages and support tickets in one place. |
| **Plans and billing** | Monthly and yearly plans, Stripe or bank transfer, coupons, tax and invoices (Unlimited license). |
| **Safety** | Abuse reports, a blocklist, Turnstile, reCAPTCHA or hCaptcha, two-factor sign-in and Google sign-in. |
| **Branding** | Your logo, colors and site name, light and dark themes. All interface text sits in one file you can translate. |

The current release is 1.4.3. See the [changelog](https://shortlink.abisektamang.com/docs/changelog).

## Screenshots

<p align="center">
  <img src="https://shortlink.abisektamang.com/img/statistics.webp" alt="Statistics of one short link: clicks over 30 days, unique visitors and QR scans" width="820"><br>
  <em>Statistics for every link: clicks, unique visitors, QR scans, countries and devices.</em>
</p>

<p align="center">
  <img src="https://shortlink.abisektamang.com/img/admin.webp" alt="Admin overview with reports, support tickets, payments, users, clicks and links" width="820"><br>
  <em>Admin overview: reports, support tickets, payments, users and links in one place.</em>
</p>

<p align="center">
  <img src="https://shortlink.abisektamang.com/img/bio.webp" alt="A link-in-bio page for a cafe with buttons for the menu, a table and coffee beans" width="320"><br>
  <em>A link-in-bio page, one of eight looks.</em>
</p>

Click through every screen yourself in the [live demo](https://shortlink.abisektamang.com/demo/).

## Requirements

| | |
|---|---|
| **PHP** | 8.1 or newer (8.3 or newer recommended) |
| **PHP extensions** | `pdo_mysql`, `mbstring`, `openssl`, `curl`, `gd`, `json`, `fileinfo`, `sodium`. Optional: `intl`, `zlib` |
| **Database** | MySQL 5.7+ or MariaDB 10.2+ |
| **Web server** | Apache or LiteSpeed with `mod_rewrite` and `.htaccess`, or nginx |
| **Address** | A domain, subdomain or folder served over HTTPS |
| **Cron** | One job, once an hour |
| **Not needed** | Shell access, Composer, Node.js or a build step |

Most cPanel and HestiaCP shared hosting plans fit. Details: [docs/requirements.md](docs/requirements.md).

## Install

1. Create a subdomain such as `go.example.com` and turn on HTTPS.
2. Choose PHP 8.3 for that subdomain.
3. Upload the files from the download and create an empty database.
4. Open the address in your browser. The installer checks the server, connects the database and creates your admin account.
5. Delete the `install` folder and add the hourly cron job the installer shows you.

Step-by-step guides: [cPanel](docs/install-cpanel.md) · [VPS with nginx](docs/install-vps.md) · [HestiaCP](https://shortlink.abisektamang.com/docs/install-hestia)

## REST API in 60 seconds

Create a key in your site under **Developer API**, then:

```bash
curl -X POST https://go.example.com/api/v1/links \
  -H "X-API-Key: $SHORTLINK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/spring-sale","slug":"spring-sale","title":"Spring sale"}'
```

```json
{
  "data": {
    "id": 7,
    "short_url": "https://go.example.com/spring-sale",
    "url": "https://example.com/spring-sale"
  }
}
```

The same call with the clients in this repository:

```php
require 'php-client/ShortLink.php';
$link = ShortLink::fromEnv()->createLink('https://example.com/spring-sale', ['slug' => 'spring-sale']);
echo $link['short_url'];
```

```python
from shortlink import ShortLink
link = ShortLink().create_link("https://example.com/spring-sale", slug="spring-sale")
print(link["short_url"])
```

```js
import { ShortLink } from './examples/shortlink.mjs';
const link = await new ShortLink().createLink('https://example.com/spring-sale', { slug: 'spring-sale' });
console.log(link.short_url);
```

Every endpoint, field and error code: [docs/api.md](docs/api.md).

## Free tools in this repository

All of these are MIT-licensed, have no dependencies and are covered by tests.

| File | What it does |
|---|---|
| [`php-client/ShortLink.php`](php-client/ShortLink.php) | API client for PHP 8.1+ in one file. No Composer. |
| [`examples/shortlink.py`](examples/shortlink.py) | API client and command-line tool for Python 3.9+. Creates thousands of links from a CSV file with `bulk`. |
| [`examples/shortlink.mjs`](examples/shortlink.mjs) | API client and command-line tool for Node.js 18+. |
| [`examples/quickstart.sh`](examples/quickstart.sh) | The API with plain cURL. |
| [`tools/convert_links_csv.py`](tools/convert_links_csv.py) | Turns a Bitly, YOURLS or other CSV export into files Short Link can import. |
| [`tools/campaign_url.py`](tools/campaign_url.py) | Adds UTM campaign tags to a destination address before you shorten it. |

Moving from another shortener? Read [docs/import-and-migration.md](docs/import-and-migration.md).

## Pricing

One payment, no monthly fee.

| License | Price | Domains | Charge your users for plans |
|---|---|---|---|
| **One domain** | $29 | 1 | No |
| **Five domains** | $59 | 5 | No |
| **Unlimited** | $129 | As many as you own or run for clients | Yes |

Every license includes the full script, all 1.x updates, six months of help and a 14-day refund for any reason. You still need your own hosting and domain. Prices are as listed in December 2026; the [product page](https://abisekta.gumroad.com/l/nynvfy) and the [license terms](https://shortlink.abisektamang.com/license) are the source of truth. More detail: [docs/licensing-and-pricing.md](docs/licensing-and-pricing.md).

<p align="center">
  <a href="https://abisekta.gumroad.com/l/nynvfy"><b>Get Short Link</b></a> &nbsp;·&nbsp;
  <a href="https://shortlink.abisektamang.com/demo/"><b>Try the demo first</b></a>
</p>

## How it compares

| | Short Link | Bitly (hosted) | YOURLS (open source) |
|---|---|---|---|
| **Price** | From $29 once, plus your hosting | Free tier with limits, paid plans by subscription | Free |
| **Your domain on links** | Every link | Paid plans | Every link |
| **Monthly caps on links and QR codes** | None | Yes, set by the plan | None |
| **Where click data lives** | Your server | Bitly | Your server |
| **QR codes** | Built in, with shapes, colors and logo | Built in, capped by plan | With a plugin |
| **Link-in-bio pages** | Built in, eight looks | Built in, capped by plan | Not in its feature list |
| **Accounts for other people, paid plans** | Built in | Not applicable | Users with plugins, no billing |
| **Who looks after the server** | You or your host | Bitly | You |
| **Source code** | Plain PHP you may change for your own sites | Closed | Open source, MIT |

A free or hosted tool is sometimes the better choice. Use Bitly if you make only a few links a month and do not want to host anything. Use [YOURLS](https://yourls.org) if you are the only person making links and you like building on open source. [Shlink](https://shlink.io) is another free option if you are comfortable with Docker or the command line. Full comparison with dates and sources: [docs/comparison.md](docs/comparison.md).

Short Link is not connected to Bitly, YOURLS or Shlink.

## FAQ

**Is Short Link open source?**
No. The application is commercial software with a one-time license. You receive plain PHP that you may change for your licensed domains, but you may not share or resell it. The examples and tools in this repository are open source under the MIT license.

**Where is the source code?**
It comes as a download after purchase. It is not on GitHub.

**Does it work on shared hosting?**
Yes. It is built for ordinary cPanel and HestiaCP hosting with PHP 8.1+ and MySQL, and needs no shell access or Composer.

**Can I start my own link shortening service and charge for it?**
Yes, with the Unlimited license. Plans, Stripe, bank transfer, coupons, tax and invoices are built in. The One domain and Five domains licenses are for free sites and your own business.

**Does the script contact any outside server?**
About once a day it checks its license key with the seller's server, sending the domain, version, product code and key. If that server cannot be reached, nothing changes for 14 days. Without a valid key only the admin panel closes; short links keep working. Everything else (Stripe, captcha, Google sign-in, live chat) is off until you switch it on.

**Can I import my links from Bitly or YOURLS?**
Yes. Export them as CSV, run [`tools/convert_links_csv.py`](tools/convert_links_csv.py), and import the result. Click counts from the old service cannot be moved.

**Can I get a refund?**
Yes, within 14 days of purchase, for any reason.

More answers: [docs/faq.md](docs/faq.md).

## Support and security

- Product guide: <https://shortlink.abisektamang.com/docs/>
- Private help with a purchase, license key or installation: <https://support.abisektamang.com> or `support@abisektamang.com`
- A mistake in these docs or examples: [open an issue](https://github.com/AbisekCoder/php-url-shortener-script/issues). Never post license keys, API keys or passwords in an issue.
- A security problem: see [SECURITY.md](SECURITY.md) and report it privately.

If these tools are useful to you, a star helps other people find them.

## License

The documentation, examples and tools in this repository are released under the [MIT License](LICENSE).

Short Link itself is commercial software by Abisek Tamang, sold under its own [license terms](https://shortlink.abisektamang.com/license). It is not part of this repository and is not covered by the MIT License.

# Frequently asked questions

## About the product

### What is Short Link?

A PHP script that you install on your own hosting to run a link shortener on your own domain. It includes short links, QR codes, link-in-bio pages, click statistics, a REST API and an admin panel with user accounts and paid plans.

### Is it open source or free?

No. Short Link is commercial software with a one-time license from $29. The API clients and tools in this repository are free and open source under the MIT License.

### Where can I download the source code?

You receive the download after purchase on [Gumroad](https://abisekta.gumroad.com/l/nynvfy). The source code is not on GitHub, and sharing it is not allowed by the license.

### Can I try it before buying?

Yes. The [live demo](https://shortlink.abisektamang.com/demo/) runs the real script. There is also a 14-day refund for any reason.

### Is there a monthly fee?

No. You pay once. Your own hosting and domain are separate costs.

### Which updates do I get?

Every 1.x update. The [changelog](https://shortlink.abisektamang.com/docs/changelog) lists what each release changed.

## Hosting and installation

### Does it run on shared hosting?

Yes. It is made for ordinary cPanel and HestiaCP hosting and also runs on a VPS. See the [requirements](requirements.md).

### Do I need SSH, Composer, Node.js or Docker?

No. You upload the files and open the installer in a browser.

### Which PHP and database versions does it need?

PHP 8.1 or newer (8.3 or newer recommended) and MySQL 5.7+ or MariaDB 10.2+.

### Can I install it in a folder instead of a subdomain?

Yes: a domain, a subdomain or a folder all work, as long as the address uses HTTPS. Do not use a folder that already holds WordPress or another site.

### How long does installation take?

About 15 minutes on cPanel if the hosting meets the requirements. See the [cPanel guide](install-cpanel.md).

### Does it work with nginx?

Yes. The download includes an nginx configuration example. See the [VPS guide](install-vps.md).

## Features

### Can I use my own domain for short links?

Yes. Your domain is on every link. Your users can also connect their own domains once you add them to your hosting.

### Can other people have accounts?

Yes. People can sign up, or you can add them. Each person sees only their own links.

### Can I charge users and run my own URL shortener service?

Yes, with the Unlimited license. Plans, Stripe, bank transfer, coupons, tax and invoices are built in. See [licensing and pricing](licensing-and-pricing.md#starting-a-link-shortening-service).

### Is there an API?

Yes, a REST API with keys, rate limits and an OpenAPI 3.1 description. See the [API reference](api.md), the [PHP client](../php-client/) and the [other clients](../examples/).

### Can a link go to different pages for different visitors?

Yes. A link can send visitors to other destinations by country, device, operating system or language, and can rotate across up to 10 destinations for A/B tests.

### What can the QR codes do?

Custom shapes, colors and a logo, exported as SVG or PNG. Besides links, there are codes for Wi-Fi, contact cards, email and phone numbers.

### Can I translate the interface?

The interface is in English and all its text sits in one file, which you may translate into another left-to-right language. The installer stays in English.

### Is there a mobile app or a browser extension?

No. Short Link runs in the browser on phones and computers, and the REST API connects it to other systems.

## Data and privacy

### Where is my data stored?

In your own database on your own hosting.

### Are visitor IP addresses stored?

No. IP addresses are not stored with clicks. Countries come from Cloudflare or from a free country list that you import.

### Does the script contact outside servers?

About once a day it checks its license key with the seller's server, sending the domain, version, product code and key. Optional services such as Stripe, captcha, Google sign-in, Google Safe Browsing and Crisp chat are off until you switch them on.

### What happens if the license server cannot be reached?

Nothing changes for 14 days. After that only the admin panel closes until a check succeeds. Short links keep working.

### How does it deal with tracking consent?

Visitors whose browser sends a Global Privacy Control signal get no tracking pixels. Short Link does not ask visitors for consent, so check which privacy rules apply to you before you use pixels.

## Moving from another shortener

### Can I import links from Bitly?

You can import the long addresses and endings from a CSV export. `bit.ly` links themselves stay with Bitly, and click history cannot be moved. See [import and migration](import-and-migration.md#move-from-bitly).

### Can I import links from YOURLS?

Yes. Export the `yourls_url` table as CSV and run the [converter](../tools/convert_links_csv.py). See [import and migration](import-and-migration.md#move-from-yourls).

### Can I export my links again later?

Yes. Links and clicks can be exported as CSV at any time.

## Buying and help

### What is the refund policy?

A full refund within 14 days of purchase, for any reason. The license key is then switched off.

### How do I get help?

Every license includes six months of help with installation and faults, through tickets at <https://support.abisektamang.com> or `support@abisektamang.com`. The [product guide](https://shortlink.abisektamang.com/docs/) covers every screen.

### Can I use one license on several domains?

The One domain license covers one domain, the Five domains license covers five, and Unlimited has no limit. A subdomain counts as its own domain. See [licensing and pricing](licensing-and-pricing.md).

---

[Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)

# Requirements for a self-hosted PHP URL shortener

What your hosting needs to run Short Link. Most cPanel and HestiaCP shared hosting plans already fit. The installer checks every item and tells you what is missing before anything is written to the database.

## Server

| Item | Needed |
|---|---|
| PHP | 8.1 or newer. 8.3 or newer is recommended, because older versions no longer get security fixes. |
| Required extensions | `pdo_mysql`, `mbstring`, `openssl`, `curl`, `gd`, `json`, `fileinfo` |
| For the license key | `sodium` |
| Optional extensions | `intl` (domain names with non-English letters), `zlib` (importing packed country lists) |
| Database | One empty MySQL 5.7+ or MariaDB 10.2+ database |
| Web server | Apache or LiteSpeed with `mod_rewrite` and `.htaccess` (normal on cPanel and HestiaCP), or nginx |
| HTTPS | Required. A free certificate from AutoSSL or Let's Encrypt is fine. |
| Cron | One job that runs once an hour |

## Address

Short Link runs on a domain (`example.link`), a subdomain (`go.example.com`) or a folder (`example.com/go`). A short address is better, because it is part of every link.

Do not install it into a folder that already holds WordPress or another site. Use a subdomain or an empty folder.

## What you do not need

- Shell or SSH access
- Composer
- Node.js or a build step
- Docker

You upload the files and open the installer in your browser.

## Outside connections

- About once a day the site checks its license key with the seller's server.
- Optional services are all switched off after installation: Stripe, a captcha provider, Google Safe Browsing, Google sign-in and Crisp live chat.
- For country statistics and country redirects, put Cloudflare in front of the site or import a free country list once.

## Email

A mailbox on your own domain is recommended, so that sign-up and password emails arrive.

## Check your own hosting

In cPanel, open **MultiPHP Manager** to see the PHP version of each domain and **Select PHP Version** to see the extensions. On a VPS:

```bash
php -v
php -m | grep -Ei 'pdo_mysql|mbstring|openssl|curl|gd|json|fileinfo|sodium|intl|zlib'
mysql --version
```

---

Next: [install on cPanel](install-cpanel.md) or [install on a VPS](install-vps.md). Official page: [Requirements](https://shortlink.abisektamang.com/docs/requirements).

[Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)

# Short Link REST API reference

Create short links, read click statistics and download QR codes from your own programs. This page describes version 1 of the API in Short Link 1.4. Ready-made clients for PHP, Python, Node.js and cURL are in the [examples folder](../examples/).

Your own site also serves a machine-readable OpenAPI 3.1 description, without a key, at:

```text
https://go.example.com/api/v1/openapi.json
```

`go.example.com` stands for the address of your Short Link site everywhere on this page.

## Contents

- [Get a key](#get-a-key)
- [Authentication](#authentication)
- [Requests and answers](#requests-and-answers)
- [Endpoints](#endpoints)
- [Link fields](#link-fields)
- [Examples](#examples)
- [Errors](#errors)
- [Rate limits](#rate-limits)
- [Keeping your key safe](#keeping-your-key-safe)

## Get a key

1. Your plan must include **Developer API**. Admins always have it.
2. Open **Developer API** in the user panel.
3. Enter a name and press **Create key**.
4. Copy the key right away. It starts with `sl_` and is shown only once.

An account can hold up to 20 keys. **Revoke** stops a key immediately.

## Authentication

Send the key in one of these headers:

```http
X-API-Key: sl_your_key
```

```http
Authorization: Bearer sl_your_key
```

Some shared hosting removes the `Authorization` header before PHP sees it. If a valid key always answers `401`, use `X-API-Key`. The clients in this repository use `X-API-Key` for that reason.

## Requests and answers

- Base address: `https://go.example.com/api/v1`
- Send JSON with `Content-Type: application/json`. Bodies over 1 MB are refused.
- Unknown fields are refused, so a typo in a field name is reported and not silently ignored.
- Times are UTC in ISO 8601 form: `2027-01-31T18:00:00Z`.
- A single item comes back as `{"data": {...}}`.
- A list comes back as `{"data": [...], "meta": {"page": 1, "per_page": 25, "total": 60, "pages": 3}}`.
- Lists take `page` (from 1) and `per_page` (1 to 100, default 25).

## Endpoints

### Account

| Method | Path | What it does |
|---|---|---|
| `GET` | `/me` | Your plan, what you have used and the key in use |
| `GET` | `/domains` | Domains you can use for a short link. The main domain has the id `0`. |

### Links

| Method | Path | What it does |
|---|---|---|
| `GET` | `/links` | List links, newest first |
| `POST` | `/links` | Create a link. Only `url` is required. |
| `POST` | `/links/bulk` | Create 1 to 50 links. Counts as one request. |
| `GET` | `/links/lookup?short=…` | Find a link by its full short address or only its ending |
| `GET` | `/links/{id}` | Read a link |
| `PATCH` | `/links/{id}` | Change a link. Send only the fields to change; `null` clears a field. |
| `DELETE` | `/links/{id}` | Delete a link and its clicks for good. Answers `204`. |
| `GET` | `/links/{id}/stats` | Clicks of a link |
| `GET` | `/links/{id}/qr` | QR code of a link, as an image |

Filters for `GET /links`:

| Parameter | Values | Meaning |
|---|---|---|
| `q` | text | Text in the title, the ending or the destination |
| `campaign_id` | number | Only links of this campaign |
| `domain_id` | number | Only links on this domain |
| `archived` | `no` (default), `yes`, `all` | Leave out archived links, show only these, or both |
| `sort` | `newest` (default), `oldest`, `clicks` | Order of the list |

### Campaigns

| Method | Path | What it does |
|---|---|---|
| `GET` | `/campaigns` | List campaigns, newest first |
| `POST` | `/campaigns` | Create a campaign: `name` (required, up to 80 characters) and `color` (such as `#F47230`) |
| `GET` | `/campaigns/{id}` | Read a campaign, with its number of links and clicks |
| `PATCH` | `/campaigns/{id}` | Change the name or color |
| `DELETE` | `/campaigns/{id}` | Delete a campaign. Its links stay in your account. |

### Bio pages

| Method | Path | What it does |
|---|---|---|
| `GET` | `/bio` | List bio pages, newest first |
| `GET` | `/bio/{id}/stats` | Visits of a bio page and the clicks on each button |

## Link fields

Fields you can send to `POST /links`, to each item of `POST /links/bulk`, and to `PATCH /links/{id}`:

| Field | Type | Meaning |
|---|---|---|
| `url` | text | Where the link goes. Required when creating. |
| `slug` | text | The ending after the slash: letters, numbers, hyphens and underscores, 2 to 60 characters. Left out, a short random ending is chosen. |
| `domain_id` | number | A domain from `GET /domains`. `0` is the main domain. |
| `title` | text or null | A name only you see, up to 190 characters |
| `campaign_id` | number or null | One of your campaigns |
| `redirect_code` | `302`, `301` or `307` | How browsers are sent on |
| `mode` | `direct` or `splash` | Go straight to the page, or show a splash page first |
| `splash` | object or null | Text of the splash page: `heading`, `message`, `button`, `seconds` |
| `starts_at` | time or null | The link opens from this time |
| `expires_at` | time or null | The link closes at this time |
| `click_limit` | number or null | The link closes after this many clicks |
| `expired_url` | text or null | Where visitors go once the link is closed |
| `targets` | list | Other destinations by `country`, `device`, `os` or `language`. Each item has `type`, a list of `values` and a `url`. |
| `rotation` | list | Destinations that take turns (A/B testing). Each item has a `url` and a `weight`. |
| `pixel_ids` | list of numbers | Ids of your tracking pixels |
| `pass_query` | true or false | Add the visitor's query string to the destination |
| `password` | text or null | Visitors must type it first, 4 to 72 characters. It is never sent back. |
| `is_active` | true or false | `PATCH` only. `false` switches the link off. |
| `is_archived` | true or false | `PATCH` only. `true` hides the link from the list. |

A link in an answer also carries `id`, `short_url`, `has_password`, `blocked_reason`, `clicks`, `unique_clicks`, `last_click_at`, `created_at` and `updated_at`.

The accepted values for `targets` are listed under **Developer API** in your own site.

## Examples

Set these once in your shell:

```bash
export SHORTLINK_URL='https://go.example.com'
export SHORTLINK_API_KEY='sl_your_key'
```

### Create a link

```bash
curl -X POST "$SHORTLINK_URL/api/v1/links" \
  -H "X-API-Key: $SHORTLINK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/spring-sale","slug":"spring-sale","title":"Spring sale"}'
```

Answer, with status `201`:

```json
{
  "data": {
    "id": 7,
    "short_url": "https://go.example.com/spring-sale",
    "url": "https://example.com/spring-sale",
    "slug": "spring-sale",
    "title": "Spring sale",
    "clicks": 0
  }
}
```

The answer holds every link field; it is shortened here.

### Create a link that closes on a date

```bash
curl -X POST "$SHORTLINK_URL/api/v1/links" \
  -H "X-API-Key: $SHORTLINK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/tickets",
    "slug": "tickets",
    "expires_at": "2027-01-31T18:00:00Z",
    "expired_url": "https://example.com/sold-out"
  }'
```

### Create many links at once

```bash
curl -X POST "$SHORTLINK_URL/api/v1/links/bulk" \
  -H "X-API-Key: $SHORTLINK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"links":[
        {"url":"https://example.com/spring-sale","slug":"menu-2027","title":"Spring sale"},
        {"url":"https://example.com/menu"}
      ]}'
```

Good items are saved even when others fail. The answer lists one result per item, with its `index` (from 0), a `status` (`201` or the error status), and either the `link` or the `error`. `meta` holds the `created` and `failed` counts.

To create thousands of links from a CSV file, use the bundled client, which sends them 50 at a time:

```bash
python3 examples/shortlink.py bulk links.csv --dry-run   # check first
python3 examples/shortlink.py bulk links.csv
```

### Find a link by its short address

```bash
curl -G "$SHORTLINK_URL/api/v1/links/lookup" \
  -H "X-API-Key: $SHORTLINK_API_KEY" \
  --data-urlencode "short=https://go.example.com/spring-sale"
```

### Change a link

```bash
curl -X PATCH "$SHORTLINK_URL/api/v1/links/7" \
  -H "X-API-Key: $SHORTLINK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"title":"Summer sale","url":"https://example.com/summer-sale"}'
```

### Read click statistics

```bash
curl "$SHORTLINK_URL/api/v1/links/7/stats?from=2027-01-01&to=2027-01-31" \
  -H "X-API-Key: $SHORTLINK_API_KEY"
```

`from` and `to` are days in UTC. Left out, you get the last 30 days. The answer holds `clicks`, `unique`, `qr` (scans), a `series` with one number per day, and `breakdowns` with the top 8 of each group: `country`, `device`, `os`, `browser`, `language`, `referrer` and `source`. A range of one day comes back in hours.

### Download a QR code

```bash
curl "$SHORTLINK_URL/api/v1/links/7/qr?format=png&size=1000&fg=1B4332&shape=rounded" \
  -H "X-API-Key: $SHORTLINK_API_KEY" \
  --output spring-sale.png
```

| Parameter | Values | Default |
|---|---|---|
| `format` | `svg`, `png` | `svg` |
| `size` | 100 to 2000, width in pixels for PNG | `800` |
| `fg` | Color of the code, six hex digits. Write `#` as `%23` or leave it out. | `000000` |
| `bg` | Background color, or `transparent` | `FFFFFF` |
| `shape` | `square`, `rounded`, `dots` | `square` |
| `eye` | Shape of the three corners: `square`, `rounded`, `circle` | `square` |
| `margin` | 0 to 10, empty space around the code | `4` |
| `level` | `L`, `M`, `Q`, `H`. How much damage the code survives; `H` is the most. | `M` |

## Errors

Every error has the same shape:

```json
{
  "error": "validation",
  "message": "Check the fields.",
  "fields": { "slug": "This ending is taken." }
}
```

`error` is a fixed code for your program, `message` is for people, and `fields` names each wrong field. `fields` is empty for other errors. The wording of the messages on your site may differ from this example.

| Status | `error` | Meaning |
|---|---|---|
| 400 | `bad_request` | The body is not valid JSON |
| 401 | `unauthorized` | The key is missing, wrong or revoked, or the account is closed |
| 402 | `plan_limit` | Your plan does not include this, or the allowance is used up |
| 404 | `not_found` | No such address, or the item is not in your account |
| 405 | `method_not_allowed` | Wrong method. The `Allow` header lists the valid ones. |
| 413 | `too_large` | The body is over 1 MB |
| 415 | `unsupported_type` | `Content-Type` is not `application/json` |
| 422 | `validation` | A value is missing or wrong. `fields` says which and why. |
| 429 | `rate_limited` | Too many requests in a minute. Wait the seconds in `Retry-After`. |
| 500 | `server_error` | Something failed on the server. Try again later. |
| 503 | `unavailable` | The site is under maintenance |

## Rate limits

The plan sets the number of requests per minute, shared by all keys of an account. Each answer tells you where you stand:

```http
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 59
X-RateLimit-Reset: 30
```

On `429`, wait the number of seconds in `Retry-After` and send the request again. A `429` request did nothing, so repeating it is safe. Do not automatically repeat a `POST` after a timeout or a `500`: the link may already exist. Look it up with `GET /links/lookup` first.

`POST /links/bulk` counts as one request for up to 50 links.

## Keeping your key safe

- Keep the key on a server, in an environment variable or a file outside the web root. Never put it in browser JavaScript, a mobile app or a public repository.
- Use `https` only. The bundled clients refuse plain `http` except for `localhost`.
- Do not follow redirects with the key attached. The bundled clients never do.
- Use one key per program, so you can revoke one without stopping the others.
- If a key leaks, press **Revoke** under **Developer API** and create a new one.

---

Official page: [API](https://shortlink.abisektamang.com/docs/api) · [Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)

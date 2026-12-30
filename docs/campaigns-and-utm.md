# Campaigns, UTM tags and tracking pixels

How to measure a marketing campaign with branded short links: tag the destination, group the links, and compare the numbers.

## 1. Tag the destination with UTM values

UTM tags are query values that analytics tools such as Google Analytics read to tell campaigns apart. Add them to the long address before you shorten it.

| Tag | Answers | Example |
|---|---|---|
| `utm_source` | Where does the visitor come from? | `newsletter`, `instagram`, `poster` |
| `utm_medium` | Through what kind of channel? | `email`, `social`, `qr`, `cpc` |
| `utm_campaign` | Which campaign? | `spring-sale` |
| `utm_content` | Which ad or placement? (optional) | `header-button` |
| `utm_term` | Which paid keyword? (optional) | `url shortener` |

The builder in this repository adds them without breaking the rest of the address. It runs on your computer and contacts no server.

```bash
python3 tools/campaign_url.py 'https://example.com/product?color=blue' \
  --source newsletter --medium email --campaign spring-sale
```

```text
https://example.com/product?color=blue&utm_source=newsletter&utm_medium=email&utm_campaign=spring-sale
```

Existing values with the same name are replaced, other query values and the `#fragment` are kept, and addresses that are not `http` or `https` are refused.

Naming tips:

- Write every value in lower case. `Email` and `email` are counted separately by most tools.
- Use hyphens, not spaces.
- Keep a short list of allowed sources and mediums and stick to it.
- Never put names, email addresses or other personal data in a tag. Query strings end up in logs and browser histories.

## 2. Shorten the tagged address

Paste the result into Short Link, or create it through the API:

```bash
python3 examples/shortlink.py create \
  "$(python3 tools/campaign_url.py https://example.com/sale --source poster --medium qr --campaign spring-sale)" \
  --slug sale
```

For print, make one link per placement (`--content window`, `--content flyer`) and download a QR code for each. You then see which placement was scanned.

A link can also pass the visitor's own query string on to the destination: send `"pass_query": true` through the [API](api.md#link-fields). One short link then serves many tags: `go.example.com/sale?utm_source=poster`.

## 3. Group links into a campaign

A campaign in Short Link is a named, colored group of links. Its page shows the clicks, countries and devices of all its links together.

- Give it a name and a color, then choose it when you create a link, or tick existing links and move them.
- Deleting a campaign keeps its links.
- Through the API: `POST /campaigns`, then send `campaign_id` with each link.

## 4. Tracking pixels

A pixel tells an ad or analytics service that a short link was clicked, so you can build audiences from clicks. Add a pixel with a name, the service and the pixel id (only the id, not the whole code), then attach it to links on each link's **Pixels** tab.

Supported services: Google Analytics 4, Google Tag Manager, Meta (Facebook and Instagram), TikTok, LinkedIn, X, Pinterest and Snapchat.

Good to know:

- Links with pixels show a short loading page before they redirect.
- Visitors whose browser sends a Global Privacy Control signal get no pixels.
- Short Link does not ask visitors for consent. Find out which privacy rules apply to you before you switch pixels on.

## 5. Read the numbers

- **Clicks** in Short Link count visits to the short link. A click is not a sale.
- **Conversions** are measured on your own site by your analytics tool, using the UTM tags.
- Test each link once on a phone and once on a desktop before the campaign starts, and check that the visit appears under the right source.

---

Official page: [Campaigns and pixels](https://shortlink.abisektamang.com/docs/campaigns-pixels) · [Try the live demo](https://shortlink.abisektamang.com/demo/) · [Get Short Link](https://abisekta.gumroad.com/l/nynvfy)

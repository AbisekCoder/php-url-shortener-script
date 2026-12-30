#!/usr/bin/env node
// Short Link REST API client for Node.js 18+ (built-in fetch, no dependencies).
//
//   export SHORTLINK_URL='https://go.example.com'
//   export SHORTLINK_API_KEY='sl_...'
//
//   node shortlink.mjs me
//   node shortlink.mjs create https://example.com/spring-sale --slug spring-sale
//
// Or from your own code:
//
//   import { ShortLink } from './shortlink.mjs';
//   const link = await new ShortLink().createLink('https://example.com/spring-sale', { slug: 'spring-sale' });
//   console.log(link.short_url);
//
// Run this on a server, never in a browser: the API key must stay secret.
// API reference: https://shortlink.abisektamang.com/docs/api

import { writeFile } from 'node:fs/promises';
import { isIP } from 'node:net';
import { pathToFileURL } from 'node:url';

export const MAX_BULK = 50; // POST /links/bulk takes 1 to 50 links

export class ShortLinkError extends Error {
  constructor(message, { status = 0, code = '', fields = {}, retryAfter = null } = {}) {
    super(message);
    this.name = 'ShortLinkError';
    this.status = status;
    this.code = code;
    this.fields = fields;
    this.retryAfter = retryAfter;
  }
}

/** Turn the address of a Short Link site into the base address of its API. */
export function apiBase(siteUrl) {
  let url;
  try {
    url = new URL(String(siteUrl ?? '').trim());
  } catch {
    throw new TypeError('Give the full address of your Short Link site, for example https://go.example.com');
  }
  if (!['https:', 'http:'].includes(url.protocol) || !url.hostname) {
    throw new TypeError('Give the full address of your Short Link site, for example https://go.example.com');
  }
  if (url.username || url.password) {
    throw new TypeError('Do not put a user name or password in the site address.');
  }
  if (url.search || url.hash) {
    throw new TypeError('The site address must not contain ? or #.');
  }
  const host = url.hostname.replace(/^\[|\]$/g, '');
  const loopback = host === 'localhost' || host === '::1' || (isIP(host) === 4 && host.startsWith('127.'));
  if (url.protocol === 'http:' && !loopback) {
    throw new TypeError('Use https. Plain http is accepted for localhost only, so the key is never sent unencrypted.');
  }
  let path = url.pathname.replace(/\/+$/, '');
  if (!path.endsWith('/api/v1')) path += '/api/v1';
  return `${url.protocol}//${url.host}${path}`;
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/**
 * Client for one Short Link site.
 * Single items come back as an object (the "data" part of the answer).
 * Lists come back whole, as { data: [...], meta: {...} }.
 */
export class ShortLink {
  #key; // private, so the key never shows up in console.log(client)

  constructor({
    site = process.env.SHORTLINK_URL,
    apiKey = process.env.SHORTLINK_API_KEY,
    timeoutMs = 15000,
    maxRetries = 2,
    maxWaitMs = 60000,
  } = {}) {
    this.base = apiBase(site);
    if (!apiKey) {
      throw new TypeError('No API key. Set SHORTLINK_API_KEY (create a key under Developer API in your site).');
    }
    this.#key = apiKey;
    this.timeoutMs = timeoutMs;
    this.maxRetries = maxRetries;
    this.maxWaitMs = maxWaitMs;
    this.rateLimit = {};
  }

  async request(method, path, { query, body, raw = false } = {}) {
    const url = new URL(this.base + path);
    for (const [name, value] of Object.entries(query ?? {})) {
      if (value !== undefined && value !== null) url.searchParams.set(name, String(value));
    }
    const headers = {
      'X-API-Key': this.#key, // works even where hosting strips the Authorization header
      Accept: 'application/json',
      'User-Agent': 'shortlink-node-example/1.0',
    };
    let payload;
    if (body !== undefined) {
      payload = JSON.stringify(body);
      headers['Content-Type'] = 'application/json';
    }

    for (let attempt = 0; ; attempt++) {
      let response;
      try {
        response = await fetch(url, {
          method,
          headers,
          body: payload,
          redirect: 'manual', // the key must not travel to another address
          signal: AbortSignal.timeout(this.timeoutMs),
        });
      } catch (cause) {
        throw new ShortLinkError(`Could not reach ${this.base}: ${cause?.cause?.message ?? cause.message}`);
      }

      for (const name of ['limit', 'remaining', 'reset']) {
        const value = response.headers.get(`x-ratelimit-${name}`);
        if (value !== null && /^\d+$/.test(value)) this.rateLimit[name] = Number(value);
      }

      if (response.ok) {
        if (raw) return Buffer.from(await response.arrayBuffer());
        const text = await response.text();
        if (response.status === 204 || text === '') return null;
        try {
          return JSON.parse(text);
        } catch {
          throw new ShortLinkError('The answer was not JSON. Check the site address.', { status: response.status });
        }
      }

      if (response.status >= 300 && response.status < 400) {
        throw new ShortLinkError(
          'The site answered with a redirect, which is not followed so the key is not passed on. Check the site address (https, www, folder).',
          { status: response.status, code: 'redirect' },
        );
      }

      const header = response.headers.get('retry-after');
      const retryAfter = header !== null && /^\d+$/.test(header) ? Number(header) : null;
      // 429 means the request was refused before it did anything, so it is safe to send again.
      // Nothing else is retried: a repeated POST could create the same link twice.
      if (response.status === 429 && attempt < this.maxRetries) {
        await response.arrayBuffer().catch(() => {});
        await sleep(Math.max(0, Math.min((retryAfter ?? 1) * 1000, this.maxWaitMs)));
        continue;
      }
      let answer = {};
      try {
        answer = JSON.parse(await response.text());
      } catch {
        // not JSON; keep the empty object
      }
      if (answer === null || typeof answer !== 'object') answer = {};
      throw new ShortLinkError(String(answer.message ?? 'Request failed'), {
        status: response.status,
        code: String(answer.error ?? ''),
        fields: answer.fields && typeof answer.fields === 'object' ? answer.fields : {},
        retryAfter,
      });
    }
  }

  // -- account ---------------------------------------------------------------

  async me() { return (await this.request('GET', '/me')).data; }
  async domains() { return (await this.request('GET', '/domains')).data; }

  // -- links -----------------------------------------------------------------

  /** Filters: q, campaign_id, domain_id, archived (no|yes|all), sort (newest|oldest|clicks), page, per_page. */
  links(filters = {}) { return this.request('GET', '/links', { query: filters }); }

  /** Only the destination is required. Other fields: slug, title, domain_id, campaign_id, expires_at, password ... */
  async createLink(url, fields = {}) {
    return (await this.request('POST', '/links', { body: { url, ...fields } })).data;
  }

  /** Create 1 to 50 links in one request. Good items are saved even when others fail. */
  bulkCreate(links) {
    if (!Array.isArray(links) || links.length < 1 || links.length > MAX_BULK) {
      throw new RangeError(`Send from 1 to ${MAX_BULK} links at a time.`);
    }
    return this.request('POST', '/links/bulk', { body: { links } });
  }

  /** Find a link by its full short address or only its ending. */
  async lookup(short) { return (await this.request('GET', '/links/lookup', { query: { short } })).data; }

  async getLink(id) { return (await this.request('GET', `/links/${Number(id)}`)).data; }

  /** Send only the fields to change. null clears a field. */
  async updateLink(id, changes) {
    return (await this.request('PATCH', `/links/${Number(id)}`, { body: changes })).data;
  }

  /** Removes the link and its clicks for good. */
  async deleteLink(id) { await this.request('DELETE', `/links/${Number(id)}`); }

  /** Clicks of a link. Dates are YYYY-MM-DD in UTC; the default is the last 30 days. */
  async stats(id, { from, to } = {}) {
    return (await this.request('GET', `/links/${Number(id)}/stats`, { query: { from, to } })).data;
  }

  /** The QR code image itself, as a Buffer. Options: format (svg|png), size, fg, bg, shape, eye, margin, level. */
  qr(id, options = {}) { return this.request('GET', `/links/${Number(id)}/qr`, { query: options, raw: true }); }

  // -- campaigns and bio pages -----------------------------------------------

  campaigns(paging = {}) { return this.request('GET', '/campaigns', { query: paging }); }

  async createCampaign(name, color) {
    return (await this.request('POST', '/campaigns', { body: color ? { name, color } : { name } })).data;
  }

  bioPages(paging = {}) { return this.request('GET', '/bio', { query: paging }); }

  async bioStats(id, { from, to } = {}) {
    return (await this.request('GET', `/bio/${Number(id)}/stats`, { query: { from, to } })).data;
  }
}

// -- command line --------------------------------------------------------------

function parseArgs(list) {
  const positional = [];
  const options = {};
  for (let i = 0; i < list.length; i++) {
    if (list[i].startsWith('--')) {
      const name = list[i].slice(2);
      const next = list[i + 1];
      options[name] = next === undefined || next.startsWith('--') ? true : list[++i];
    } else {
      positional.push(list[i]);
    }
  }
  return { positional, options };
}

const USAGE = `Usage: node shortlink.mjs <command>

  me                                  your plan, usage and the key in use
  create <long-url> [--slug x] [--title y]
  list [--q text] [--sort newest|oldest|clicks]
  lookup <short-address-or-ending>
  stats <id> [--from YYYY-MM-DD] [--to YYYY-MM-DD]
  qr <id> <file> [--format svg|png] [--size 800]

Reads SHORTLINK_URL and SHORTLINK_API_KEY from the environment.`;

async function main(argv) {
  const [command, ...rest] = argv;
  const { positional, options } = parseArgs(rest);
  if (!command || command === 'help' || options.help) {
    console.log(USAGE);
    return command ? 0 : 64;
  }
  const show = (value) => console.log(JSON.stringify(value, null, 2));
  const client = new ShortLink();
  switch (command) {
    case 'me':
      show(await client.me());
      break;
    case 'create': {
      if (!positional[0]) throw new TypeError('create needs a long address.');
      const fields = {};
      if (typeof options.slug === 'string') fields.slug = options.slug;
      if (typeof options.title === 'string') fields.title = options.title;
      const link = await client.createLink(positional[0], fields);
      console.log(link.short_url);
      break;
    }
    case 'list':
      show(await client.links({ q: options.q, sort: options.sort }));
      break;
    case 'lookup':
      if (!positional[0]) throw new TypeError('lookup needs a short address or an ending.');
      show(await client.lookup(positional[0]));
      break;
    case 'stats':
      show(await client.stats(positional[0], { from: options.from, to: options.to }));
      break;
    case 'qr': {
      if (!positional[0] || !positional[1]) throw new TypeError('qr needs a link id and a file name.');
      const image = await client.qr(positional[0], { format: options.format, size: options.size });
      await writeFile(positional[1], image, { flag: 'wx' }); // "wx": never overwrite an existing file
      console.log(`Saved ${image.length} bytes to ${positional[1]}`);
      break;
    }
    default:
      console.error(USAGE);
      return 64;
  }
  return 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main(process.argv.slice(2)).then(
    (code) => { process.exitCode = code; },
    (error) => {
      console.error(`Error${error.status ? ` ${error.status}` : ''}: ${error.message}`);
      for (const [name, what] of Object.entries(error.fields ?? {})) console.error(`  ${name}: ${what}`);
      process.exitCode = 1;
    },
  );
}

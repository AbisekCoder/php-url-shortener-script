<?php
/**
 * Short Link REST API client for PHP 8.1+.
 *
 * One file, no Composer. Needs the cURL extension.
 *
 *   require 'ShortLink.php';
 *   $client = ShortLink::fromEnv();   // reads SHORTLINK_URL and SHORTLINK_API_KEY
 *   $link = $client->createLink('https://example.com/spring-sale', ['slug' => 'spring-sale']);
 *   echo $link['short_url'];
 *
 * Single items come back as an array (the "data" part of the answer).
 * Lists come back whole, as ['data' => [...], 'meta' => [...]].
 *
 * Keep the API key on the server: in an environment variable or a config file
 * outside the web root. Never send it to the browser.
 *
 * API reference: https://shortlink.abisektamang.com/docs/api
 */

declare(strict_types=1);

final class ShortLinkException extends RuntimeException
{
    /** @param array<string, string> $fields Field name and what is wrong with it. */
    public function __construct(
        string $message,
        public readonly int $status = 0,
        public readonly string $errorCode = '',
        public readonly array $fields = [],
        public readonly ?int $retryAfter = null,
    ) {
        parent::__construct($message, $status);
    }
}

final class ShortLink
{
    /** POST /links/bulk takes 1 to 50 links. */
    public const MAX_BULK = 50;

    /** @var array<string, int> Last seen X-RateLimit-* values: limit, remaining, reset. */
    public array $rateLimit = [];

    private string $base;

    public function __construct(
        string $siteUrl,
        #[\SensitiveParameter] private string $apiKey,
        private int $timeout = 15,
        private int $maxRetries = 2,
        private int $maxWait = 60,
    ) {
        if (!extension_loaded('curl')) {
            throw new ShortLinkException('The PHP cURL extension is required.');
        }
        if ($apiKey === '') {
            throw new ShortLinkException('No API key. Create one under Developer API in your site.');
        }
        $this->base = self::apiBase($siteUrl);
    }

    /** Build a client from the SHORTLINK_URL and SHORTLINK_API_KEY environment variables. */
    public static function fromEnv(): self
    {
        return new self((string) getenv('SHORTLINK_URL'), (string) getenv('SHORTLINK_API_KEY'));
    }

    /** Turn the address of a Short Link site into the base address of its API. */
    public static function apiBase(string $siteUrl): string
    {
        $parts = parse_url(trim($siteUrl));
        $scheme = is_array($parts) ? strtolower($parts['scheme'] ?? '') : '';
        $host = is_array($parts) ? strtolower($parts['host'] ?? '') : '';
        if (!is_array($parts) || !in_array($scheme, ['https', 'http'], true) || $host === '') {
            throw new ShortLinkException('Give the full address of your Short Link site, for example https://go.example.com');
        }
        if (isset($parts['user']) || isset($parts['pass'])) {
            throw new ShortLinkException('Do not put a user name or password in the site address.');
        }
        // PHP and cURL do not read every odd address the same way, so only plain host names pass.
        if (preg_match('/^(?:[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?|\\[[0-9a-f:.]+\\])$/', $host) !== 1) {
            throw new ShortLinkException('The host name may only hold letters, numbers, dots and hyphens (use the xn-- form for other letters).');
        }
        if (isset($parts['query']) || isset($parts['fragment'])) {
            throw new ShortLinkException('The site address must not contain ? or #.');
        }
        $bare = trim($host, '[]');
        $loopback = $bare === 'localhost' || $bare === '::1'
            || (str_starts_with($bare, '127.') && filter_var($bare, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4) !== false);
        if ($scheme === 'http' && !$loopback) {
            throw new ShortLinkException('Use https. Plain http is accepted for localhost only, so the key is never sent unencrypted.');
        }
        $path = rtrim($parts['path'] ?? '', '/');
        if (!str_ends_with($path, '/api/v1')) {
            $path .= '/api/v1';
        }
        return $scheme . '://' . $host . (isset($parts['port']) ? ':' . $parts['port'] : '') . $path;
    }

    // -- account -------------------------------------------------------------

    /** Your plan, what you have used and the key in use. */
    public function me(): array
    {
        return $this->request('GET', '/me')['data'];
    }

    /** Domains you can use for a short link. The main domain has the id 0. */
    public function domains(): array
    {
        return $this->request('GET', '/domains')['data'];
    }

    // -- links ---------------------------------------------------------------

    /** Filters: q, campaign_id, domain_id, archived (no|yes|all), sort (newest|oldest|clicks), page, per_page. */
    public function links(array $filters = []): array
    {
        return $this->request('GET', '/links', $filters);
    }

    /** Only the destination is required. Other fields: slug, title, domain_id, campaign_id, expires_at, password ... */
    public function createLink(string $url, array $fields = []): array
    {
        return $this->request('POST', '/links', [], ['url' => $url] + $fields)['data'];
    }

    /** Create 1 to 50 links in one request. Good items are saved even when others fail. */
    public function bulkCreate(array $links): array
    {
        if (count($links) < 1 || count($links) > self::MAX_BULK) {
            throw new ShortLinkException('Send from 1 to ' . self::MAX_BULK . ' links at a time.');
        }
        return $this->request('POST', '/links/bulk', [], ['links' => array_values($links)]);
    }

    /** Find a link by its full short address or only its ending. */
    public function lookup(string $short): array
    {
        return $this->request('GET', '/links/lookup', ['short' => $short])['data'];
    }

    public function getLink(int $id): array
    {
        return $this->request('GET', '/links/' . $id)['data'];
    }

    /** Send only the fields to change. null clears a field. */
    public function updateLink(int $id, array $changes): array
    {
        return $this->request('PATCH', '/links/' . $id, [], $changes)['data'];
    }

    /** Removes the link and its clicks for good. */
    public function deleteLink(int $id): void
    {
        $this->request('DELETE', '/links/' . $id);
    }

    /** Clicks of a link. Dates are YYYY-MM-DD in UTC; the default is the last 30 days. */
    public function stats(int $id, ?string $from = null, ?string $to = null): array
    {
        return $this->request('GET', '/links/' . $id . '/stats', ['from' => $from, 'to' => $to])['data'];
    }

    /** The QR code image itself. Options: format (svg|png), size, fg, bg, shape, eye, margin, level. */
    public function qr(int $id, array $options = []): string
    {
        return $this->request('GET', '/links/' . $id . '/qr', $options, null, true);
    }

    // -- campaigns and bio pages ---------------------------------------------

    public function campaigns(array $paging = []): array
    {
        return $this->request('GET', '/campaigns', $paging);
    }

    public function createCampaign(string $name, ?string $color = null): array
    {
        $body = ['name' => $name] + ($color !== null ? ['color' => $color] : []);
        return $this->request('POST', '/campaigns', [], $body)['data'];
    }

    public function updateCampaign(int $id, array $changes): array
    {
        return $this->request('PATCH', '/campaigns/' . $id, [], $changes)['data'];
    }

    /** Its links stay in your account. */
    public function deleteCampaign(int $id): void
    {
        $this->request('DELETE', '/campaigns/' . $id);
    }

    public function bioPages(array $paging = []): array
    {
        return $this->request('GET', '/bio', $paging);
    }

    public function bioStats(int $id, ?string $from = null, ?string $to = null): array
    {
        return $this->request('GET', '/bio/' . $id . '/stats', ['from' => $from, 'to' => $to])['data'];
    }

    // -- transport -----------------------------------------------------------

    /**
     * @param array<string, mixed> $query
     * @param array<string|int, mixed>|null $body
     * @return mixed Decoded JSON, the raw body when $raw is true, or null for an empty answer.
     */
    public function request(string $method, string $path, array $query = [], ?array $body = null, bool $raw = false): mixed
    {
        $url = $this->base . $path;
        $query = array_filter($query, static fn ($value) => $value !== null);
        if ($query !== []) {
            $url .= '?' . http_build_query($query, '', '&', PHP_QUERY_RFC3986);
        }
        $headers = [
            'X-API-Key: ' . $this->apiKey, // works even where hosting strips the Authorization header
            'Accept: application/json',
            'User-Agent: shortlink-php-example/1.0',
        ];
        $payload = null;
        if ($body !== null) {
            $payload = json_encode($body === [] ? new stdClass() : $body, JSON_THROW_ON_ERROR | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);
            $headers[] = 'Content-Type: application/json';
        }

        for ($attempt = 0; ; $attempt++) {
            $seen = [];
            $curl = curl_init($url);
            curl_setopt_array($curl, [
                CURLOPT_CUSTOMREQUEST => $method,
                CURLOPT_HTTPHEADER => $headers,
                CURLOPT_RETURNTRANSFER => true,
                CURLOPT_FOLLOWLOCATION => false, // the key must not travel to another address
                CURLOPT_PROTOCOLS => CURLPROTO_HTTPS | CURLPROTO_HTTP,
                CURLOPT_CONNECTTIMEOUT => min(10, $this->timeout),
                CURLOPT_TIMEOUT => $this->timeout,
                CURLOPT_SSL_VERIFYPEER => true,
                CURLOPT_SSL_VERIFYHOST => 2,
                CURLOPT_HEADERFUNCTION => static function ($handle, string $line) use (&$seen): int {
                    $colon = strpos($line, ':');
                    if ($colon !== false) {
                        $seen[strtolower(trim(substr($line, 0, $colon)))] = trim(substr($line, $colon + 1));
                    }
                    return strlen($line);
                },
            ]);
            if ($payload !== null) {
                curl_setopt($curl, CURLOPT_POSTFIELDS, $payload);
            }
            $text = curl_exec($curl);
            $status = (int) curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
            $problem = $text === false ? curl_error($curl) : '';
            unset($curl);

            if ($text === false) {
                throw new ShortLinkException('Could not reach ' . $this->base . ': ' . $problem);
            }
            foreach (['limit', 'remaining', 'reset'] as $name) {
                if (isset($seen['x-ratelimit-' . $name]) && ctype_digit($seen['x-ratelimit-' . $name])) {
                    $this->rateLimit[$name] = (int) $seen['x-ratelimit-' . $name];
                }
            }
            if ($status >= 200 && $status < 300) {
                if ($raw) {
                    return $text;
                }
                if ($status === 204 || $text === '') {
                    return null;
                }
                try {
                    return json_decode($text, true, 64, JSON_THROW_ON_ERROR);
                } catch (JsonException) {
                    throw new ShortLinkException('The answer was not JSON. Check the site address.', $status);
                }
            }
            if ($status >= 300 && $status < 400) {
                throw new ShortLinkException(
                    'The site answered with a redirect, which is not followed so the key is not passed on. Check the site address (https, www, folder).',
                    $status,
                    'redirect'
                );
            }

            $retryAfter = isset($seen['retry-after']) && ctype_digit($seen['retry-after']) ? (int) $seen['retry-after'] : null;
            // 429 means the request was refused before it did anything, so it is safe to send again.
            // Nothing else is retried: a repeated POST could create the same link twice.
            if ($status === 429 && $attempt < $this->maxRetries) {
                sleep(max(0, min($retryAfter ?? 1, $this->maxWait)));
                continue;
            }
            $answer = json_decode($text, true);
            $answer = is_array($answer) ? $answer : [];
            throw new ShortLinkException(
                (string) ($answer['message'] ?? 'Request failed'),
                $status,
                (string) ($answer['error'] ?? ''),
                is_array($answer['fields'] ?? null) ? $answer['fields'] : [],
                $retryAfter
            );
        }
    }
}

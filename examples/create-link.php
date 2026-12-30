<?php
/**
 * Create one short link from the command line with the PHP client.
 *
 *   export SHORTLINK_URL='https://go.example.com'
 *   export SHORTLINK_API_KEY='sl_...'
 *   php create-link.php https://example.com/spring-sale spring-sale "Spring sale"
 *
 * Prints the new short address.
 */

declare(strict_types=1);

// Command line only. If this folder is ever uploaded to a public web root,
// visitors must not be able to create links with your key by opening this file.
if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}

require __DIR__ . '/ShortLink.php';

[, $url, $slug, $title] = array_pad($argv, 4, null);

if ($url === null || in_array($url, ['-h', '--help'], true)) {
    fwrite(STDERR, "Usage: php create-link.php <long-url> [ending] [title]\n");
    exit(64);
}

try {
    $client = ShortLink::fromEnv();
    $fields = array_filter(
        ['slug' => $slug, 'title' => $title],
        static fn ($value) => $value !== null && $value !== ''
    );
    $link = $client->createLink($url, $fields);
    echo $link['short_url'], PHP_EOL;
} catch (ShortLinkException $error) {
    fwrite(STDERR, 'Error' . ($error->status ? ' ' . $error->status : '') . ': ' . $error->getMessage() . PHP_EOL);
    foreach ($error->fields as $name => $what) {
        fwrite(STDERR, "  {$name}: {$what}" . PHP_EOL);
    }
    exit(1);
}

# Security

## Report a problem privately

If you find a security problem in Short Link or in the code in this repository, please do not open a public issue. Write to:

- `support@abisektamang.com`, or
- a private ticket at <https://support.abisektamang.com>

Include what you found, the steps to reproduce it and the version you use.

## Never post secrets

Do not put any of these in an issue, a pull request or a screenshot:

- License keys or purchase codes
- API keys (they start with `sl_`)
- Database names, users or passwords
- Customer data or full server logs

If a key was posted by mistake, revoke it right away under **Developer API** in your site and create a new one.

## What this repository covers

This repository holds documentation, API clients and tools. The example clients are written to keep an API key safe: they read it from the environment, refuse plain `http`, never follow redirects and keep certificate checks on. See [how the clients protect your key](examples/README.md#how-the-clients-protect-your-key).

The Short Link application itself is not in this repository. Its own security notes are in the [product guide](https://shortlink.abisektamang.com/docs/security).

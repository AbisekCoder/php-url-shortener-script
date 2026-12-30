# Contributing

Corrections and improvements to the documentation, examples and tools are welcome.

## Good contributions

- A fix for something in the docs that is wrong or unclear
- A bug fix for an example or tool, with a test that fails before and passes after
- A client example in another language, in one file, without dependencies

## Before you open a pull request

Run the tests. They need Python 3.9+; the PHP, Node.js and cURL tests are skipped if those programs are missing.

```bash
python3 -m unittest discover -s tools -v
python3 -m unittest discover -s examples -v
```

Keep examples dependency-free, and keep the rules that protect the API key: read it from the environment, refuse plain `http`, do not follow redirects, set a timeout.

## What does not belong here

- Questions about a purchase or a license key. Use <https://support.abisektamang.com>.
- Security problems. See [SECURITY.md](SECURITY.md).
- The Short Link application code. It is commercial software and is not part of this repository.
- License keys, API keys, passwords or customer data, in any form.

By contributing you agree that your contribution is released under the [MIT License](LICENSE).

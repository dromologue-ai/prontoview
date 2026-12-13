# Security policy

## Reporting a vulnerability

Please report a vulnerability privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue or pull request for it.

Say what you found, how to reproduce it, and what an attacker could do with it. You will get an answer within five working days. Once a fix is released, the advisory is published with credit to you, unless you ask not to be named.

## Supported versions

Only the latest release receives security fixes. Upgrade to it before reporting, if you can.

## What ProntoView defends

ProntoView reads ontology files that may come from anyone, so it treats their content as data. In outline:

- The local server listens on the loopback address only, checks the `Host` and `Origin` of every request, and needs a fresh session token for every API call.
- The page has a strict Content Security Policy and never turns text from a source into markup.
- A compressed source may unpack only so far (`PRONTOVIEW_MAX_UNPACKED`), and no file can make ProntoView fetch anything from another machine.
- The MCP server talks over standard input and output and opens no network port.
- Each release is built and tested with a read-only token, and carries a provenance attestation. Check a download with `gh attestation verify FILE --repo dromologue-ai/prontoview`.

A report that breaks any of these is in scope.

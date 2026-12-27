# Security policy

## Reporting a vulnerability

Please report a vulnerability privately through GitHub's form, [Report a vulnerability](https://github.com/dromologue-ai/prontoview/security/advisories/new), which is also on the repository's **Security** tab. Do not open a public issue or pull request for it.

Say what you found, how to reproduce it, and what an attacker could do with it.

## Disclosure and timelines

- You will get an answer within five working days, saying whether the report is accepted.
- An accepted vulnerability is fixed in a release as soon as it can be, and we aim for 30 days, sooner when it is being used.
- Once the fix is released, the advisory is disclosed publicly, through [GitHub's security advisories](https://github.com/dromologue-ai/prontoview/security/advisories), with credit to you unless you ask not to be named. We ask you not to disclose it before then, or before 90 days have passed, whichever comes first.

## Supported versions

Only the latest release receives security fixes. Upgrade to it before reporting, if you can.

## What ProntoView defends

ProntoView reads ontology files that may come from anyone, so it treats their content as data. In outline:

- The local server listens on the loopback address only, checks the `Host` and `Origin` of every request, and needs a fresh session token for every API call.
- The page has a strict Content Security Policy and never turns text from a source into markup.
- A compressed source may unpack only so far (`PRONTOVIEW_MAX_UNPACKED`), and no file can make ProntoView fetch anything from another machine.
- Signing in with GitHub happens only when a person asks. The token is held in the local server's memory, is never written to disk or given to the page, and is sent only to GitHub's API.
- The MCP server talks over standard input and output and opens no network port.
- Each release is built and tested with a read-only token, and carries a provenance attestation. Check a download with `gh attestation verify FILE --repo dromologue-ai/prontoview`.

A report that breaks any of these is in scope.

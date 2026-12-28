# Let people save on your site

`prontoview publish --start` puts an ontology editor on a static site. What people make there is kept in their own
browser. If you have a service that can keep it for them, the page can sign them in to that service and save there, so
they can open their work on another computer. ProntoView runs no such service. This page says how to name one, and what
one must answer.

## Name the service

```bash
prontoview publish site/editor --source tools=tools.ttl --start \
  --save-to https://keeps.example/api/saved \
  --save-label "Example" \
  --save-client https://your-site.example/client.json \
  --save-ways "Google or GitHub"
```

- `--save-to` is the address of the saved ontologies, called the **resource** below.
- `--save-label` is what the page calls the service.
- `--save-client` is the address of a file on your site that tells the service who is asking.
- `--save-ways`, which you can leave out, says how people sign in there.

The file that `--save-client` names is a client metadata document. It gives the exact address of the folder that holds
the page, where people are sent back to:

```json
{
  "client_id": "https://your-site.example/client.json",
  "client_name": "Your site",
  "redirect_uris": ["https://your-site.example/editor/"],
  "grant_types": ["authorization_code", "refresh_token"],
  "response_types": ["code"],
  "token_endpoint_auth_method": "none"
}
```

The page then carries a Content Security Policy that lets it speak to your site and to that service alone. Nothing is
asked of the service until a person chooses to sign in.

## What the service answers

**Where to sign in.** For the resource `https://keeps.example/api/saved`, the page reads
`https://keeps.example/.well-known/oauth-protected-resource/api/saved` ([RFC 9728](https://www.rfc-editor.org/rfc/rfc9728)),
which gives `resource`, `authorization_servers` and `scopes_supported`. It then reads that server's
`/.well-known/oauth-authorization-server` ([RFC 8414](https://www.rfc-editor.org/rfc/rfc8414)), which gives `issuer`,
`authorization_endpoint`, `token_endpoint` and, if there is one, `revocation_endpoint`. Each document must name itself as it
was asked for.

**Signing in.** The authorisation code flow with PKCE and the `S256` method, for a client with no secret, whose identifier
is the address of its metadata document. The request names the `resource` and every scope in `scopes_supported`. The answer
should carry `iss` ([RFC 9207](https://www.rfc-editor.org/rfc/rfc9207)). The scope must open the saved ontologies and
nothing else of the person's account, because the key is kept in their browser.

**Tokens.** The token endpoint gives `access_token`, `refresh_token` and `expires_in`. A refresh token should be replaced
each time it is used. Allow the old one to be used again for some seconds and give the same answer: a person who leaves
the page while the answer is on its way will ask again with it.

**Ontologies.** Each request carries `Authorization: Bearer` and JSON.

| Request | Answer |
|---|---|
| `GET` resource | `200` with `{"saved": [{"id", "title", "kind", "revision", "size", "changed"}]}`; `changed` is in seconds since 1970 |
| `POST` resource, with `{"title", "kind", "text"}` | `201` with `{"id", "revision"}` |
| `GET` resource`/ID` | `200` with `{"id", "title", "kind", "revision", "text"}` |
| `POST` resource`/ID`, with `{"title", "kind", "text", "revision"}` | `200` with `{"id", "revision"}`, or `409` when the account holds another revision than the one named |
| `POST` resource`/ID/delete` | `200` |

`kind` is `ontology`, `vocabulary`, `taxonomy` or `data`. `text` is Turtle, or TriG where the data has named
graphs. An ID that is not the person's is `404`, and a
key that is not accepted is `401`. Any other refusal may carry `detail`, a sentence the page shows.

**Browsers.** The page is on another site than the service, so each of these addresses but the sign-in page must answer a
browser's `OPTIONS` request and send `Access-Control-Allow-Origin`. The page sends no cookies. Do not allow credentials.

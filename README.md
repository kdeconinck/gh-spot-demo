# gh-spot-demo

A minimal sample repository demonstrating [rSpot](https://github.com/kdeconinck/rSpot) pull request annotations in
GitHub Actions using `--format github`.

## Structure

- [`.github/workflows/rspot.yml`](.github/workflows/rspot.yml) — runs inline policy tests, then analyzes `src/` with
  `--format github --no-cache` using the `ghcr.io/kdeconinck/rspot:v1.0.0-beta1` container image.
- [`policies/rules.rspot`](policies/rules.rspot) — C# rules covering `error`, `warn`, and `info` severities plus
  inline `test` blocks.
- [`src/`](src/) — small sample files containing intentional findings to trigger PR annotations:
  - `src/HealthEndpoints.cs` — clean file with a documented `spot:ignore NO_RAW_OUTPUT` suppression.
  - `src/BillingEndpoints.cs` — registers `GET /orders` (paired with `src/OrdersEndpoints.cs` for `DUPLICATE_ROUTE`).
  - `src/OrdersEndpoints.cs` — triggers `SUPPRESS_EMPTY_REASON` (`::notice`), `NO_RAW_OUTPUT` (`::warning`),
    `NO_DATETIME_NOW` inside an interpolated string (`::warning`), and `DUPLICATE_ROUTE` (`::error`).
  - `src/Tests/ClockTests.cs` — exempted from `NO_DATETIME_NOW` via `excluding "**/Tests/**"`.

## How the workflow annotates PRs

The workflow combines both GitHub PR feedback mechanisms:

1. **Inline bot review comments** (`--format json` + [`.github/scripts/post_pr_review.py`](.github/scripts/post_pr_review.py))
   — posts a single PR review (`event: COMMENT`) with one replyable comment thread per finding on changed lines
   (deduplicated with hidden HTML markers). Findings outside the PR diff are summarized in the review body. Requires
   `permissions: pull-requests: write` and only runs for same-repo pull requests.
2. **Check-run annotations & CI gate** (`--format github`) — emits GitHub Actions workflow commands directly to
   stdout (`error` → `::error`, `warn` → `::warning`, `info` → `::notice`), appending `why` explanations with `%0A`,
   and exits `1` when any `error` finding exists.

Inside Docker, the workflow mounts `$GITHUB_WORKSPACE` at `/work:ro` and passes `-e GITHUB_WORKSPACE=/work` so
annotations on the `src` subdirectory emit repository-relative paths (`file=src/...`). For JSON findings, it analyzes
`.` so reported paths are already repository-relative.

## Try it locally

With Docker:

```sh
docker run --rm -v "$PWD:/work:ro" ghcr.io/kdeconinck/rspot:v1.0.0-beta1 \
  test policies/rules.rspot

docker run --rm -v "$PWD:/work:ro" -e GITHUB_WORKSPACE=/work \
  ghcr.io/kdeconinck/rspot:v1.0.0-beta1 \
  analyze policies/rules.rspot src --format github --no-cache
```

With a local `rspot` binary:

```sh
rspot test policies/rules.rspot
rspot analyze policies/rules.rspot src --format github --no-cache
rspot analyze policies/rules.rspot src --show-snippets --show-suppressed --no-cache
```

## See it on a PR

1. Create a GitHub repository and push `main`.
2. Open a pull request touching any file in `src/` (for example, changing `src/OrdersEndpoints.cs`).
3. GitHub turns each emitted `::error`, `::warning`, and `::notice` line into an annotation on the PR check run and
   diff.
4. Remove or rename the duplicate `app.MapGet("/orders", ...)` in `src/OrdersEndpoints.cs` (or
   `src/BillingEndpoints.cs`) to make the workflow pass with warning/notice annotations only.

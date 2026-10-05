# monitor-notify-skeleton

A reusable base repository for applications whose core loop is:

> fetch data from a source → evaluate each item against criteria → notify Discord when the evaluation says yes.

You fork this repo, write two files (`adapter.py` and `evaluator.py`), and
get a working monitor-and-notify service with the infrastructure already
solved: browser identity, WAF recovery, database coordination,
multi-container scaling via leases, health reporting, log aggregation,
and Discord command scaffolding.

## Two modes

- **Watchlist mode** tracks a user-defined list of items (products,
  listings, IDs) and notifies on state changes. The classic
  price/stock monitor.
- **Stream mode** watches a source for new items matching criteria and
  notifies on matches. Reddit job postings, RSS feeds, new listings
  under a price threshold.

Both modes run through the same core loop. The difference lives entirely
in the adapter (what `fetch` means) and the evaluator (how to decide). No
core code branches on mode.

## Architecture

Two deployment shapes, selected by `SERVICE_ROLE`:

- **`combined`** — Discord client and poller in one process, SQLite
  backend. Best for local development, small deployments, and single-host
  setups. No lease; the process is the only writer.
- **`discord` + `monitor`** — one Discord container, N monitor
  containers, Postgres backend. Monitor containers take a per-group
  lease so two containers on the same source take turns rather than
  competing. Best for production and any case where a source rate-limits
  or fingerprint-blocks on egress IP.

The full runtime, database schema, and Dockerfiles arrive in commits 2
and 3. This first commit is the contract: interfaces, models, and
configuration.

## Writing an implementation

Every implementation lives under `implementations/<name>/` and provides:

- **`adapter.py`** — subclasses `BaseAdapter`. Fetches items from the
  source. Optional `search()` method if the source supports browsing.
- **`evaluator.py`** — subclasses `BaseEvaluator`. Decides whether an
  observation merits a notification.
- **`discovery.py`** — optional. Provides the Discord commands for
  creating and managing watches (a search UI for watchlist mode, a
  `/create` + `/list` flow for stream mode).
- **`config.py`** — implementation-specific environment variables.

See `docs/writing_an_adapter.md` and `docs/writing_an_evaluator.md`
(coming in commit 4).

## Layout

```
monitor_notify/       framework — never edited by an implementation
  core/
    interfaces/       abstract base classes
    browser/          shared Playwright session manager (commit 2)
    persistence/      Postgres + SQLite repositories (commit 2)
    polling/          polling engine, lease, pending-fetch (commit 2)
    notifications/    delivery pipeline (commit 3)
    discord_bot/      Discord client + core commands (commit 3)
    observability/    health, reports, log buffer (commit 2)
    subscriptions/    optional premium/Stripe module (commit 4)
implementations/      one folder per app; not shipped with the skeleton
  _template_watchlist/   reference watchlist-mode implementation
  _template_stream/      reference stream-mode implementation
services/             per-role Dockerfiles (commit 3)
docs/                 documentation (commit 4)
tools/                diagnostics (commit 2)
main.py               entry point
```

## Running this commit

Only structural. From a fresh checkout:

```bash
pip install -r requirements.txt
IMPLEMENTATION=stub python main.py
```

Prints the loaded role and implementation. Full runtime starts in commit 2.

## License

TBD.
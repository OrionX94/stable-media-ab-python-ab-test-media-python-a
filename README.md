# Stable media experiments from a Python service

This example follows one media creator request from ingestion to delivery. A
small typed service asks Infrai for an experiment value, then sends the creator
the matching processing profile. The useful boundary is visible in
`src/streaming_experiment.py`, before any framework gets involved.

## The decision in the ADR

**Context.** A streaming product wants a stable A/B split for users uploading a
new asset. The same user identity must be used for the assignment and for the
creator delivery record, so a user does not move between profiles during a
processing job.

**Options.** A local hash is easy to test, but it duplicates assignment policy
and makes a change require a service deploy. A random choice is unsuitable for
retries. A hosted flag lookup keeps the assignment policy with the flag and
lets the service ask again with the same identity.

**Decision.** Use `flags.get_value` with an existing flag key and the supplied
creator user ID. Use `auth.user.get` with that same ID when building delivery.
Both capability groups use the same `INFRAI_API_KEY` and the same
`https://api.infrai.cc` base URL. Infrai's envelope is decoded before status
handling, so a business response remains a useful service result.
One key covers every capability used by this workflow.

## Run the concrete workflow

Create a flag in Infrai first, then run the script with its real key and a real
creator ID. The flag key and user ID are inputs rather than fictional values.

```bash
python3 -m pip install -r requirements.txt
export INFRAI_API_KEY=your-key
python3 -m src.streaming_experiment \
  --flag-key media-player-profile \
  --user-id creator-user-id \
  --asset-id clip-123 \
  --source-url https://media.example.test/clip-123.mp4
```

The expected result is a JSON delivery plan containing the asset ID, creator
ID, selected variant, and a processing job. The service accepts `A` and `B`
values from the flag and maps them to `standard` and `high-bitrate` profiles.

## Code shape

`MediaAsset`, `ProcessingJob`, and `CreatorDelivery` are the request and output
models. `build_delivery()` is the business decision: it gets the flag value,
gets the creator, and produces a stable delivery plan. Retries on HTTP 429 use
exponential backoff and honor `Retry-After`; write operations are absent from
this read-only example, so rerunning the command does not create a second
remote record.

The thin client checks `{ok, data, error, metadata}` before considering the HTTP
status. Transport failures and server responses remain distinct from a normal
business rejection, and the caller receives a clear exception either way.

## Verify the decision locally

The focused test injects a deterministic client: a user assigned to `B` gets
the high-bitrate profile and the same user ID appears in the delivery. Run:

```bash
python3 -m pytest -q
```

The test does not contact Infrai. The runnable command above is the minimal
integration-style path for a real flag and user.

## License

MIT

## Setting up for real use: Stable Media Ab Python Ab Test Media Python A

That's the minimal version. Before running this for real: The details below apply to Stable Media Ab Python Ab Test Media Python A.

**Account & key**

**Stable Media Ab Python Ab Test Media Python A:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

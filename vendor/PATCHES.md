# Legacy TLS verifier backport

The app and the standalone latency harness patch the Rustls 0.22 dependency of
libSQL. Both locks resolve `rustls-webpki 0.102.9+security.emudhra.1` from
`rustls-webpki-legacy/`. Rustls 0.23 continues to use the upstream verifier.

The patch starts from the ISC-licensed 0.102.8 crate. Its original archive
checksum, fixture sources and the eight exact subject public key identifiers
from upstream 0.103.16 are recorded in
[`SECURITY-BACKPORT.json`](rustls-webpki-legacy/SECURITY-BACKPORT.json).
The license and copyright notices remain intact. Normalizing documentation
headings and trailing spaces in OpenSSL annotations leaves the encoded PEM
blocks unchanged.

The verifier checks both path nodes and trust anchors. It returns the existing
`UnknownIssuer` error for a distrusted key. All other issuer, signature,
hostname, expiry and revocation checks remain in place. Only regression tests
load the historical trust anchors.

Run the offline fixture checks after dependencies have been fetched.

```sh
cargo test --manifest-path vendor/rustls-webpki-legacy/Cargo.toml --locked --features ring --test security_distrust
```

## Maintenance

The backport covers the eMudhra distrust decision only. Track the remaining
legacy compatibility work against
[GHSA-xgp8-3hg3-c2mh](https://github.com/advisories/GHSA-xgp8-3hg3-c2mh),
[GHSA-965h-392x-2mh5](https://github.com/advisories/GHSA-965h-392x-2mh5),
[GHSA-82j2-j2ch-gfr8](https://github.com/advisories/GHSA-82j2-j2ch-gfr8) and
[GHSA-pwjx-qhcg-rvj4](https://github.com/advisories/GHSA-pwjx-qhcg-rvj4).

Retire the patch only after both graphs have moved off 0.102.x and the new
transport has passed the fixture checks. Remove both manifest patches, refresh
both locks and remove the Docker source copy together. Reverting to the old
verifier would remove the distrust checks. Keep affected traffic isolated if
rollback is unavoidable.

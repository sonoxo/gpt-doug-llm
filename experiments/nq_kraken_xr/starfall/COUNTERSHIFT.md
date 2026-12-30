# XUNIA Countershift

Independent defensive exercise inspired by a user-supplied graphic. No agency affiliation. No service discovery, network calls, authentication attempts, remediation or external deployment.

## Interactive drill

Run `bash experiments/nq_kraken_xr/starfall/kraken.sh 6600`. Select a settlement and year, then Countershift. Toggle the six controls and run the drill. The comparison follows your policy history for ten annual steps in two separate branches. All coefficients are illustrative. Unmet food is estimated using end-of-year population. The CSV exports the original timeline only.

## Local review for infrastructure you administer

Copy countershift.example.json into a private directory outside the repository. Name it inventory.json. Add one row per in-scope service with a unique ID. Do not include credentials, private keys, personal information or raw logs. Use a trusted inventory and a stable directory containing only approved release artifacts. Validate the completeness of your service list separately.

Run from the repository root.

```bash
bash experiments/nq_kraken_xr/starfall/kraken.sh countershift /path/to/inventory.json
```

Exit 0 means the supplied checks passed, 1 means a check needs review, and 2 means input or policy error. The empty example deliberately returns 1. Store the resulting JSON privately with your change record. This check reads the Black House policy and requires its default external-dispatch restriction and human approval clause. Use an independently reviewed checkout.

- Telemetry requires a timezone-aware ISO 8601 observation no more than 300 seconds old and measured alert latency from 0 through 60 seconds.
- Machine identity requires an owner label, scoped permissions and a future expiry.
- Software requires provenance review and a matching local file up to 256 MiB under the inventory directory. Use a lowercase SHA-256 value from a separate trusted release channel. Reject unexpected changes and investigate before rollout.
- Automation requires human approval and external dispatch disabled.
- Access requires administrator MFA, least privilege and review within 90 days.
- Continuity requires a validated restore within 90 days and recovery within your positive target in minutes.

These are project defaults. Only the artifact digest, input consistency, dates and policy conditions are locally checked. Other evidence is operator supplied. A pass neither establishes actual system security nor authorizes a change. Backups should be restored in isolation and checked before recording success.

Tests from this directory use `python3 -m unittest test_countershift` and `node test_epoch.cjs`.

# Design choices

Walk-Forward Lab — implementation rationale and tradeoffs.

| Choice | Why it fits this project | Cost or boundary |
| --- | --- | --- |
| Training-only scaling and delayed decisions | Keep future features and incomplete labels out of allocation decisions. | Historical data is current-vintage, not point-in-time constituent data. |
| Sealed development selection and local ledger | Connect protocol, implementation and dataset identities and disclose overlapping test attempts. | Editable hashes/ledger are audit aids, not tamper-proof access control. |
| Drift-aware fee accounting and paired intervals | Measure the cost and uncertainty of the same frozen allocations. | A positive historical return difference does not establish a live trading edge. |

## Evidence and scope

Official-source historical study with an uncertain, cost-sensitive model advantage. Research baskets are not directly investable; the published study does not establish a reliable edge.

Ownership: **Original implementation**. Attribution and source notices remain in the [README](../README.md).

See [architecture](ARCHITECTURE.md) and [portfolio notes](PORTFOLIO.md) for implementation details and existing evidence. This documentation update does not add a new benchmark or training run.

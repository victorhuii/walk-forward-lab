# Walk-Forward Lab

**Repository:** https://github.com/victorhuii/walk-forward-lab  
**Role:** Original research infrastructure, statistical validation, and portfolio accounting.  
**Stack:** Python, NumPy, SQLite, GitHub Actions. No paid services.

## Website summary

A protocol-first quantitative research lab that evaluates industry allocation models with causal features, sealed development selection, drift-aware transaction costs, and dependence-aware uncertainty estimates. The project publishes the full methodology and an honest result: the model's historical advantage is statistically uncertain and sensitive to trading costs.

![Historical NAV and cost sensitivity](assets/evaluation.png)

The picture is a measured historical research result, not a product mockup. [SVG for your website](assets/evaluation.svg).

## What I built

- A strict official-source ingestion pipeline with archive and normalized-panel SHA-256 identities, explicit units, missing-data rejection, and exact date alignment.
- Nine rolling ridge candidates, monthly fits with training-only scaling, delayed execution, and a frozen development selection artifact linked to code/data/protocol identities.
- Self-financing, long-only portfolio accounting with post-return weight drift and a fee-adjusted target fixed point; validated against independently implemented share accounting.
- Paired stationary-bootstrap and Newey–West intervals, a finite-grid joint development diagnostic, and a local SQLite record of overlapping historical evaluations.
- Eighteen automated tests covering causal invariance, mathematical references, malformed data, lineage rejection, and complete synthetic CLI workflow behavior.

## Measured result

The official source panel has 6,539 aligned observations from January 2000 through December 2025. Nine models were selected using 2014–2018 development data. The final historical slice contains 1,757 observations from January 2019 through December 2025.

At the protocol's 5 bps one-way cost, ridge returned 16.47% annualized versus equal weight's 15.26%, with excess Sharpe 0.646 versus 0.687. Ridge's annualized one-way turnover was 37.91 versus 0.91. Its annualized arithmetic mean advantage was 1.92 percentage points, with a paired-bootstrap 95% interval of −5.30 to +9.61 points. At 10 bps cost, ridge underperformed equal weight. No statistically established trading edge is claimed.

The first recorded empirical historical evaluation had zero prior overlapping attempts in the local ledger. This is a disclosure about this checkout's record, not proof that a historical dataset is unseen or that records cannot be changed.

## Resume bullets

- Built a causal walk-forward research pipeline over 6,539 daily observations and nine predeclared ridge models, with code/data/protocol lineage and training-only preprocessing.
- Implemented drift-aware portfolio accounting and transaction-cost fixed points, verified against an independent share ledger; quantified cost sensitivity and dependent-return uncertainty across 1,757 historical test observations.

Use these as project implementation claims, not claims of professional trading performance. No real capital was traded.

## Demo

```sh
python -m walklab demo --output runtime/demo
python -m walklab fetch
python -m walklab development
python -m walklab holdout
```

The first command is synthetic and works offline after installing NumPy. The remaining commands use official historical research data. Re-running the final stage records another overlapping historical evaluation. Raw provider data stays local.

## Interview discussion

Explain why features known after close d cannot trade the same close; how future labels are excluded from monthly fits; why daily weight drift matters; why turnover is a one-way traded-dollar convention; why a positive compound return difference does not establish significance; and why current-vintage industry portfolios do not establish live investability.

See [full results](RESULTS.md), [protocol](../PROTOCOL.md), and [aggregate machine-readable evidence](evaluation.json).

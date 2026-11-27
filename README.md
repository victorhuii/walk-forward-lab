# Walk-Forward Lab

<!-- project-navigation:start -->
[Architecture](docs/ARCHITECTURE.md) · [Design choices](docs/DECISIONS.md) · [Portfolio](docs/PORTFOLIO.md) · [Demo and deployment](docs/DEPLOYMENT.md) · [Recorded demo](https://walk-forward-lab.pages.dev)
<!-- project-navigation:end -->

A small research system for testing an industry allocation model without silently tuning on the final evaluation period. It emphasizes causal features, reproducible selection, trading-cost accounting, and uncertainty rather than a dashboard.

The protocol was committed before evaluating the model on the downloaded historical dataset. A local experiment ledger discloses overlapping test attempts; hashes connect the selected model to its development report, source data, protocol, and implementation. These are audit aids, not tamper-proof controls.

## Run

Python 3.12+ and NumPy are the only runtime requirements. No API key, paid service, or brokerage account is needed.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m walklab demo --output runtime/demo
```

The demo uses explicitly fictional correlated returns. For the official dataset:

```sh
python -m walklab fetch
python -m walklab development
python -m walklab holdout
python scripts/report.py
```

Run the stages in order. Development seals the selected parameters; holdout rejects a changed model implementation, protocol, source panel, or development report. Repeating holdout increases the local overlapping-test count. The ledger cannot detect evaluation performed elsewhere or after deletion.

## Method

Nine predeclared rolling ridge models predict ten industry portfolios. Features available after close on day d can first affect the return ending d+2. Monthly refits use only completed labels and training-window scaling. Allocations rebalance every five observations. Baselines are equal weight and capped inverse volatility.

The ledger charges one-way costs on traded dollars after accounting for portfolio drift, and solves for the fee-adjusted target portfolio. Paired stationary bootstrap and Newey–West intervals describe the historical return difference. A joint development diagnostic preserves dependence among candidate strategies.

See [frozen protocol](PROTOCOL.md), [scope](PROJECT_SCOPE.md), and [portfolio notes](docs/PORTFOLIO.md). Full daily source archives and local audit artifacts stay under ignored `runtime/`.

## Measured historical result

At 5 bps cost, the selected ridge model returned 16.47% annualized versus equal weight’s 15.26%, but had lower excess Sharpe and much higher turnover. The paired-bootstrap interval for its arithmetic mean advantage includes zero; at 10 bps cost it underperformed. No reliable trading edge is established. [Full results and limitations](docs/RESULTS.md).

![Historical NAV and cost sensitivity](docs/assets/evaluation.png)

## Data and limits

Data comes from the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html): value-weighted [ten industry portfolios](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_10_ind_port.html) and daily risk-free rates. The provider rebuilds historical data and can revise it. This is current-vintage research data, with no point-in-time constituents, and the industry baskets are not directly investable instruments. Copyright remains with the data provider; downloads are not redistributed here.

The historical final slice is not a prospective trading trial. Costs are assumptions, uncertainty estimates depend on historical stability, and this project provides no evidence of live execution or guaranteed profitability.

## References

- [White (2000), A Reality Check for Data Snooping](https://users.ssc.wisc.edu/~behansen/718/White2000.pdf): motivation for a joint, centered bootstrap diagnostic; this implementation makes a narrower finite-grid diagnostic claim.
- [Novy-Marx (2015), Backtesting Strategies Based on Multiple Signals](https://www.nber.org/papers/w21329): why selection and multiple signals require explicit controls.

Original implementation, MIT licensed. Upstream papers and data are credited, not claimed as original work.

# Frozen research plan: industry allocation v1

Recorded before the first empirical model run. This is a historical research exercise; the test period is a locked slice, not a genuinely prospective trading trial. No performance target or minimum favorable result is required.

## Data

Use the Kenneth French Data Library's **value-weighted 10 Industry Portfolios daily return table** and daily risk-free return from the Fama/French 3 Factors file. Restrict input to 2000–2025; retain download times, archive/content hashes, source metadata, selected dates, missing-value checks and exact configuration. Raw copyrighted downloads remain local. These are current-vintage reconstructed research portfolios with revision and implementability limits, not point-in-time constituent data.

## Timing and accounting

Features observed after close d first affect the return ending at d+2. Orders are assumed executed at close d+1, giving one complete observation interval of lead time. Labels for a training feature row i end at i+2 and must be known by the decision date. Monthly refits use only completed past labels and training-window standardization.

Rebalance every five observed trading dates, to a fully invested long-only allocation. Market returns first drift existing weights; close-time rebalancing then funds one-way proportional costs from the portfolio. The target is defined on post-cost equity; solve the cost/target fixed point. Initial entry cost is included. Terminal holdings are marked at the final close, with no liquidation cost charged; this is an ongoing-allocation convention, not a realized cash-out claim. Compare strategies under identical timing and cost conventions. No leverage, shorting, borrowing or live execution.

## Models and selection

Features: own returns over 1/5/20/60 observations, 20-observation volatility, relative 20-observation industry momentum, and industry indicators. Pooled ridge models use training windows 252/504/1008 observations and alpha 0.1/1/10: nine predeclared candidates. Predict relative attractiveness and allocate equal weights to the top three industries, breaking ties by stable industry name.

Evaluate candidates on January 6, 2014 through December 31, 2018. Select the highest mean daily net-return difference from a five-observation-rebalanced equal-weight benchmark at the fixed primary cost of 5 bps per one-way dollar traded. Use deterministic parameter order to break exact ties.

Seal the selected configuration with protocol, data and code identities. Only that selected model and two prespecified baselines (equal weight and inverse volatility) enter the final slice January 7, 2019 through December 31, 2025. The gap ensures the initial decision date follows development completion. Later refits can use already realized earlier holdout labels, exactly as a sequential walk-forward process would; future labels remain unavailable.

## Uncertainty and robustness

Report daily excess-return Sharpe with the supplied RF and 252-day annualization, geometric annualized return, drawdown, turnover, costs, prediction error, and dates/observation counts. Report paired stationary-bootstrap uncertainty for the chosen model's mean net-return difference from equal weight, with expected block length 20 and 499 resamples. Preserve cross-strategy dependence by resampling common date indices.

On development results, compute a centered joint bootstrap maximum-mean diagnostic over all nine candidate-vs-benchmark series, inspired by White's data-snooping reality check. State its assumptions and finite-search scope. It is not an independent prospective validation or proof of skill. Report Newey–West uncertainty as a separate comparison.

After sealing selection, evaluate the same frozen target sequences at 1/5/10 bps. Do not select a winner from these cost scenarios or additional holdout variants. Record repeat holdout runs as repeats rather than fresh evidence. Persist negative and inconclusive results.

## Acceptance

Causal mutation tests, an independent scalar accounting check, bootstrap/matrix reference tests, artifact mismatch rejection, empirical data provenance, and a reproducible final report are required. No frontend is required. Publish the protocol before empirical results and keep changes/version history explicit.

Primary sources: [French data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), [industry construction](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_10_ind_port.html), [White (2000)](https://users.ssc.wisc.edu/~behansen/718/White2000.pdf).

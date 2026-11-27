# Historical evaluation

Frozen development selection followed by a historical test slice. These are revised research portfolios, not executable stocks or ETFs.

Selected training window: 252 observations; ridge penalty: 0.1.

| Model | Annualized return | Excess Sharpe | Maximum drawdown | Annual turnover |
| --- | ---: | ---: | ---: | ---: |
| ridge | 16.47% | 0.646 | 36.81% | 37.91 |
| equal_weight | 15.26% | 0.687 | 36.75% | 0.91 |
| inverse_vol | 13.60% | 0.643 | 34.89% | 4.30 |

## Uncertainty

Paired bootstrap and Newey–West diagnostics below concern the annualized arithmetic mean daily difference from equal weight; this is not a difference in compound annual growth rates.

```json
{
  "paired_bootstrap": {
    "method": "paired stationary-bootstrap percentile interval",
    "expected_block": 20,
    "draws": 499,
    "seed": 42,
    "observations": 1757,
    "annualized_arithmetic_difference": 0.01921213738160521,
    "confidence": 0.95,
    "annualized_interval": [
      -0.0529792908703383,
      0.0961392382214195
    ],
    "assumption": "Approximate weak stationarity/dependence; historical conditional uncertainty, not future-return bounds."
  },
  "newey_west": {
    "method": "Newey-West Bartlett HAC normal interval",
    "lags": 20,
    "observations": 1757,
    "standard_error_daily": 0.00015997950942531132,
    "annualized_arithmetic_difference": 0.01921213738160521,
    "confidence": 0.95,
    "annualized_interval": [
      -0.05980348995636985,
      0.09822776471958028
    ],
    "assumption": "Asymptotic normal mean inference under weak dependence; no guarantee under regime shifts."
  }
}
```

## Development search diagnostic

The centered joint bootstrap preserves the dependence among the predeclared candidates. It covers this grid only; it does not account for all prior research choices.

```json
{
  "method": "centered stationary-bootstrap maximum-mean diagnostic",
  "candidates": 9,
  "observations": 1256,
  "observed_statistic": 0.0,
  "p_value": 1.0,
  "draws": 499,
  "expected_block": 20,
  "seed": 42,
  "scope": "Only the predeclared candidate family and benchmark; inspired by White (2000), not a claim of full formal implementation or universal data-snooping correction.",
  "assumption": "Common-date resampling preserves cross-candidate dependence. Weak stationarity and model-estimation conditions may fail; prospective performance remains unknown."
}
```

## Cost sensitivity

| One-way cost | Ridge annualized return | Equal weight | Inverse volatility |
| --- | ---: | ---: | ---: |
| 1.0 bps | 18.25% | 15.31% | 13.79% |
| 5.0 bps | 16.47% | 15.26% | 13.60% |
| 10.0 bps | 14.28% | 15.21% | 13.35% |

## Reproducibility

Prior overlapping local historical test attempts: 0.

```json
{
  "identity": {
    "protocol_sha256": "b50ed9ac49386d1f613e7b54bbd3c3a56f48eefbc397d32ff9a5dfb7239a4e88",
    "data_sha256": "32b03de0634170e12c049086b4e6e47d3ae703a348ec6e5e44431ebaafd405ec",
    "code_sha256": "77f58970363726a3e7d21bd2995c8d214b6867819545b7949e9ff9c9197b0dfd",
    "source_kind": "kenneth_french_current_vintage"
  },
  "environment": {
    "python": "3.14.2",
    "numpy": "2.5.5",
    "platform": "macOS-15.7.3-arm64-arm-64bit-Mach-O",
    "architecture": "arm64"
  },
  "selection_seal_sha256": "8aab8229485839cb8a9254179f9939cbaa86d7bb622599b9af3563f29d4cab1d"
}
```

## Limits

- Historical locked test slice, not a genuinely prospective trial.
- Previously realized test labels can enter later monthly refits; future labels cannot.
- Daily research portfolios and composite cost assumptions do not establish investability or live profitability.
- Current-vintage provider data can be revised; there is no point-in-time source archive.
- Bootstrap/HAC intervals are historical conditional diagnostics; structural change can invalidate their assumptions.
- The local repeat ledger is editable/resettable and is not a cryptographic test-access control.
- Terminal holdings remain marked at the last close without an exit/liquidation charge.

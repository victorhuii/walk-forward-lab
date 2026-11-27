# Walk-Forward Lab

An original research-methodology project. Favor financial timing correctness, reproducibility and uncertainty over UI or favorable results.

- Read PROTOCOL.md and protocol.json before changing experiments. Never tune on the final test slice.
- Features at close d may first affect a close-to-close return at d+2. Training labels must have ended by the decision date.
- Refit only from past completed labels; fit standardization on the training window only.
- Trade costs use drifted holdings and a post-cost target fixed point. Publish full turnover/cost conventions.
- Current-vintage French research portfolios are not point-in-time stock data or directly investable instruments. Preserve source/copyright attribution; raw downloads stay ignored.
- No invented market results, paid APIs, AI calls, trading credentials, or execution.
- Test causal counterexamples, accounting identities, reference math, input failures and artifact lineage. Keep synthetic and empirical runs distinct.
- Use simple lowercase feature commits and push every completed milestone. UI is optional; CLI and reports are primary.

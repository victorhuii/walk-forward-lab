# Architecture

Causal industry-allocation research with frozen selection, drift-aware costs, and dependence-aware historical uncertainty.

## Data flow

```mermaid
flowchart TD
    n0["Cached official-source archives"]
    n1["Strict aligned return panel"]
    n2["Causal features and monthly past-only fits"]
    n3["Development selection artifact"]
    n4["Historical test and repeat ledger"]
    n5["Aggregate results and uncertainty"]
    n0 --> n1
    n1 --> n2
    n2 --> n3
    n3 --> n4
    n4 --> n5
```

## Source map

- [walklab/data.py](../walklab/data.py)
- [walklab/features.py](../walklab/features.py)
- [walklab/model.py](../walklab/model.py)
- [walklab/protocol.py](../walklab/protocol.py)
- [walklab/research.py](../walklab/research.py)
- [walklab/portfolio.py](../walklab/portfolio.py)
- [walklab/statistics.py](../walklab/statistics.py)

## Evidence and boundaries

Official-source historical study with an uncertain, cost-sensitive model advantage. Research baskets are not directly investable; the published study does not establish a reliable edge.

See [setup and recorded results](../README.md), [design choices](DECISIONS.md), and [portfolio notes](PORTFOLIO.md).

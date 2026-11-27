"""Publish aggregate evidence, never the provider's raw daily return series."""
import argparse
import json
from pathlib import Path


def render(development, holdout):
    rows=['# Historical evaluation', '', 'Frozen development selection followed by a historical test slice. These are revised research portfolios, not executable stocks or ETFs.', '', f"Selected training window: {holdout['selected_parameters']['window']} observations; ridge penalty: {holdout['selected_parameters']['alpha']}.", '', '| Model | Annualized return | Excess Sharpe | Maximum drawdown | Annual turnover |', '| --- | ---: | ---: | ---: | ---: |']
    for name, m in holdout['models'].items():
        rows.append(f"| {name} | {m['annualized_geometric_return']:.2%} | {m['sharpe']:.3f} | {m['max_drawdown']:.2%} | {m['annualized_one_way_turnover']:.2f} |")
    rows.extend(['', '## Uncertainty', '', 'Paired bootstrap and Newey–West diagnostics below concern the annualized arithmetic mean daily difference from equal weight; this is not a difference in compound annual growth rates.', '', '```json', json.dumps(holdout['uncertainty'], indent=2), '```', '', '## Development search diagnostic', '', 'The centered joint bootstrap preserves the dependence among the predeclared candidates. It covers this grid only; it does not account for all prior research choices.', '', '```json', json.dumps(development['joint_diagnostic'], indent=2), '```', '', '## Cost sensitivity', '', '| One-way cost | Ridge annualized return | Equal weight | Inverse volatility |', '| --- | ---: | ---: | ---: |'])
    for row in holdout['cost_sensitivity']:
        rows.append('| '+str(row['cost_bps'])+' bps | '+' | '.join(f"{row['models'][k]['annualized_geometric_return']:.2%}" for k in ('ridge','equal_weight','inverse_vol'))+' |')
    rows.extend(['', '## Reproducibility', '', f"Prior overlapping local historical test attempts: {holdout['prior_local_overlapping_holdout_attempts']}.", '', '```json', json.dumps(dict(identity=holdout['identity'],environment=holdout['environment'],selection_seal_sha256=holdout['selection_seal_sha256']),indent=2), '```', '', '## Limits', ''])
    rows.extend('- '+item for item in holdout['limitations'])
    return '\n'.join(rows)+'\n'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,default=Path('runtime/study'));parser.add_argument('--output',type=Path,default=Path('docs'));args=parser.parse_args()
    dev=json.loads((args.input/'development.json').read_text());test=json.loads((args.input/'holdout.json').read_text())
    args.output.mkdir(exist_ok=True,parents=True)
    (args.output/'RESULTS.md').write_text(render(dev,test))
    # All report fields are aggregate metrics, provenance or monthly chart points.
    (args.output/'evaluation.json').write_text(json.dumps(dict(development=dev,holdout=test),indent=2)+'\n')
    print(args.output/'RESULTS.md')
if __name__=='__main__':main()

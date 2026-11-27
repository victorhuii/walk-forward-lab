"""Optional documentation figure: pip install matplotlib (not a runtime dependency)."""
import json
from datetime import date
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parents[1]
report=json.loads((root/'docs/evaluation.json').read_text())['holdout']
points=report['month_end_nav'];fig,axes=plt.subplots(1,2,figsize=(12,4.6),layout='constrained')
colors={'ridge':'#156b65','equal_weight':'#315d99','inverse_vol':'#99682d'}
for name in colors:
    axes[0].plot([date.fromisoformat(p['date']) for p in points],[p['equity'][name] for p in points],label=name.replace('_',' '),color=colors[name],linewidth=1.7)
    axes[1].plot([r['cost_bps'] for r in report['cost_sensitivity']],[100*r['models'][name]['annualized_geometric_return'] for r in report['cost_sensitivity']],marker='o',color=colors[name],linewidth=1.7)
axes[0].set(title='Historical test · month-end NAV',ylabel='Growth of initial NAV = 1');axes[0].legend(frameon=False)
axes[1].set(title='Same allocations · different cost assumptions',xlabel='One-way trading cost (bps)',ylabel='Annualized geometric return (%)')
for ax in axes:
    ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2)
fig.suptitle('Walk-Forward Lab · 2019–2025',fontsize=16)
fig.supxlabel('Current-vintage research portfolios · not directly investable · historical evidence only',fontsize=9)
out=root/'docs/assets';out.mkdir(exist_ok=True,parents=True);fig.savefig(out/'evaluation.png',dpi=160);fig.savefig(out/'evaluation.svg');print(out/'evaluation.png')

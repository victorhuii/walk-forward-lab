"""Every feature at row d depends only on returns through d."""
from dataclasses import dataclass
import numpy as np

WARMUP=59
BASE_NAMES=('return_1','return_5','return_20','return_60','volatility_20','relative_return_20')

@dataclass(frozen=True)
class Features:
    values:np.ndarray
    names:tuple


def build(panel):
    r=panel.returns;n,m=r.shape
    values=np.full((n,m,6+m),np.nan)
    logs=np.vstack([np.zeros(m),np.cumsum(np.log1p(r),axis=0)])
    sums=np.vstack([np.zeros(m),np.cumsum(r,axis=0)])
    squares=np.vstack([np.zeros(m),np.cumsum(r*r,axis=0)])
    for d in range(WARMUP,n):
        for column,window in enumerate((1,5,20,60)):
            values[d,:,column]=np.expm1(logs[d+1]-logs[d+1-window])
        total=sums[d+1]-sums[d-19];total_sq=squares[d+1]-squares[d-19]
        values[d,:,4]=np.sqrt(np.maximum(0,(total_sq-total*total/20)/19))
        values[d,:,5]=values[d,:,2]-values[d,:,2].mean()
        values[d,:,6:]=np.eye(m)
    if not np.isfinite(values[WARMUP:]).all():raise ValueError('Feature calculation produced nonfinite values')
    values.flags.writeable=False
    return Features(values,BASE_NAMES+tuple('industry_'+name for name in panel.names))

"""Pooled ridge regression with training-only scaling and completed-label windows."""
from dataclasses import dataclass
import numpy as np
from walklab.features import WARMUP

@dataclass(frozen=True)
class RidgeFit:
    mean:np.ndarray
    scale:np.ndarray
    beta:np.ndarray
    intercept:float
    def predict(self,x):return ((x-self.mean)/self.scale)@self.beta+self.intercept


def fit_ridge(x,y,alpha):
    x=np.asarray(x,float);y=np.asarray(y,float)
    if x.ndim!=2 or y.shape!=(len(x),) or len(x)<2 or not np.isfinite(x).all() or not np.isfinite(y).all() or not np.isfinite(alpha) or alpha<=0:raise ValueError('Invalid ridge training inputs')
    mean=x.mean(axis=0);scale=x.std(axis=0);scale=np.where(scale>1e-12,scale,1.)
    z=(x-mean)/scale;intercept=float(y.mean())
    beta=np.linalg.solve(z.T@z+float(alpha)*np.eye(x.shape[1]),z.T@(y-intercept))
    if not np.isfinite(beta).all():raise ValueError('Ridge solution is nonfinite')
    return RidgeFit(mean,scale,beta,intercept)


class Predictor:
    def __init__(self,panel,features,window,alpha):
        self.panel=panel;self.features=features;self.window=window;self.alpha=alpha
        self.model=None;self.month=None;self.last_decision=-1;self.trace=[]
    def predict(self,decision):
        if type(decision) is not int or decision<self.last_decision or not WARMUP<=decision<len(self.panel.dates):raise ValueError('Predictions require chronological in-range decision indices')
        self.last_decision=decision;month=self.panel.dates[decision][:7]
        if self.model is None or month!=self.month:
            # Feature i is trained on return i+2; all included outcomes ended by d.
            first=decision-2-self.window+1
            if first<WARMUP:raise ValueError('Insufficient completed-label training history')
            indices=np.arange(first,decision-1);m=len(self.panel.names)
            x=self.features.values[indices].reshape(self.window*m,-1)
            y=self.panel.returns[indices+2].reshape(-1)
            self.model=fit_ridge(x,y,self.alpha);self.month=month
            self.trace.append(dict(decision=self.panel.dates[decision],feature_start=self.panel.dates[first],feature_end=self.panel.dates[decision-2],last_label=self.panel.dates[decision],training_days=self.window,training_examples=len(y),feature_means=self.model.mean.tolist(),feature_scales=self.model.scale.tolist()))
        prediction=self.model.predict(self.features.values[decision])
        if not np.isfinite(prediction).all():raise ValueError('Prediction is nonfinite')
        return prediction


def top_weights(scores,names,k):
    if not 1<=k<=len(names) or np.asarray(scores).shape!=(len(names),) or not np.isfinite(scores).all():raise ValueError('Invalid allocation scores')
    order=sorted(range(len(names)),key=lambda i:(-float(scores[i]),names[i]))
    weights=np.zeros(len(names));weights[order[:k]]=1/k;return weights


def capped_inverse_vol(volatility,cap):
    vol=np.asarray(volatility,float)
    if vol.ndim!=1 or not np.isfinite(vol).all() or (vol<0).any() or cap<=0 or len(vol)*cap<1-1e-12:raise ValueError('Invalid volatility/cap inputs')
    raw=1/np.maximum(vol,1e-6);weights=np.zeros(len(raw));free=np.ones(len(raw),bool);remaining=1.
    while free.any():
        indices=np.flatnonzero(free);proposed=raw[free]/raw[free].sum()*remaining;hits=proposed>cap+1e-12
        if not hits.any():weights[indices]=proposed;break
        capped=indices[hits];weights[capped]=cap;free[capped]=False;remaining-=cap*len(capped)
    return weights

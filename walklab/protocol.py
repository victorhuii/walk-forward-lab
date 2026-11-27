"""Strict, hashable experiment settings; final dates are selected before results."""
from dataclasses import dataclass,asdict
from datetime import date
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(value):return hashlib.sha256(value).hexdigest()
def strict_json(text):
    def pairs(values):
        out={}
        for k,v in values:
            if k in out:raise ValueError('Duplicate JSON field: '+k)
            out[k]=v
        return out
    return json.loads(text,object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(ValueError('Nonfinite JSON value')))

@dataclass(frozen=True)
class Protocol:
    version:int
    name:str
    source_start:str
    source_end:str
    development_start:str
    development_end:str
    holdout_start:str
    holdout_end:str
    decision_lag:int
    rebalance_every:int
    refit:str
    training_windows:tuple
    ridge_alphas:tuple
    top_k:int
    annualization:int
    primary_cost_bps:float
    sensitivity_cost_bps:tuple
    bootstrap_draws:int
    bootstrap_block:int
    seed:int

    @classmethod
    def load(cls,path=ROOT/'protocol.json'):
        return cls.parse(strict_json(Path(path).read_text()))
    @classmethod
    def parse(cls,value):
        if not isinstance(value,dict) or set(value)!=set(cls.__dataclass_fields__):raise ValueError('Protocol fields must match version 1 exactly')
        value=dict(value)
        for key in ('training_windows','ridge_alphas','sensitivity_cost_bps'):
            if not isinstance(value[key],(list,tuple)):raise ValueError(key+' must be a list')
            value[key]=tuple(value[key])
        result=cls(**value);result.check();return result
    def check(self):
        if type(self.version) is not int or self.version!=1 or not isinstance(self.name,str) or not 1<=len(self.name)<=80:raise ValueError('Unsupported protocol identity')
        for key in ('source_start','source_end','development_start','development_end','holdout_start','holdout_end'):
            value=getattr(self,key)
            if not isinstance(value,str) or date.fromisoformat(value).isoformat()!=value:raise ValueError('Dates must use ISO format')
        if not self.source_start<self.development_start<=self.development_end<self.holdout_start<=self.holdout_end<=self.source_end:raise ValueError('Source/development/holdout intervals are inconsistent')
        for key,lo,hi in [('decision_lag',2,2),('rebalance_every',1,20),('top_k',1,10),('annualization',252,252),('bootstrap_draws',99,1999),('bootstrap_block',1,100),('seed',0,1000000)]:
            v=getattr(self,key)
            if type(v) is not int or not lo<=v<=hi:raise ValueError('Invalid '+key)
        if self.refit!='monthly':raise ValueError('Only monthly as-of refits are supported')
        if not self.training_windows or any(type(v) is not int or not 20<=v<=2520 for v in self.training_windows) or len(set(self.training_windows))!=len(self.training_windows):raise ValueError('Invalid training windows')
        for values in (self.ridge_alphas,self.sensitivity_cost_bps,(self.primary_cost_bps,)):
            if not values or any(type(v) not in (int,float) or not math.isfinite(v) for v in values):raise ValueError('Numeric settings must be finite')
        if any(not 0<v<=1000 for v in self.ridge_alphas) or len(set(self.ridge_alphas))!=len(self.ridge_alphas):raise ValueError('Invalid ridge penalties')
        if any(not 0<=v<=100 for v in (*self.sensitivity_cost_bps,self.primary_cost_bps)):raise ValueError('Costs must be 0–100 bps')
        if len(self.training_windows)*len(self.ridge_alphas)>12:raise ValueError('At most 12 predeclared candidates')
        if self.primary_cost_bps not in self.sensitivity_cost_bps:raise ValueError('Sensitivity grid must contain the primary cost')
    def data(self):return asdict(self)
    def fingerprint(self):return sha(canonical(self.data()).encode())
    def candidates(self):return [dict(window=w,alpha=float(a)) for w in self.training_windows for a in self.ridge_alphas]

def code_fingerprint():
    content=b''
    for p in sorted((ROOT/'walklab').glob('*.py')):content+=p.name.encode()+b'\0'+p.read_bytes()+b'\0'
    return sha(content)

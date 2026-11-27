"""Development selection, artifact lineage, and one frozen-model test study."""
from datetime import datetime,timezone
import csv
import io
import json
import platform
from pathlib import Path
import sqlite3
from uuid import uuid4
import numpy as np

from walklab.features import build
from walklab.portfolio import schedule,backtest,metrics
from walklab.protocol import canonical,sha,code_fingerprint,strict_json
from walklab.statistics import paired_interval,newey_west,joint_max_diagnostic


def now():return datetime.now(timezone.utc).isoformat()
def environment():return dict(python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),architecture=platform.machine())
def atomic_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    pending=path.with_name(path.name+'.pending');pending.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');pending.replace(path)

def identity(panel,protocol):
    return dict(protocol_sha256=protocol.fingerprint(),data_sha256=panel.fingerprint(),code_sha256=code_fingerprint(),source_kind=panel.provenance.get('source','unknown'))

def intervals(panel,protocol):
    dstart,dend=panel.interval(protocol.development_start,protocol.development_end)
    hstart,hend=panel.interval(protocol.holdout_start,protocol.holdout_end)
    if dend-dstart<99 or hend-hstart<99:raise ValueError('Development and final slices each need at least 100 observations')
    if hstart-2<=dend:raise ValueError('Holdout decision embargo is too short for completed development selection')
    if panel.dates[0]<protocol.source_start or panel.dates[-1]>protocol.source_end:raise ValueError('Panel dates must be restricted to protocol source bounds')
    return dstart,dend,hstart,hend


def run_strategy(panel,features,protocol,start,end,kind,parameters=None,cost=None,allocations=None):
    allocations=allocations or schedule(panel,features,protocol,start,end,kind,parameters)
    result=backtest(panel,start,end,allocations,protocol.primary_cost_bps if cost is None else cost)
    # Scoring is separate from allocation generation; future targets never enter a fit.
    errors=[]
    for row in allocations['records']:
        if row.get('prediction') is not None:errors.extend((np.asarray(row['prediction'])-panel.returns[row['execution']+1]).tolist())
    result.update(prediction_rmse=float(np.sqrt(np.mean(np.square(errors)))) if errors else None,forecast_cells=len(errors))
    return result,allocations


def development(panel,protocol,output,progress=None):
    output=Path(output);start,end,_,_=intervals(panel,protocol);features=build(panel)
    benchmark,_=run_strategy(panel,features,protocol,start,end,'equal_weight');rf=panel.rf[start:end+1]
    trials=[];differences=[];targets={}
    for index,parameters in enumerate(protocol.candidates()):
        if progress:progress(f'development candidate {index+1}/{len(protocol.candidates())}: {parameters}')
        result,allocations=run_strategy(panel,features,protocol,start,end,'ridge',parameters)
        difference=result['net']-benchmark['net'];differences.append(difference)
        trials.append(dict(index=index,parameters=parameters,mean_daily_difference=float(difference.mean()),metrics=metrics(result,rf,protocol.annualization)))
        targets[str(index)]=allocations
    selected_index=max(range(len(trials)),key=lambda i:trials[i]['mean_daily_difference'])
    diagnostic=joint_max_diagnostic(np.column_stack(differences),protocol.bootstrap_draws,protocol.bootstrap_block,protocol.seed)
    ids=identity(panel,protocol)
    report=dict(schema_version=1,stage='development',created_at=now(),environment=environment(),identity=ids,protocol=protocol.data(),provenance=panel.provenance,observation_count=len(panel.dates),development_dates=[panel.dates[start],panel.dates[end]],benchmark=metrics(benchmark,rf,protocol.annualization),trials=trials,selected_index=selected_index,selection_rule='maximum mean daily primary-cost net-return difference from equal weight; first candidate breaks ties',joint_diagnostic=diagnostic,limitations=['Selection is confined to the predeclared grid; no global search correction is claimed.','Current-vintage revised research portfolios are not point-in-time constituent data or directly investable instruments.','Terminal holdings are marked to the final close; no liquidation cost is charged.'])
    atomic_json(output/'development.json',report);raw=(output/'development.json').read_bytes()
    selection=dict(schema_version=1,identity=ids,development_sha256=sha(raw),selected_index=selected_index,parameters=trials[selected_index]['parameters'])
    selection['seal_sha256']=sha(canonical(selection).encode());atomic_json(output/'selection.json',selection)
    # Full local audit evidence stays ignored; public reports use aggregate/downsampled results.
    atomic_json(output/'development-targets.json',targets)
    matrix=np.column_stack(differences);stream=io.StringIO();writer=csv.writer(stream);writer.writerow(['date',*[f'candidate_{i}_minus_equal_weight' for i in range(len(trials))]])
    for d,row in zip(panel.dates[start:end+1],matrix):writer.writerow([d,*[format(x,'.17g') for x in row]])
    (output/'development-differences.csv').write_text(stream.getvalue())
    return report,selection


def load_selection(path,panel,protocol):
    path=Path(path);payload=strict_json(path.read_text())
    expected={'schema_version','identity','development_sha256','selected_index','parameters','seal_sha256'}
    if not isinstance(payload,dict) or set(payload)!=expected or payload['schema_version']!=1:raise ValueError('Invalid selection artifact fields')
    candidate={k:v for k,v in payload.items() if k!='seal_sha256'}
    if sha(canonical(candidate).encode())!=payload['seal_sha256']:raise ValueError('Selection seal changed')
    if payload['identity']!=identity(panel,protocol):raise ValueError('Selection protocol, data, source, or code identity does not match')
    raw=path.with_name('development.json').read_bytes()
    if sha(raw)!=payload['development_sha256']:raise ValueError('Development report identity changed')
    report=strict_json(raw.decode());parameters=protocol.candidates();trials=report.get('trials')
    if not isinstance(trials,list) or len(trials)!=len(parameters) or report.get('identity')!=payload['identity']:raise ValueError('Development artifact is incompatible')
    for index,(trial,parameter) in enumerate(zip(trials,parameters)):
        score=trial.get('mean_daily_difference')
        if trial.get('parameters')!=parameter or trial.get('index')!=index or type(score) not in (int,float) or not np.isfinite(score):raise ValueError('Development candidate table changed')
    best=max(range(len(trials)),key=lambda i:trials[i]['mean_daily_difference'])
    if payload['selected_index']!=best or payload['parameters']!=parameters[best]:raise ValueError('Selection is not the declared development winner')
    return payload


class Ledger:
    """Local repeated-test disclosure; never a cryptographic access-control claim."""
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(exist_ok=True,parents=True)
        with sqlite3.connect(self.path) as db:db.execute('CREATE TABLE IF NOT EXISTS evaluations(id TEXT PRIMARY KEY,source TEXT,universe TEXT,start TEXT,end TEXT,created TEXT,status TEXT,identity TEXT)')
    def begin(self,panel,start,end,ids):
        universe=canonical(panel.names);source=panel.provenance.get('source','unknown');run_id=str(uuid4())
        with sqlite3.connect(self.path,timeout=10) as db:
            db.execute('BEGIN IMMEDIATE')
            prior=db.execute('SELECT count(*) FROM evaluations WHERE source=? AND universe=? AND start<=? AND end>=?',(source,universe,end,start)).fetchone()[0]
            db.execute('INSERT INTO evaluations VALUES(?,?,?,?,?,?,?,?)',(run_id,source,universe,start,end,now(),'started',canonical(ids)))
        return run_id,prior
    def finish(self,run_id,status):
        with sqlite3.connect(self.path) as db:db.execute('UPDATE evaluations SET status=? WHERE id=?',(status,run_id))


def holdout(panel,protocol,selection_path,output,ledger_path,progress=None):
    selection=load_selection(selection_path,panel,protocol)
    _,_,start,end=intervals(panel,protocol);features=build(panel);ids=identity(panel,protocol);ledger=Ledger(ledger_path)
    run_id,prior=ledger.begin(panel,panel.dates[start],panel.dates[end],ids)
    try:
        if progress:progress('evaluating only the sealed ridge model and prespecified baselines')
        results={};allocations={};rf=panel.rf[start:end+1]
        for kind in ('ridge','equal_weight','inverse_vol'):
            result,targets=run_strategy(panel,features,protocol,start,end,kind,selection['parameters'] if kind=='ridge' else None)
            results[kind]=result;allocations[kind]=targets
        primary={k:metrics(v,rf,protocol.annualization) for k,v in results.items()}
        difference=results['ridge']['net']-results['equal_weight']['net']
        uncertainty=dict(paired_bootstrap=paired_interval(results['ridge']['net'],results['equal_weight']['net'],protocol.bootstrap_draws,protocol.bootstrap_block,protocol.seed,protocol.annualization),newey_west=newey_west(difference,protocol.bootstrap_block,protocol.annualization))
        sensitivity=[]
        for cost in protocol.sensitivity_cost_bps:
            row=dict(cost_bps=cost,models={})
            for kind,targets in allocations.items():
                result,_=run_strategy(panel,features,protocol,start,end,kind,selection['parameters'] if kind=='ridge' else None,cost,targets)
                row['models'][kind]=metrics(result,rf,protocol.annualization)
            sensitivity.append(row)
        # Month-end NAV summaries are adequate for a public chart; raw returns stay local.
        monthly=[]
        for i,d in enumerate(panel.dates[start:end+1]):
            if i==end-start or panel.dates[start+i+1][:7]!=d[:7]:monthly.append(dict(date=d,equity={k:float(v['equity'][i]) for k,v in results.items()}))
        report=dict(schema_version=1,stage='holdout',created_at=now(),environment=environment(),run_id=run_id,prior_local_overlapping_holdout_attempts=prior,historical_test=True,identity=ids,selection_seal_sha256=selection['seal_sha256'],selected_parameters=selection['parameters'],protocol=protocol.data(),provenance=panel.provenance,models=primary,uncertainty=uncertainty,cost_sensitivity=sensitivity,month_end_nav=monthly,limitations=['Historical locked test slice, not a genuinely prospective trial.','Previously realized test labels can enter later monthly refits; future labels cannot.','Daily research portfolios and composite cost assumptions do not establish investability or live profitability.','Current-vintage provider data can be revised; there is no point-in-time source archive.','Bootstrap/HAC intervals are historical conditional diagnostics; structural change can invalidate their assumptions.','The local repeat ledger is editable/resettable and is not a cryptographic test-access control.','Terminal holdings remain marked at the last close without an exit/liquidation charge.'])
        output=Path(output);atomic_json(output/'holdout.json',report);atomic_json(output/'holdout-targets.json',allocations)
        stream=io.StringIO();writer=csv.writer(stream);writer.writerow(['date','RF',*results])
        for i,d in enumerate(panel.dates[start:end+1]):writer.writerow([d,format(rf[i],'.17g'),*[format(result['net'][i],'.17g') for result in results.values()]])
        (output/'holdout-returns.csv').write_text(stream.getvalue());ledger.finish(run_id,'completed');return report
    except Exception:
        ledger.finish(run_id,'failed');raise

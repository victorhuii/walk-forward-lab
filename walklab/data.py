"""Cited current-vintage data, strict sections/units, and no raw redistribution."""
from dataclasses import dataclass
from datetime import date,datetime,timedelta,timezone
import csv
import io
import json
from pathlib import Path
import re
import urllib.request
import zipfile
import numpy as np
from walklab.protocol import sha,canonical

NAMES=('NoDur','Durbl','Manuf','Enrgy','HiTec','Telcm','Shops','Hlth','Utils','Other')
SOURCES={
 'industries':'https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/10_Industry_Portfolios_daily_CSV.zip',
 'factors':'https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip'}

@dataclass(frozen=True)
class Panel:
    dates:tuple
    names:tuple
    returns:np.ndarray
    rf:np.ndarray
    provenance:dict
    def __post_init__(self):
        dates=tuple(self.dates);names=tuple(self.names);r=np.array(self.returns,dtype=float,copy=True);rf=np.array(self.rf,dtype=float,copy=True)
        if len(dates)<3 or r.shape!=(len(dates),len(names)) or rf.shape!=(len(dates),):raise ValueError('Panel dimensions are inconsistent')
        if not 2<=len(names)<=10 or len(set(names))!=len(names) or any(not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,23}',n) or n in ('date','RF') for n in names):raise ValueError('Invalid industry names')
        if any(not isinstance(d,str) or date.fromisoformat(d).isoformat()!=d for d in dates) or any(a>=b for a,b in zip(dates,dates[1:])):raise ValueError('Dates must be unique, ordered ISO dates')
        if not np.isfinite(r).all() or not np.isfinite(rf).all() or (r<=-1).any() or (r>10).any() or (np.abs(rf)>.1).any():raise ValueError('Invalid or missing decimal-fraction returns')
        r.flags.writeable=False;rf.flags.writeable=False
        object.__setattr__(self,'dates',dates);object.__setattr__(self,'names',names);object.__setattr__(self,'returns',r);object.__setattr__(self,'rf',rf)
    def csv(self):
        out=io.StringIO();w=csv.writer(out,lineterminator='\n');w.writerow(['date','RF',*self.names])
        for d,rf,row in zip(self.dates,self.rf,self.returns):w.writerow([d,format(rf,'.17g'),*[format(x,'.17g') for x in row]])
        return out.getvalue()
    def fingerprint(self):return sha(self.csv().encode())
    def interval(self,start,end):
        indices=[i for i,d in enumerate(self.dates) if start<=d<=end]
        if not indices:raise ValueError('No observations in the requested interval')
        if indices!=list(range(indices[0],indices[-1]+1)):raise ValueError('Interval is not contiguous')
        return indices[0],indices[-1]

def read_csv(text,provenance=None):
    reader=csv.reader(io.StringIO(text));header=next(reader,[])
    if len(header)<4 or header[:2]!=['date','RF']:raise ValueError('CSV begins date,RF,industry columns; returns are decimal fractions')
    dates=[];returns=[];rf=[]
    for row in reader:
        if len(dates)>=10000 or len(row)!=len(header):raise ValueError('CSV row count/width outside supported bounds')
        dates.append(row[0])
        try:rf.append(float(row[1]));returns.append([float(v) for v in row[2:]])
        except ValueError:raise ValueError('Return cells must be decimal fractions') from None
    return Panel(tuple(dates),tuple(header[2:]),returns,rf,provenance or dict(source='user_csv',note='Not independently authenticated'))

def member(archive):
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        files=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith('.csv')]
        if len(files)!=1 or files[0].file_size>32_000_000:raise ValueError('Expected one bounded CSV member')
        raw=z.read(files[0]);return raw.decode('utf-8-sig'),dict(member=files[0].filename,member_sha256=sha(raw))

def industry_rows(text,start,end):
    lines=text.splitlines();marker=next((i for i,line in enumerate(lines) if 'Average Value Weighted Returns' in line and 'Daily' in line),None)
    if marker is None:raise ValueError('Value-weighted daily section not found')
    rows={};header=None
    for line in lines[marker+1:]:
        fields=next(csv.reader([line]));fields=[v.strip() for v in fields]
        if not fields or not any(fields):
            if rows:break
            continue
        if header is None:
            if tuple(fields[1:])!=NAMES:raise ValueError('Unexpected 10-industry header')
            header=fields;continue
        if not re.fullmatch(r'\d{8}',fields[0]):
            if rows:break
            raise ValueError('Unexpected row before daily observations')
        day=date(int(fields[0][:4]),int(fields[0][4:6]),int(fields[0][6:])).isoformat()
        if not start<=day<=end:continue
        if len(fields)!=11 or day in rows:raise ValueError('Duplicate/malformed daily industry row')
        raw=[float(v) for v in fields[1:]]
        if any(v in (-99.99,-999.) for v in raw):raise ValueError('Missing industry observation inside selected interval; no imputation')
        rows[day]=[v/100 for v in raw]
    if not rows:raise ValueError('No industry rows in requested interval')
    return rows

def factor_rows(text,start,end):
    lines=text.splitlines();header=next((i for i,line in enumerate(lines) if [x.strip() for x in next(csv.reader([line]))]==['','Mkt-RF','SMB','HML','RF']),None)
    if header is None:raise ValueError('Daily Fama/French factor header not found')
    rows={}
    for line in lines[header+1:]:
        fields=[v.strip() for v in next(csv.reader([line]))]
        if len(fields)!=5 or not re.fullmatch(r'\d{8}',fields[0]):
            if rows:break
            continue
        day=date(int(fields[0][:4]),int(fields[0][4:6]),int(fields[0][6:])).isoformat()
        if start<=day<=end:
            if day in rows:raise ValueError('Duplicate factor date')
            value=float(fields[4])
            if value in (-99.99,-999.):raise ValueError('Missing RF observation; no imputation')
            rows[day]=value/100
    return rows

def fetch(directory,refresh=False):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True);manifest={}
    for key,url in SOURCES.items():
        path=directory/(key+'.zip');meta=directory/(key+'.json')
        if path.exists() and meta.exists() and not refresh:
            metadata=json.loads(meta.read_text());raw=path.read_bytes()
            if metadata.get('archive_sha256')!=sha(raw) or metadata.get('url')!=url:raise ValueError('Cached source identity mismatch; inspect before refreshing')
        else:
            request=urllib.request.Request(url,headers={'User-Agent':'walk-forward-lab/1.0 (https://github.com/victorhuii/walk-forward-lab)'})
            with urllib.request.urlopen(request,timeout=30) as response:
                raw=response.read(16_000_001)
            if len(raw)>16_000_000:raise ValueError('Source archive exceeds 16 MB')
            _,details=member(raw);metadata=dict(url=url,retrieved_at=datetime.now(timezone.utc).isoformat(),archive_sha256=sha(raw),archive_bytes=len(raw),**details)
            pending=path.with_suffix('.pending');pending.write_bytes(raw);pending.replace(path);meta.write_text(json.dumps(metadata,indent=2)+'\n')
        manifest[key]=metadata
    return manifest

def load_french(directory,start,end):
    directory=Path(directory);metadata={k:json.loads((directory/(k+'.json')).read_text()) for k in SOURCES};texts={}
    for k in SOURCES:
        if metadata[k].get('url')!=SOURCES[k]:raise ValueError('Unexpected source URL in cached manifest')
        raw=(directory/(k+'.zip')).read_bytes()
        if sha(raw)!=metadata[k]['archive_sha256']:raise ValueError('Downloaded archive identity changed')
        texts[k],details=member(raw)
        if details['member_sha256']!=metadata[k]['member_sha256']:raise ValueError('CSV member identity mismatch')
    industries=industry_rows(texts['industries'],start,end);rf=factor_rows(texts['factors'],start,end)
    if set(industries)!=set(rf):raise ValueError('Industry and RF calendars differ; no implicit join/drop')
    days=tuple(industries)
    return Panel(days,NAMES,[industries[d] for d in days],[rf[d] for d in days],dict(source='kenneth_french_current_vintage',sources=metadata,attribution='Copyright Eugene F. Fama and Kenneth R. French. Raw data not redistributed.',revision_warning='Provider reconstructs historical portfolios; this is not a point-in-time vintage archive.'))

def synthetic(start='2020-01-01',end='2022-12-31',seed=42):
    dates=[];current=date.fromisoformat(start)
    while current<=date.fromisoformat(end):
        if current.weekday()<5:dates.append(current.isoformat())
        current+=timedelta(days=1)
    rng=np.random.default_rng(seed);r=rng.normal(.0002,.008,(len(dates),10));market=rng.normal(0,.006,len(dates));r+=market[:,None]
    for i in range(1,len(r)):r[i]+=.08*r[i-1]
    return Panel(tuple(dates),NAMES,r,np.full(len(dates),.00002),dict(source='synthetic',seed=seed,note='Fictional correlated returns for pipeline testing; not market evidence'))

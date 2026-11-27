"""CLI-first study stages. Raw source data and private run artifacts stay local."""
import argparse
from pathlib import Path
import sys
from walklab.data import fetch,load_french,read_csv,synthetic
from walklab.protocol import Protocol,ROOT
from walklab.research import development,holdout


def main():
    parser=argparse.ArgumentParser(description='Protocol-first walk-forward industry research')
    parser.add_argument('stage',choices=['fetch','development','holdout','demo'])
    parser.add_argument('--protocol',type=Path,default=ROOT/'protocol.json')
    parser.add_argument('--sources',type=Path,default=ROOT/'runtime/sources')
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--output',type=Path,default=ROOT/'runtime/study')
    parser.add_argument('--selection',type=Path)
    parser.add_argument('--ledger',type=Path,default=ROOT/'runtime/experiments.sqlite')
    parser.add_argument('--refresh',action='store_true')
    args=parser.parse_args()
    try:
        if args.stage=='fetch':
            manifest=fetch(args.sources,args.refresh)
            for key,value in manifest.items():print(key,value['archive_sha256'])
            return
        protocol=Protocol.load(ROOT/'protocol-demo.json' if args.stage=='demo' else args.protocol)
        if args.stage=='demo':panel=synthetic(protocol.source_start,protocol.source_end,protocol.seed)
        elif args.csv:panel=read_csv(args.csv.read_text())
        else:panel=load_french(args.sources,protocol.source_start,protocol.source_end)
        print('source:',panel.provenance['source'],'observations:',len(panel.dates),'normalized SHA-256:',panel.fingerprint(),flush=True)
        if args.stage in ('development','demo'):
            result,selection=development(panel,protocol,args.output,progress=lambda s:print(s,flush=True));print('sealed winner:',selection['parameters'],flush=True)
        if args.stage in ('holdout','demo'):
            result=holdout(panel,protocol,args.selection or args.output/'selection.json',args.output,args.ledger,progress=lambda s:print(s,flush=True));print('prior overlapping local test attempts:',result['prior_local_overlapping_holdout_attempts'],flush=True)
        print('artifacts:',args.output,flush=True)
    except (OSError,ValueError) as error:parser.exit(2,str(error)+'\n')
if __name__=='__main__':main()

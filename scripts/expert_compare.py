#!/usr/bin/env python3
"""Compare expert review reports without pretending that unknown/manual == PASS."""
import argparse,json,sys
from pathlib import Path

def compare(before,after):
    a={f['id']:f for f in before['findings']};b={f['id']:f for f in after['findings']}
    if set(a)!=set(b):raise ValueError('Rule catalogs differ; cannot compare')
    regressions=[];improvements=[]
    for key in sorted(a):
        old,new=a[key]['status'],b[key]['status']
        if old=='PASS' and new!='PASS':regressions.append(key)
        if old=='REVIEW' and new=='PASS':improvements.append(key)
    return {'schema':'expert-layout-compare-3.0','improved_rules':improvements,'regressed_rules':regressions,
            'before':before['counts'],'after':after['counts'],
            'auto_accept':False,'note':'Compare is advisory. Native DRC and electrical expert approval remain mandatory.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('before');p.add_argument('after');p.add_argument('-o','--output',required=True);a=p.parse_args()
    result=compare(json.loads(Path(a.before).read_text(encoding='utf-8')),json.loads(Path(a.after).read_text(encoding='utf-8')))
    Path(a.output).write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'improved':len(result['improved_rules']),'regressed':len(result['regressed_rules'])}))
if __name__=='__main__':main()

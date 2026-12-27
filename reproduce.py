#!/usr/bin/env python3
"""Reproduce Figure 1 C-E from the public archive and corrected workbook."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from itertools import accumulate
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

import openpyxl

ARCHIVE_SHA256 = 'e2e45ae95d8e0e0e95fc30728f4e1312404872a093404af47f4dca609c323b14'
WORKBOOK_SHA256 = '3722573a45cd860c739619efc45b1aed26f2a455b17ce3da428a8d8691417fba'
CODES = {'1': (0,1,0), '1.2': (1,1,0), '1.4': (0,1,1), '2': (1,0,0),
         '2.4': (1,0,1), '3': (0,0,0), '4': (0,0,1)}

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''): h.update(chunk)
    return h.hexdigest()

def check(condition, message):
    if not condition: raise ValueError(message)

def write_csv(path, header, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(header); w.writerows(rows)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--archive',type=Path,required=True)
    ap.add_argument('--workbook',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    check(digest(args.archive)==ARCHIVE_SHA256,'Archive SHA-256 does not match the frozen input')
    check(digest(args.workbook)==WORKBOOK_SHA256,'Workbook SHA-256 does not match the frozen corrected input')
    wb=openpyxl.load_workbook(args.workbook, read_only=True, data_only=True)
    labels={}
    for row in wb.active.iter_rows(min_row=2, values_only=True):
        if row[0] is None: continue
        key=str(row[0]).strip()
        code=format(Decimal(str(row[1])).normalize(),'f')
        check(key not in labels and '_' in key and code in CODES,'Invalid or duplicate workbook entry')
        labels[key]=CODES[code]
    wb.close()
    prefixes={key.split('_',1)[0] for key in labels}
    contents=defaultdict(list); seen=set()
    with ZipFile(args.archive) as z:
        for info in z.infolist():
            p=PurePosixPath(info.filename.replace('\\','/'))
            if p.suffix.lower()!='.jpg': continue
            key=p.stem
            check(key in labels and key not in seen,'Archive-to-workbook key mismatch')
            seen.add(key)
            contents[hashlib.sha256(z.read(info)).hexdigest()].append((key.split('_',1)[0],labels[key]))
    check(seen==set(labels) and len(seen)==7965 and len(prefixes)==99,'Source totals mismatch')
    links={p:set() for p in prefixes}
    for rows in contents.values():
        original={p for p,_ in rows}
        for p in original: links[p].update(original)
    components={}; members=[]
    for prefix in sorted(prefixes):
        if prefix in components: continue
        todo=[prefix]; group=set()
        while todo:
            cur=todo.pop()
            if cur in group: continue
            group.add(cur); todo.extend(links[cur]-group)
        components.update({p:len(members) for p in group}); members.append(group)
    eligible={h:rows for h,rows in contents.items() if len({y for _,y in rows})==1}
    groups=defaultdict(Counter)
    for rows in eligible.values():
        p,(a,b,c)=rows[0]
        groups[components[p]].update({'Ant':a,'Post':b,'Bleed':c,
           'i':int((a or b) and not c),'h':int(c and not(a or b)),
           'both':int((a or b) and c),'none':int(not(a or b or c)),'n':1})
    g=sorted(groups.values(),key=lambda x:(Fraction(x['none'],x['n']),-x['n'],-x['i'],-x['h'],-x['both']))
    totals=sum(g,Counter())
    check(len(contents)==7636 and len(eligible)==7610 and len(g)==69,'Deduplication totals mismatch')
    check([totals[k] for k in ['n','i','h','both','none','Ant','Post','Bleed']]==[7610,1023,376,87,6124,679,485,463],'Label totals mismatch')
    check(sum(x['none']<x['n'] for x in g)==51,'Mixed group count mismatch')
    rank_counts={k:sorted((x[k] for x in g if x[k]),reverse=True) for k in ['Ant','Post','Bleed']}
    check(sum(rank_counts['Bleed'][:2])==240,'Positive concentration mismatch')
    def summarize(name, values):
        negative=sum(v['none'] for v in values)
        mixed=[v for v in values if 0<v['none']<v['n']]
        return [name,len(mixed),len(values),sum(v['none'] for v in mixed),negative]
    ordered=sorted(groups, key=lambda k:groups[k]['n'], reverse=True)
    check(groups[ordered[0]]['n']>groups[ordered[1]]['n']>groups[ordered[2]]['n'],'Tied exclusion boundary')
    sensitivity=[summarize('all_components',[groups[k] for k in ordered]),
       summarize('exclude_largest_by_slice_count',[groups[k] for k in ordered[1:]]),
       summarize('exclude_two_largest_by_slice_count',[groups[k] for k in ordered[2:]]),
       summarize('one_prefix_components_only',[groups[k] for k in ordered if len(members[k])==1])]
    check([(r[1],r[2]) for r in sensitivity]==[(51,69),(50,68),(49,67),(44,61)],'Sensitivity totals mismatch')
    args.output.mkdir(parents=True,exist_ok=True)
    write_csv(args.output/'panel_C.csv',['rank','slices','ischemia_only','hemorrhage_only','both','no_finding'],
              [[i,x['n'],x['i'],x['h'],x['both'],x['none']] for i,x in enumerate(g,1)])
    d=[]
    for k,v in rank_counts.items():
        for i,(count,cumulative) in enumerate(zip(v,accumulate(v)),1): d.append([k,i,count,cumulative/totals[k]])
    write_csv(args.output/'panel_D.csv',['label','rank','positive_slices','cumulative_fraction'],d)
    write_csv(args.output/'panel_E.csv',['scope','mixed_groups','total_groups','negative_slices_in_mixed_groups','total_negative_slices'],sensitivity)
    report={'source_images':len(seen),'patient_prefixes':len(prefixes),'unique_image_byte_hashes':len(contents),
      'duplicate_copies_removed':len(seen)-len(contents),'conflicting_content_groups_excluded':len(contents)-len(eligible),
      'eligible_unique_slices':len(eligible),'linked_identifier_groups':len(g),'mixed_groups':51,
      'category_counts':{k:totals[k] for k in ['i','h','both','none']},'sensitivity':sensitivity,
      'archive_sha256':ARCHIVE_SHA256,'workbook_sha256':WORKBOOK_SHA256}
    (args.output/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()

# Builds incentive-application-2027.map.json from the PDF (run: python3 forms/make-map.py). Needs pypdf + pdfplumber.
# After it runs, the section/subtotal table at the end of the JSON is added by hand (see 'sec' in the current map).
import re,json,pdfplumber,pypdf
P='forms/incentive-application-2027.pdf'
r=pypdf.PdfReader(P);pl=pdfplumber.open(P)
f=r.get_fields()
code_re=re.compile(r'^[A-Z]{2}\d{3}[a-z]?$')
money=re.compile(r'^\$\d[\d,]*\.?\d*$')
rows={};rates={};pages={}
for pi in range(9,51):
    page=r.pages[pi];H=float(page.mediabox.height)
    ws=[]
    for a in page.get('/Annots') or []:
        a=a.get_object()
        if a.get('/Subtype')!='/Widget':continue
        n=[];o=a
        while o is not None:
            if '/T' in o:n.append(str(o['/T']))
            o=o.get('/Parent');o=o.get_object() if o is not None else None
        R=[float(x) for x in a['/Rect']]
        ws.append(('.'.join(reversed(n)),(R[1]+R[3])/2))
    words=pl.pages[pi].extract_words()
    codes=[w for w in words if code_re.match(w['text'])]
    for w in codes:
        y=H-(w['top']+w['bottom'])/2
        # rate: first $ word on same line right of code, before next code on same line
        nxt=min([c['x0'] for c in codes if c is not w and abs(c['top']-w['top'])<3 and c['x0']>w['x0']]+[9999])
        m=[x for x in words if abs(x['top']-w['top'])<4 and w['x0']<x['x0']<nxt and money.match(x['text'])]
        if m and w['text'] not in rates: rates[w['text']]=float(m[0]['text'][1:].replace(',',''))
        pages.setdefault(w['text'],pi+1)
        if w['x0']>80: continue
        row=[n for n,wy in ws if abs(wy-y)<6 and re.search(r'\.\d+$',n)]
        if not row or w['text'] in rows: continue
        pre=set(re.sub(r'\.[^.]+\.\d+$','',n) for n in row); idx=set(n.rsplit('.',1)[1] for n in row)
        tot=[n for n in row if '.TotalIncentive.' in n]
        if len(tot)!=1: continue
        prefix,i=tot[0].rsplit('.TotalIncentive.',1)
        cols=sorted(set(n.rsplit('.',2)[1] for n in row if n.startswith(prefix+'.') and n.endswith('.'+i))-{'TotalIncentive','BuyMichBox'})
        rows[w['text']]=[prefix,int(i),rates.get(w['text']),pi+1,cols]
# pick tables
pick={}
for k,v in f.items():
    if v.get('/FT')!='/Ch' or not k.endswith('.0'):continue
    opts=[x if isinstance(x,str) else x[0] for x in (v.get('/Opt') or [])]
    if not any(code_re.match(o) for o in opts):continue
    prefix,col,_=k.rsplit('.',2)
    n=max(int(x.rsplit('.',1)[1]) for x in f if x.startswith(prefix+'.'+col+'.'))+1
    cols=sorted(set(x.rsplit('.',2)[1] for x in f if x.startswith(prefix+'.') and x.endswith('.0') and x.count('.')==2)-{col,'TotalIncentive','BuyMichBox'})
    for o in opts:
        if code_re.match(o): pick[o]=[prefix,col,rates.get(o),pages.get(o),n,cols]
for c in [c for c in rows if rows[c][2] is None]: print('norate',c,rows[c][:2])
print(len(rows),len(pick))
json.dump({'rows':rows,'pick':pick},open('forms/rows-picks.json','w'),separators=(',',':'))
for c in ['HV101b','TU106a','TU101b','HV317','HV304','RL103b','BA202a','HV106a']: print(c,rows.get(c) or pick.get(c))

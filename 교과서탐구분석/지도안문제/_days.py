import json,sys,os
sys.path.insert(0,'/tmp/claude-0/s/973001187587/scratchpad/jido')
from render import build
D='/tmp/claude-0/s/973001187587/scratchpad/jido/out11/'
O='/home/user/hyeon/교과서탐구분석/지도안문제/'
LO='soffice -env:UserInstallation=file:///tmp/claude-0/s/973001187587/scratchpad/lo_main --headless --convert-to pdf'
W1=[('12-15','12/15(화)','발생학습',['8서원','3가현']),('12-16','12/16(수)','POE',['9서원','21가현']),
('12-17','12/17(목)','5E',['13서원','7가현']),('12-18','12/18(금)','Driver',['14서원','15가현']),('12-19','12/19(토)','발견학습',['17서원','39가현'])]
W2=[('12-19','12/19(토)',['1서원=동은','23가현=한울']),
('12-20','12/20(일)',['4서원=동은','11서원=한울']),
('12-21','12/21(월)',['2가현=동은','28서원=한울']),
('12-22','12/22(화)',['26서원','27가현','12가현=동은','20가현=한울']),
('12-23','12/23(수)',['31가현=서원','30가현','49동은','50한울']),
('12-24','12/24(목)',['32가현=서원','33서원=가현','35가현=동은','14가현=한울']),
('12-27','12/27(일)',['34서원','36서원=가현','38가현=동은','41서원=한울']),
('12-28','12/28(월)',['16서원','44가현','42동은','43서원=한울']),
('12-29','12/29(화)',['40가현=서원','37서원=가현','46서원=동은','47가현=한울']),
('12-30','12/30(수)',['19서원','18가현','48동은','45한울'])]
def load(k,d):
    k,_,who=k.partition('=')
    x=json.load(open(D+k+'.json'))[0]; x['date']=d
    if who: x['who']=who
    return x
jobs=[]
for i,(f,d,m,ks) in enumerate(W1): jobs.append((f,f'{O}1주차_{i+1}일_{f}_{m}.docx',d,ks,f'{d} {m} — 지도안 문제 2개 (서원·가현 같은 모형)'))
for f,d,ks in W2: jobs.append((f,f'{O}4인_{f}.docx',d,ks,f'{d} — 4인 지도안 문제 {len(ks)}개 (이름 = 담당)'+(' / 서원·가현은 1주차 문제지' if f<='12-21' else '')))
for f,fn,d,ks,cover in jobs:
    if len(sys.argv)>1 and f not in sys.argv[1:]: continue
    if not all(os.path.exists(D+k.split('=')[0]+'.json') for k in ks): print('skip',f,[k for k in ks if not os.path.exists(D+k.split('=')[0]+'.json')]); continue
    build([load(k,d) for k in ks],fn,cover)
    os.system(f'cd "{O}" && {LO} "{os.path.basename(fn)}" >/dev/null 2>&1')
    print('built',fn)

"""Runs the real scripts against a stand-in for GitHub. No network, no Claude.

  python3 tests/test_scripts.py        all cases
  python3 tests/test_scripts.py -v     also prints an example playtest issue

Each case gives a script some GitHub state (the answers a fake `gh` returns) and
checks what it decided, which GitHub calls it made, and which files it wrote.
In the checks: r = the finished process, o = the words it wrote to GITHUB_OUTPUT,
l = the log of gh calls, t = its temporary folder.
"""
import subprocess,os,tempfile,json,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def script(name): return open(f'{ROOT}/scripts/{name}.sh').read()
FAKE='''#!/usr/bin/env python3
import sys,os,json,subprocess
a=sys.argv[1:]; d=json.load(open(os.environ['FIX'])); log=open(os.environ['LOG'],'a'); log.write(' '.join(a)+'\\n')
if a[0]!='api': sys.exit(0)
jq=None; url=None; i=1
while i<len(a):
    if a[i]=='--jq': jq=a[i+1]; i+=2
    elif a[i] in('-X','-f','-F','-H'): i+=2
    elif a[i].startswith('-'): i+=1
    else: url=a[i]; i+=1
if '-X' in a or '-f' in a:
    if '/merge' in url and d.get('refuse'): sys.exit(1)
    if '--silent' in a: sys.exit(0)
    r={'number':99}
else:
    for k,v in d['get']:
        if k in url: r=v; break
    else: sys.exit('no fixture '+url)
if isinstance(r,str): print(r,end=''); sys.exit()
if jq: sys.exit(subprocess.run(['jq','-r',jq],input=json.dumps(r),text=True).returncode)
print(json.dumps(r))
'''
BL='## Open\n\n| ID | Title | Size | Plan | Feedback | Needs you |\n|--|--|--|--|--|--|\n| B-17 | Trips | S | | | |\n| B-20 | Rituals | L | | ask | |\n\n## Done\n\n| B-01 | x | | ✅ 2026-01-01 |\n'
EMPTY='## Open\n\n| ID | T |\n|--|--|\n\n## Done\n\n| B-01 | x | | ✅ 2026-01-01 |\n'
BLOCK='## Open\n\n| B-40 | Colour picker | S | | Which colours? |\n\n## Done\n'
def me(b,assoc='OWNER',t='User'): return {'user':{'type':t,'login':'x'},'author_association':assoc,'body':b}
def P(state='clean',labels=()): return [{'number':5,'head':{'ref':'auto/run-1','sha':'s','repo':{'full_name':'o/r'}},'base':{'repo':{'full_name':'o/r'}},'mergeable_state':state,'labels':[{'name':l} for l in labels]}]
POLICY={'max_usage':70,'back_to_back':True,'projects':{}}
def run(code,name,get=(),env={},refuse=False,want=None):
    t=tempfile.mkdtemp(); open(t+'/gh','w').write(FAKE); os.chmod(t+'/gh',0o755)
    os.makedirs(t+'/biryani'); subprocess.run(['cp','-r',ROOT+'/scripts',ROOT+'/policy.json',t+'/biryani'],check=True); json.dump(POLICY,open(t+'/policy.json','w'))
    json.dump({'get':list(get),'refuse':refuse},open(t+'/fix','w')); open(t+'/log','w')
    e={**os.environ,'PATH':t+':'+os.environ['PATH'],'FIX':t+'/fix','LOG':t+'/log','RUNNER_TEMP':t,'BIRYANI':t+'/biryani','REVIEW_WORKFLOW':'pr.yml','BUILD_WORKFLOW':'build-next.yml','PAUSED':'false','SITE':'https://o.github.io/r/','NOTE':'Keep it public-safe.','SHARED_REPO':'x/y','POLICY_URL':'file://'+t+'/policy.json','GITHUB_OUTPUT':t+'/out','GITHUB_STEP_SUMMARY':t+'/sum','GITHUB_REPOSITORY':'o/r','GITHUB_REPOSITORY_OWNER':'o','GITHUB_RUN_ID':'77','GITHUB_EVENT_NAME':'schedule','BY_HAND':'false','MAX_ROUNDS':'4','MINUTES':'50','MAX_SHIFTS':'6','ITEM':'',**env}
    r=subprocess.run(['bash','-e','-c',code],env=e,cwd=t,text=True,capture_output=True)
    out=open(t+'/out').read().split() if os.path.exists(t+'/out') else []
    ok=want(r,out,open(t+'/log').read(),t); print('ok  ' if ok else 'FAIL',name,out,r.stdout.strip()[-110:],'' if ok else r.stderr)
    return ok
S=script('decide'); res=[]
def pick(name,want,held=0,stuck=[],wip=[],wipprs=[],shifts=[],prc=[],attempt=1,prs=[],info=None,chk=[],rounds=1,issues=[],one={},com=[],bl=BL,closed=[],**k):
    g=[('pulls?state=open',prs),('pulls?state=closed',closed),('pulls/5/commits',[{'sha':a,'commit':{'message':b}} for a,b in prc]),('state=all&head',wipprs),('matching-refs',wip),('compare/',{'commits':[{'commit':{'message':m}} for m in shifts]}),('head_sha=',{'workflow_runs':[{'id':42,'run_attempt':attempt}]}),('pulls/5',info or (prs[0] if prs else {})),('check-runs',{'check_runs':chk}),('pr.yml/runs',{'workflow_runs':[{'conclusion':'failure'}]*rounds+[{'conclusion':'action_required'}]*held}),('needs-you&state',stuck),('issues?labels',issues),('/comments',com),('issues/',one),('contents/',bl)]
    res.append(run(S,name,g,want=want,**k))
bad=[{'name':'verdict','conclusion':'failure'}]
iss=lambda st,*l:[{'number':8,'user':{'type':'Bot','login':'github-actions[bot]'},'body':'','author_association':'NONE','state':st,'created_at':'2026-12-28T00:00:00Z','labels':[{'name':x} for x in ('playtest',)+l]}]
noclaude=lambda r,o,l,t:r.returncode==0 and o==['mode=stop']
pick('builds next',lambda r,o,l,t:o==['mode=new','branch=auto/run-77'])
pick('stops after 2 failures',noclaude,stuck=[{'number':4}])
pick('manual ignores failure',lambda r,o,l,t:o[0]=='mode=new',stuck=[{'number':4}],env={'GITHUB_EVENT_NAME':'workflow_dispatch','BY_HAND':'true','ITEM':'B-17'})
pick('bad item',lambda r,o,l,t:r.returncode==1 and not o,env={'ITEM':'x; rm'})
pick('pr waiting',noclaude,prs=P())
pick('pr failed',lambda r,o,l,t:o[0]=='mode=fix' and 'pr=5' in o,prs=P(),chk=bad)
pick('pr conflict',lambda r,o,l,t:o[0]=='mode=fix',prs=P('dirty'))
pick('pr 4 rounds',lambda r,o,l,t:o==['mode=stop'] and 'labels[]=needs-you' in l,prs=P(),chk=bad,rounds=4)
pick('pr needs-you',noclaude,prs=P(labels=['needs-you']),chk=bad)
pick('triage',lambda r,o,l,t:o[0]=='mode=triage' and 'issue=8' in o and open(t+'/feedback.md').read().split()==['love','it'],issues=iss('closed'),one=me('bot body','NONE','Bot'),com=[me('love it'),me('evil','NONE')])
pick('only strangers -> builds',lambda r,o,l,t:'triaged' in l and o[0]=='mode=new',issues=iss('closed'),one=me('b','NONE','Bot'),com=[me('evil','NONE')])
offers=lambda r,o,l,t:o==['mode=stop'] and l.count('title=Ready to playtest')==1 and 'lock' in l and 'biryani:ready' in open(t+'/ready.md').read()
pick('empty: offers a playtest, no Claude',offers,bl=EMPTY)
pick('empty, playtest open',lambda r,o,l,t:o==['mode=stop'] and '-f title' not in l,bl=EMPTY,issues=iss('open'),com=[me('hi')])
pick('empty, skipped, nothing new',lambda r,o,l,t:o==['mode=stop'] and 'title=' not in l,bl=EMPTY,issues=iss('closed','triaged'))
m=[{'title':'feat: trips','number':9,'merged_at':'2026-12-29T00:00:00Z','head':{'ref':'auto/run-3'}}]
def show(r,o,l,t): return o==['mode=stop'] and 'Trash' not in open(t+'/ready.md').read()
pick('blocked only -> playtest with question',show,bl=BLOCK,issues=iss('closed','triaged'),closed=m)
pick('broken backlog',lambda r,o,l,t:r.returncode==1,bl='# nope')
M=script('merge'); E={'PR':'5','SHA':'s','BRANCH':'auto/run-1','AUTO_MERGE':'true'}
f=lambda *n:[('/files',[{'filename':x} for x in n])]
merged=lambda r,o,l,t:'/merge' in l and 'assignees' not in l
handed=lambda r,o,l,t:r.returncode==0 and 'assignees' in l
res+=[run(M,'merge ok',f('src/a.ts','docs/BACKLOG.md'),E,want=merged),
 run(M,'merge guarded',f('src/a.ts','.github/workflows/x.yml'),E,want=lambda *a:handed(*a) and '/merge' not in a[2]),
 run(M,'merge guarded CLAUDE.md',f('CLAUDE.md'),E,want=lambda *a:handed(*a) and '/merge' not in a[2]),
 run(M,'idea: backlog and plan merge',f('docs/BACKLOG.md','docs/plans/plan-3-x.md'),{**E,'BRANCH':'auto/idea-x'},want=merged),
 run(M,'idea: code is handed over',f('docs/BACKLOG.md','src/a.ts'),{**E,'BRANCH':'auto/idea-x'},want=lambda *a:handed(*a) and '/merge' not in a[2]),
 run(M,'idea: other docs are handed over',f('docs/VISION.md'),{**E,'BRANCH':'auto/idea-x'},want=lambda *a:handed(*a) and '/merge' not in a[2]),
 run(M,'merge refused',f('src/a.ts'),E,refuse=True,want=handed),
 run(M,'merge off',f('src/a.ts'),{**E,'AUTO_MERGE':'false'},want=lambda *a:handed(*a) and '/merge' not in a[2])]
V=script('post-review')
for v,c in(('pass',0),('changes',1)): res.append(run(V,'verdict '+v,[],{**E,'RUN_URL':'u','RESULT':json.dumps({'verdict':v,'summary':'s'})},want=lambda r,o,l,t,c=c:r.returncode==c))


W1=[{'ref':'refs/heads/auto/run-9'}]; sh=['wip: end of shift (run 1)']
pick('resume unfinished',lambda r,o,l,t:o==['mode=resume','branch=auto/run-9'],wip=W1,shifts=sh)
pick('branch with closed pr ignored',lambda r,o,l,t:o[0]=='mode=new',wip=W1,wipprs=[{}])
pick('named item while unfinished',lambda r,o,l,t:o==['mode=stop'],wip=W1,env={'ITEM':'B-17','GITHUB_EVENT_NAME':'workflow_dispatch','BY_HAND':'true'})
pick('6 shifts stops',lambda r,o,l,t:o==['mode=stop'] and 'taking too long' in l,wip=W1,shifts=sh*6)
pick('6 shifts by hand goes on',lambda r,o,l,t:o[0]=='mode=resume',wip=W1,shifts=sh*6,env={'GITHUB_EVENT_NAME':'workflow_dispatch','BY_HAND':'true'})
pick('unfinished fix goes on',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),prc=[('s','wip: unfinished fix (run 1)')])
pick('older unfinished fix, now waiting',noclaude,prs=P(),prc=[('old','wip: unfinished fix (run 1)')])
pick('3 runs + 1 save = 4 rounds',lambda r,o,l,t:'labels[]=needs-you' in l,prs=P(),rounds=3,prc=[('s','wip: unfinished fix (run 1)')])
rv=[{'name':'checks','conclusion':'success'},{'name':'review','conclusion':'failure'},{'name':'verdict','conclusion':'skipped'}]
pick('review cut off restarts',lambda r,o,l,t:o==['mode=review','run=42'],prs=P(),chk=rv)
pick('review fails 4x -> fix',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),chk=rv,attempt=4)

pick('held runs are not rounds',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),chk=bad,rounds=2,held=3)
for m_,ok_ in (('08',1),('51',0),('0',0),('5;x',0)): pick('minutes '+m_,lambda r,o,l,t,ok_=ok_:(r.returncode==0)==bool(ok_),env={'MINUTES':m_})
gb=[{'user':{'type':'Bot','login':'github-actions[bot]'},'author_association':'NONE','body':'old'},{'user':{'type':'Bot','login':'github-actions[bot]'},'author_association':'NONE','body':'ok\n<!-- follow-ups -->\n- Trash day blocks trips (#9)'}]


G=script('check-usage')
def usage(code,name,st,f,w,want,get=(),**env):
    pre=f"printf '#!/bin/bash\\necho status={st}\\necho five_hour={f}\\necho week={w}\\n' > $BIRYANI/scripts/claude-usage.sh\n"
    res.append(run(pre+code,name,get,{'MODE':'new','MAX_USAGE':'70','RUN_URL':'u',**env},want=want))
go=lambda r,o,l,t:o==['mode=new']; no=lambda r,o,l,t:r.returncode==0 and o==['mode=stop']
usage(G,'16/14','allowed',16,14,go); usage(G,'69/69','allowed',69,69,go); usage(G,'70/1','allowed',70,1,no); usage(G,'1/85','allowed_warning',1,85,no)
usage(G,'rejected','rejected',100,5,no); usage(G,'unknown','unknown','','',go); usage(G,'warning no pct','allowed_warning','','',no)
usage(G,'manual 90','allowed',90,5,go,GITHUB_EVENT_NAME='workflow_dispatch',BY_HAND='true'); usage(G,'manual rejected','rejected',100,5,no,GITHUB_EVENT_NAME='workflow_dispatch',BY_HAND='true')
D={'GITHUB_EVENT_NAME':'workflow_dispatch','BY_HAND':'false'}
usage(G,'server 90','allowed',90,5,no,**D); usage(G,'server 20','allowed',20,5,go,**D); usage(G,'server week 70','allowed',5,70,no,**D)
pick('server stops after failures',noclaude,stuck=[{'number':4}],env=D)
pick('server 6 shifts stops',noclaude,wip=W1,shifts=sh*6,env=D)
pick('server builds next',lambda r,o,l,t:o[0]=='mode=new',env=D)
usage(G,'nothing to do','allowed',1,1,no,MODE='stop')
F=script('remember-failure')
usage(F,'fail 1','allowed',1,1,lambda r,o,l,t:r.returncode==0 and 'title=A build' in l and 'needs-you' not in l,[('labels=run-failed',[])])
usage(F,'fail 2','allowed',1,1,lambda r,o,l,t:'labels[]=needs-you' in l and 'assignees' in l and 'title=' not in l,[('labels=run-failed',[{'number':4}])])
usage(F,'fail by limit','rejected',100,1,lambda r,o,l,t:r.returncode==0 and l=='',[])
usage(script('clear-failure'),'clear','allowed',1,1,lambda r,o,l,t:'state=closed' in l,[('labels=run-failed',[{'number':4}])])

usage(G,'review restart','allowed',1,1,lambda r,o,l,t:o==['mode=stop'] and 'rerun-failed-jobs' in l,MODE='review',REVIEW_RUN='42')
usage(G,'review waits for usage','allowed',90,1,lambda r,o,l,t:o==['mode=stop'] and 'rerun' not in l,MODE='review',REVIEW_RUN='42')
SV=script('save-work'); CF=script('confirm')
def save(name,mode,do,want,opened=0,confirm=None):
    d=tempfile.mkdtemp(); q=lambda c:subprocess.run(['bash','-ec',c],cwd=d+'/w',text=True,capture_output=True,check=True).stdout.strip()
    subprocess.run(['bash','-ec','git init -q --bare r.git -b main; git clone -q r.git w 2>/dev/null; cd w; git config user.name a; git config user.email a@a; echo 1 > a; echo node_modules > .gitignore; git add -A; git commit -qm base; git push -q origin HEAD:main; git switch -qc auto/run-1'],cwd=d,check=True)
    if mode!='new': q('echo x > w; git add -A; git commit -qm part1; git push -q origin HEAD:auto/run-1')
    start=q('git rev-parse HEAD'); q(do)
    pre=f'cd {d}/w; export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.{d}/r.git.insteadOf GIT_CONFIG_VALUE_0=https://github.com/o/r.git;'
    e={'MODE':mode,'BRANCH':'auto/run-1','START':start,'GH_TOKEN':'t'}
    remote=lambda:(q('git fetch -q origin; git log -1 --format=%s origin/auto/run-1 2>/dev/null || echo none'),q('git ls-tree -r --name-only origin/auto/run-1 2>/dev/null || true').split())
    def chk(r,o,l,t):
        a=remote(); return want(r,*a) and (('saved=yes' in o)==(a[0].startswith('wip:') and a[0]!=was))
    was=remote()[0]; res.append(run(pre+SV,name,[('pulls?state=all',[{}]*opened)],e,want=chk))
    if confirm is not None: res.append(run(pre+CF,name+' / confirm',[],e,want=lambda r,o,l,t:r.returncode==confirm))
eos=lambda r,m,f:r.returncode==0 and m.startswith('wip: end of shift')
save('nothing pushed, uncommitted','new','echo n > new; mkdir node_modules; echo j > node_modules/x',lambda r,m,f:eos(r,m,f) and 'new' in f and 'node_modules/x' not in f,confirm=0)
save('committed, not pushed','new','echo n > new; git add -A; git commit -qm p',lambda r,m,f:eos(r,m,f) and 'new' in f)
save('claude pushed and stopped','new','echo n > new; git add -A; git commit -qm p; git push -q origin HEAD',eos)
save('no progress','new','true',lambda r,m,f:r.returncode==0 and m=='none',confirm=1)
save('resume adds','resume','echo n > new',lambda r,m,f:eos(r,m,f) and {'w','new'}<=set(f),confirm=0)
save('resume no progress','resume','true',lambda r,m,f:m=='part1',confirm=1)
save('finished with pr','new','echo n > new',lambda r,m,f:m=='none',opened=1)
save('fix partial','fix','echo n > new',lambda r,m,f:m.startswith('wip: unfinished fix') and 'new' in f)
save('fix pushed','fix','echo n > new; git add -A; git commit -qm done; git push -q origin HEAD',lambda r,m,f:m=='done')
save('fix committed not pushed','fix','echo n > new; git add -A; git commit -qm done',lambda r,m,f:m.startswith('wip: unfinished fix') and 'new' in f)
save('cut off mid-merge','resume','git switch -q main; echo 2 > a; git commit -qam m; git switch -q auto/run-1; echo 3 > a; echo k > keep; git add -A; git commit -qm mine; git merge main >/dev/null || true',lambda r,m,f:eos(r,m,f) and 'keep' in f)
save('rewrote pushed history','resume','echo n > new; git add -A; git commit -q --amend -m re',lambda r,m,f:r.returncode==1 and m=='part1' and 'auto/saved-77' in r.stdout+r.stderr)

res.append(run(V+'\ntrue','follow-ups posted',[],{**E,'RUN_URL':'u','RESULT':json.dumps({'verdict':'pass','summary':'s','follow_ups':['a\nb','c "d"']})},want=lambda r,o,l,t:open(t+'/comment.md').read().endswith('<!-- follow-ups -->\n- a b (#5)\n- c "d" (#5)\n')))
NX=script('start-next')
res.append(run(NX,'starts the next run',[],{},want=lambda r,o,l,t:r.returncode==0 and 'workflows/build-next.yml/dispatches -f ref=main -F inputs[timer]=true' in l))
AK=script('ask-user')
B4='## Open\n\n| B-20 | Rituals | L | [Plan 10](p) | ask | |\n| B-32 | Small fix | S | | | |\n| B-19 | Exchange | L | | ask | Q? |\n\n## Done\n\n| B-01 | x | | ✅ 2026-01-01 |\n'
UAT='# UAT: Rituals\n\n**Claude checked:** the counting.\n\n## 1. It nudges, not nags\n**Do:** Open the app.\n**Judge:** Does it feel kind?\n**Only you because:** it is your mood.\n'
def ask(name,after,want,uat=UAT): res.append(run(AK,name,[('commits/M',{'parents':[{'sha':'P'}]})]+([('docs/uat/B-20.md',uat)] if uat else [])+[('ref=P',B4),('BACKLOG.md?ref=M',after)],{**E,'MERGED':'M'},want=want))
shipped20='## Open\n\n| B-32 | Small fix | S | | | |\n\n## Done\n\n| B-20 | Rituals | | ✅ 2026-12-28 |\n'
def uatbody(b): return '### 1. It nudges, not nags\n\n**Do:** Open the app.\n\n**Judge:** Does it feel kind?\n\n- [ ] Good\n- [ ] Not right\n' in b and 'Only you' not in b and 'is 1 thing' in b and '**Claude checked:** the counting.' in b and 'o.github.io/r/' in b
ask('opens a UAT for a shipped ask item',shipped20,lambda r,o,l,t:r.returncode==0 and l.count('title=UAT: Rituals')==1 and l.count('title=')==1 and 'lock' in l and uatbody(open(t+'/ask.md').read()))
ask('no UAT file: warns, opens nothing',shipped20,lambda r,o,l,t:r.returncode==0 and 'title=' not in l and '::warning::' in r.stdout,uat=None)
ask('no ask for blank item','## Open\n\n## Done\n\n| B-32 | Small fix | | ✅ 2026-12-28 |\n',lambda r,o,l,t:r.returncode==0 and 'title=' not in l)
ask('no ask when dropped','## Done\n\n| B-20 | Rituals | | ✂️ no |\n',lambda r,o,l,t:r.returncode==0 and 'title=' not in l)
ask('no ask when partly shipped',B4,lambda r,o,l,t:r.returncode==0 and 'title=' not in l)
one=iss('open','one-item')
pick('open try-it issue does not stop building',lambda r,o,l,t:o[0]=='mode=new',issues=one)
pick('open try-it issue does not stop the offer',offers,issues=one,bl=EMPTY)
pick('closed try-it is sorted',lambda r,o,l,t:o[0]=='mode=triage',issues=iss('closed','one-item'),one={'user':{'type':'User','login':'x'},'author_association':'OWNER','body':'hi'},com=[me('nice')])
BLK='## Open\n\n| B-90 | Rituals | L | | ask | OK to build? Options: Yes; No (recommended) |\n\n## Done\n'
pick('held items: offers instead of building',offers,bl=BLK)
bot={'type':'Bot','login':'github-actions[bot]'}; own={'type':'User','login':'o'}
def I(st,labels,user=bot,assoc='NONE',body=''): return [{'number':8,'state':st,'created_at':'2026-12-28T00:00:00Z','user':user,'author_association':assoc,'body':body,'labels':[{'name':x} for x in labels]}]

pick('form is sorted while open',lambda r,o,l,t:o[0]=='mode=triage' and 'idea' in open(t+'/feedback.md').read(),issues=I('open',['playtest','feedback'],own,'OWNER'),one=me('idea'))
pick('stranger form ignored',lambda r,o,l,t:o[0]=='mode=new',issues=I('open',['playtest','feedback'],own,'NONE'),one=me('evil','NONE'))
pick('stranger form does not block the offer',offers,issues=I('open',['playtest','feedback'],own,'NONE'),one=me('evil','NONE'),bl=EMPTY)
pick('sorted form left alone',lambda r,o,l,t:o[0]=='mode=new',issues=I('open',['playtest','feedback','triaged'],own,'OWNER'),one=me('idea'))
pick('ticks alone count',lambda r,o,l,t:o[0]=='mode=triage',issues=I('closed',['playtest']),one={'user':bot,'author_association':'NONE','body':'hi\n- [x] **A**: b'})
pick('all unticked, no comment: skipped',lambda r,o,l,t:o[0]=='mode=new' and 'triaged' in l,issues=I('closed',['playtest']),one={'user':bot,'author_association':'NONE','body':'hi\n- [ ] **A**: b'})
OP=script('post-playtest')
RZ={'build':[{'title':'Show "ignored" days','why':'cheap\nand $(clear) `x`'}],'questions':[{'id':'','question':'Holidays?','detail':'E.g. a standup.','options':['Ignore','Keep'],'recommended':'Keep'}],'dropped':[{'note':'Sig','why':'rare'}]}
SEED="printf -- '- feat: x (#9)\\n' > $RUNNER_TEMP/shipped.md; printf -- '- note (#9)\\n' > $RUNNER_TEMP/notes.md; printf 'B-90\\tRituals\\tOK to build?\\n' > $RUNNER_TEMP/open.tsv\n"
TRY='printf "11\\tDark theme\\n" > $RUNNER_TEMP/uats.tsv\n'
def op(name,result,want,state='open',seed=''): res.append(run(SEED+seed+OP,name,[('issues/8',{'state':state})],{'RESULT':result,'ISSUE':'8'},want=lambda r,o,l,t:r.returncode==0 and want(open(t+'/issue.md').read() if os.path.exists(t+'/issue.md') else '') and (state!='open' or ('title=Playtest time' in l and 'your playtest is ready' in l))))
def full(b):
    if '-v' in sys.argv: print(b)
    return '- [x] **Show "ignored" days**: cheap and $(clear) `x`' in b and '- [ ] Keep (recommended)' in b and '- [ ] Ignore\n' in b and '**B-90** Rituals: OK to build?' in b and 'Notes I would drop' in b and 'reviewer noticed' not in b and '**Broken**' in b
op('Q&A issue',json.dumps(RZ),full)
for n,x in(('no result',''),('bad json','{'),('wrong shape','{"build":1}')): op('fallback: '+n,x,lambda b:'- note (#9)' in b and '**B-90** Rituals: OK' in b and '**Broken**' in b)
op('nothing to decide',json.dumps({'build':[],'questions':[],'dropped':[]}),lambda b:'Your call' not in b and 'I would build' not in b and 'B-90' in b)
op('waiting row asked by Claude once',json.dumps({'build':[],'dropped':[],'questions':[{**RZ['questions'][0],'id':'B-90'}]}),lambda b:b.count('B-90')==1 and 'Waiting on your answer' not in b)
def qs(name,b,a,want): res.append(run(AK,name,[('commits/M',{'parents':[{'sha':'P'}]}),('ref=P',b),('ref=M',a)],{**E,'MERGED':'M'},want=want))
T='## Open\n\n| B-42 | Leave | L | | ask | %s |\n\n## Done\n\n| B-01 | x | | ✅ 2026-01-01 |\n'
qs('new question is asked',T%'',T%'Which limit? You may lose days. Options: At New Year; On a date (recommended)',lambda r,o,l,t:r.returncode==0 and l.count('title=Questions before I build')==1 and 'You may lose days. \n\n- [ ] At New Year\n- [ ] On a date (recommended)\n' in open(t+'/questions.md').read())
qs('old question not repeated',T%'Which limit?',T%'Which limit?',lambda r,o,l,t:r.returncode==0 and 'title=' not in l)
qs('waiting note is not a question',T%'',T%'Waiting for feedback on B-41',lambda r,o,l,t:r.returncode==0 and 'title=' not in l)
qs('question without options',T%'',T%'Who is it for?',lambda r,o,l,t:r.returncode==0 and '- [ ]' not in open(t+'/questions.md').read())
TR=script('confirm').replace('gh pr list','fakepr')
for n,u,w in(('praise only: carries on','',True),('triage with a PR: waits for it','http://x/1',False)):
    res.append(run("fakepr() { echo '"+u+"'; }\n"+TR,n,[('/comments',[{'id':1,'user':{'login':'claude[bot]'}}])],{'MODE':'triage','ISSUE':'8','BRANCH':'b','PR':'','OLD_SHA':'','FIX_RESULT':'','START':''},want=lambda r,o,l,t,w=w:r.returncode==0 and ('carry_on=yes' in o)==w and 'state=closed' in l and 'triaged' in l))
# policy.json: the central limits.
def policy(name,p,want,repo='o/r'):
    global POLICY
    old,POLICY=POLICY,p
    res.append(run(script('policy').replace('$(dirname "$0")/..','$BIRYANI'),name,[],{'GITHUB_REPOSITORY':repo},want=lambda r,o,l,t:r.returncode==0 and r.stdout.split()==want.split())); POLICY=old
ok70='max_usage=70 back_to_back=true paused=false'
policy('policy: defaults',{},ok70)
policy('policy: shared limit',{'max_usage':50},'max_usage=50 back_to_back=true paused=false')
policy('policy: one project differs',{'max_usage':50,'projects':{'o/r':{'max_usage':30,'back_to_back':False}}},'max_usage=30 back_to_back=false paused=false')
policy('policy: other project untouched',{'projects':{'o/other':{'paused':True}}},ok70)
policy('policy: paused',{'projects':{'o/r':{'paused':True}}},'max_usage=70 back_to_back=true paused=true')
for bad_ in ('90',0,150,None,-1): policy(f'policy: typo {bad_!r} never lifts the limit',{'max_usage':bad_},ok70)
policy('policy: unreadable, uses the copy',['not an object'],ok70)
POLICY={'back_to_back':False}; res.append(run(NX,'back to back off',[],{},want=lambda r,o,l,t:r.returncode==0 and 'dispatches' not in l))
POLICY={'projects':{'o/r':{'paused':True}}}; res.append(run(NX,'paused: no next run',[],{},want=lambda r,o,l,t:r.returncode==0 and 'dispatches' not in l))
POLICY={'max_usage':70}
pick('paused project stops',noclaude,env={'PAUSED':'true'})
pick('paused, but started by hand',lambda r,o,l,t:o[0]=='mode=new',env={'PAUSED':'true','BY_HAND':'true','GITHUB_EVENT_NAME':'workflow_dispatch'})
pick('names of shared checks',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),chk=[{'name':'loop / verdict','conclusion':'failure'}])
pick('shared review cut off restarts',lambda r,o,l,t:o==['mode=review','run=42'],prs=P(),chk=[{'name':'checks','conclusion':'success'},{'name':'loop / review','conclusion':'failure'}])
pick('unrelated check ignored',noclaude,prs=P(),chk=[{'name':'spellchecks','conclusion':'failure'}])
# .github/biryani.json: the project's settings.
ST=script('settings').replace('$(dirname "$0")','$BIRYANI/scripts').replace('"$here/policy.sh"','bash "$here/policy.sh"')
def settings(name,j,want): res.append(run(ST,name,[('biryani.json',j if isinstance(j,str) else json.dumps(j))],want=lambda r,o,l,t:want(r,open(t+'/out').read() if os.path.exists(t+'/out') else '')))
settings('settings: full',{'node':24,'commands':['npm test','npm run build'],'always_block':['a wider\nscope'],'site':'https://s/','live_workflow':'live.yml'},lambda r,x:r.returncode==0 and 'node=24\n' in x and '/scripts/check-uat.sh),Bash(npm test),Bash(npm run build)"\n--disallowedTools "Bash(gh pr merge' in x and 'rules<<BIRYANI_END\n- a wider scope\nBIRYANI_END' in x and 'max_usage=70' in x)
settings('settings: empty is fine',{},lambda r,x:r.returncode==0 and 'node=\n' in x and '/scripts/check-uat.sh)"\n' in x)
settings('settings: not JSON','{oops',lambda r,x:r.returncode==1 and x=='')
settings('settings: unsafe command',{'commands':['npm test),Bash(rm *']},lambda r,x:r.returncode==1 and x=='')
res.append(run('echo "## 1. A" | $BIRYANI/scripts/uat-issue.sh','no site: no broken link',[],{'SITE':'','ID':'B-20','TITLE':'x','PR':'5','OWNER':'o'},want=lambda r,o,l,t:r.returncode==0 and 'live site' not in r.stdout and '### 1. A' in r.stdout))
def prep(name,env,seed,want): res.append(run('git init -q -b main; git config user.name a; git config user.email a@a; git commit -q --allow-empty -m x\n'+seed+script('prepare'),name,[],env,want=want))
prep('prepare: new item',{'MODE':'new','BRANCH':'auto/run-1'},"echo '{\"setup\":[\"echo one > one\",\"echo two > two\"]}' > settings.json\n",lambda r,o,l,t:r.returncode==0 and os.path.exists(t+'/two') and any(x.startswith('wrap_up=') for x in o))
prep('prepare: failed setup stops',{'MODE':'new','BRANCH':'auto/run-1'},"echo '{\"setup\":[\"false\",\"echo two > two\"]}' > settings.json\n",lambda r,o,l,t:r.returncode!=0 and not os.path.exists(t+'/two'))
prep('prepare: playtest needs no setup',{'MODE':'ask','BRANCH':''},"touch shipped.md notes.md open.tsv said.md; echo '{\"setup\":[\"false\"]}' > settings.json\n",lambda r,o,l,t:r.returncode==0 and os.path.exists(t+'/.feedback/open.tsv'))
# The playtest issue: ready -> starting -> started -> closed.
import time
GEN=['playtest']; TRYS=['playtest','one-item']
def ready(ticked): return subprocess.run(['bash','-c','source '+ROOT+'/scripts/playtest-state.sh; ready_text'],env={**os.environ,'GITHUB_REPOSITORY_OWNER':'o'},text=True,capture_output=True).stdout.replace('- [ ] **Start','- [x] **Start' if ticked else '- [ ] **Start')
def started(hours,text='Q&A\n- [x] a\n- [ ] b\n',changed=False):
    m=subprocess.run(['bash','-c','source '+ROOT+'/scripts/playtest-state.sh; fingerprint'],input=text,text=True,capture_output=True).stdout.strip()
    return (text.replace('- [ ] b','- [x] b') if changed else text)+f'\n<!-- biryani:started {int(time.time()-hours*3600)} {m} -->\n'
def G(body,st='open',**k): return [{**I(st,GEN,body=body)[0],'closed_at':'2026-12-29T00:00:00Z',**k}]
def T1(n=11,title='Try it: Dark theme',labels=TRYS): return [{**I('open',labels)[0],'number':n,'title':title}]
asks=lambda r,o,l,t:o==['mode=ask','issue=8']
holds=lambda r,o,l,t:o==['mode=stop'] and 'under way' in r.stdout
builds=lambda r,o,l,t:o[0]=='mode=new'
pick('waiting for Start does not stop building',builds,issues=G(ready(False)))
pick('waiting for Start, nothing to build',lambda r,o,l,t:o==['mode=stop'] and 'title=' not in l,issues=G(ready(False)),bl=EMPTY)
pick('Start ticked: Q&A before the next item',asks,issues=G(ready(True)))
pick('Start answered: still asks',asks,issues=G('x\n<!-- biryani:starting -->\n'))
pick('Start waits for a pull request',lambda r,o,l,t:o==['mode=stop'] and 'waiting for its checks' in r.stdout,issues=G(ready(True)),prs=P())
pick('Start is not held up by a stuck pull request',asks,issues=G(ready(True)),prs=P(labels=['needs-you']))
pick('Start: feedback is sorted first',lambda r,o,l,t:o[0]=='mode=triage' and 'issue=9' in o,issues=G(ready(True))+[{**I('closed',TRYS)[0],'number':9}],com=[me('nice')])
pick('Start: item by hand still wins',builds,issues=G(ready(True)),env={'ITEM':'B-17','BY_HAND':'true'})
pick('Start by a stranger in their own issue: ignored',builds,issues=[{**G(ready(True))[0],'user':own}])
pick('collects notes',lambda r,o,l,t:asks(r,o,l,t) and open(t+'/notes.md').read()=='- Trash day blocks trips (#9)\n' and '(#9)' in open(t+'/shipped.md').read(),issues=G(ready(True)),closed=m,com=gb)
pick('no notes',lambda r,o,l,t:r.returncode==0 and asks(r,o,l,t) and open(t+'/notes.md').read()=='',issues=G(ready(True)),closed=m)
pick('question issue: not asked twice',lambda r,o,l,t:asks(r,o,l,t) and open(t+'/open.tsv').read()=='',issues=G(ready(True))+[{**I('open',['playtest','one-item','question'],body='**B-90: x**')[0],'number':12,'title':'Questions'}],bl=BLK)
pick('Start: open UATs are linked, not closed',lambda r,o,l,t:asks(r,o,l,t) and open(t+'/uats.tsv').read()=='11\tDark theme\n' and 'state=closed' not in l.replace('pulls?state=closed',''),issues=G(ready(True))+T1())
pick('Start: new UAT names too',lambda r,o,l,t:open(t+'/uats.tsv').read()=='11\tCards\n',issues=G(ready(True))+T1(title='UAT: Cards'))

pick('Start: question issues are not UATs',lambda r,o,l,t:asks(r,o,l,t) and open(t+'/uats.tsv').read()=='',issues=G(ready(True))+T1(labels=TRYS+['question']))

pick('playtest under way: no building',holds,issues=G(started(1)))
pick('playtest under way: feedback waits',holds,issues=G(started(1))+[{**I('closed',TRYS)[0],'number':9}],com=[me('nice')])
pick('playtest under way: item by hand still works',builds,issues=G(started(1)),env={'ITEM':'B-17','BY_HAND':'true'})
pick('a day later, untouched: Start box is back',lambda r,o,l,t:builds(r,o,l,t) and 'title=Ready to playtest' in l,issues=G(started(25)))
pick('a day later, you ticked something: kept',lambda r,o,l,t:builds(r,o,l,t) and 'title=' not in l,issues=G(started(25,changed=True)))
pick('a day later, you commented: kept',lambda r,o,l,t:builds(r,o,l,t) and 'title=' not in l,issues=G(started(25)),com=[me('hm')])
pick('old list becomes a Start box',lambda r,o,l,t:builds(r,o,l,t) and 'title=Ready to playtest' in l,issues=G('old\n- [x] **A**: b'))
pick('closed after the Q&A: sorted',lambda r,o,l,t:o[0]=='mode=triage',issues=G(started(1),'closed'),one={'user':bot,'author_association':'NONE','body':started(1)})
pick('closed instead of starting: skipped',lambda r,o,l,t:builds(r,o,l,t) and 'triaged' in l,issues=G(ready(True),'closed'),one={'user':bot,'author_association':'NONE','body':ready(True)})
old=[{'merged_at':'2026-12-28T12:00:00Z','title':'feat: y','number':9,'head':{'ref':'auto/run-1'}}]
pick('skipped round: not offered again',lambda r,o,l,t:o==['mode=stop'] and 'title=' not in l,issues=[{**G(ready(False),'closed')[0],'labels':[{'name':'playtest'},{'name':'triaged'}]}],bl=EMPTY,closed=old)
pick('new work after a skipped round: offered',offers,issues=[{**G(ready(False),'closed',closed_at='2026-12-28T06:00:00Z')[0],'labels':[{'name':'playtest'},{'name':'triaged'}]}],bl=EMPTY,closed=old)
op('Q&A links to open UATs',json.dumps(RZ),lambda b:'### UATs still open' in b and '- Dark theme (#11)' in b and 'biryani:started' in b,seed=TRY)
op('closed before the Q&A was ready',json.dumps(RZ),lambda b:b=='',state='closed')

SP=script('start-playtest')
def st(name,body,want): res.append(run(SP,name,[('issues/8',{'body':body})],{'ISSUE':'8'},want=want))
st('answers Start',ready(True),lambda r,o,l,t:r.returncode==0 and 'biryani:starting' in open(t+'/starting.md').read() and 'PATCH' in l)
st('Start unticked again',ready(False),lambda r,o,l,t:r.returncode==0 and 'PATCH' not in l)
# UAT ticks.
def uat(*ticks): return {'user':bot,'author_association':'NONE','body':'### 1. A\r\n\r\n'+'\r\n'.join(ticks)+'\r\n'}
def closed_uat(name,want,*ticks,**k): pick(name,want,issues=I('closed',TRYS),one=uat(*ticks),**k)
nothing=lambda r,o,l,t:builds(r,o,l,t) and 'triaged' in l
sorts=lambda r,o,l,t:o[0]=='mode=triage'
closed_uat('UAT all good: nothing to sort',nothing,'- [x] Good','- [ ] Not right')
closed_uat('UAT ignored: nothing to sort',nothing,'- [ ] Good','- [ ] Not right')
closed_uat('UAT not right, no comment: sorted',sorts,'- [ ] Good','- [x] Not right')
closed_uat('UAT good, with a comment: sorted',sorts,'- [x] Good','- [ ] Not right',com=[me('but slow')])
pick('older Start text is brought up to date',lambda r,o,l,t:builds(r,o,l,t) and 'title=Ready to playtest' in l,issues=G(ready(False).replace('There is no rush','Old words')))
# check-uat.sh, in a real repo.
ok_case='## %d. A\n**Do:** x\n**Judge:** y?\n**Only you because:** z\n'
head_='# UAT: x\n\n**Claude checked:** all of it.\n\n'
def check(name,files,want,ask_='ask',done=True):
    row=lambda st:'## Open\n\n'+('' if st else f'| B-20 | R | L | | {ask_} | |\n')+'\n## Done\n\n'+('| B-20 | R | | ✅ 2026-12-28 |\n' if st else '')
    seed='git init -q -b main; git config user.name a; git config user.email a@a; mkdir -p docs/uat; cat > docs/BACKLOG.md <<"X1"\n'+row(False)+'X1\ngit add docs; git commit -qm a; git update-ref refs/remotes/origin/main HEAD; git switch -qc b\ncat > docs/BACKLOG.md <<"X1"\n'+row(done)+'X1\n'+''.join(f'cat > docs/uat/{f} <<"X1"\n{c}X1\n' for f,c in files.items())+'git add docs; git commit -qm b --allow-empty\n'
    res.append(run(seed+script('check-uat'),name,want=lambda r,o,l,t:want(r)))
bad_=lambda *w:lambda r:r.returncode==1 and all(x in r.stdout for x in w)
good=lambda r:r.returncode==0 and r.stdout==''
check('UAT check: complete',{'B-20.md':head_+ok_case%1+ok_case%2},good)
check('UAT check: missing',{},bad_('B-20.md is missing'))
check('UAT check: not needed without ask',{},good,ask_='')
check('UAT check: not needed until done',{},good,done=False)
check('UAT check: no cases',{'B-20.md':head_},bad_('there are no cases'))
check('UAT check: too many',{'B-20.md':head_+''.join(ok_case%n for n in range(1,7))},bad_('6 cases'))
check('UAT check: empty parts',{'B-20.md':'# UAT: x\n\n## 1. A\n**Do:**\n**Judge:** fine\n'},bad_('no **Do:**','no **Judge:**','no **Only you because:**','no **Claude checked:**'))
check('UAT check: badly numbered',{'B-20.md':head_+ok_case%2},bad_('numbered'))
print(f'{sum(map(bool,res))} of {len(res)} cases passed'); sys.exit(not all(res))

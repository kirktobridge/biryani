"""Runs the real scripts against a stand-in for GitHub. No network, no Claude.

  python3 tests/test_scripts.py        all cases
  python3 tests/test_scripts.py -v     also prints an example playtest issue
  python3 tests/test_scripts.py -k X   only runs the scripts in cases with X in their name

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
    r={'number':99,'html_url':'https://github.com/o/r/pull/99'}
else:
    for k,v in d['get']:
        if k in url: r=v; break
    else: sys.exit('no fixture '+url)
if '--allow-escape-sequences' in a and os.environ.get('OLD_GH'): sys.exit('unknown flag: --allow-escape-sequences')
if isinstance(r,str):
    # What gh on GitHub's machines does since late 2026.
    if chr(27) in r and '--allow-escape-sequences' not in a and not os.environ.get('OLD_GH'): sys.exit('the response contains terminal escape sequences; pass --allow-escape-sequences to output it anyway')
    print(r,end=''); sys.exit()
if jq: sys.exit(subprocess.run(['jq','-r',jq],input=json.dumps(r),text=True).returncode)
print(json.dumps(r))
'''
BL='## Open\n\n| ID | Title | Size | Plan | Feedback | Needs you |\n|--|--|--|--|--|--|\n| B-17 | Trips | S | | | |\n| B-20 | Rituals | L | | ask | |\n\n## Done\n\n| B-01 | x | | ✅ 2026-01-01 |\n'
EMPTY='## Open\n\n| ID | T |\n|--|--|\n\n## Done\n\n| B-01 | x | | ✅ 2026-01-01 |\n'
BLOCK='## Open\n\n| B-40 | Colour picker | S | | Which colours? |\n\n## Done\n'
def me(b,assoc='OWNER',t='User'): return {'user':{'type':t,'login':'x'},'author_association':assoc,'body':b}
def P(state='clean',labels=()): return [{'number':5,'head':{'ref':'auto/run-1','sha':'s','repo':{'full_name':'o/r'}},'base':{'repo':{'full_name':'o/r'}},'mergeable_state':state,'labels':[{'name':l} for l in labels]}]
POLICY={'max_usage':70,'back_to_back':True,'projects':{}}
ONLY=sys.argv[sys.argv.index('-k')+1] if '-k' in sys.argv else ''
def run(code,name,get=(),env={},refuse=False,want=None):
    if ONLY not in name: return None
    t=tempfile.mkdtemp(); open(t+'/gh','w').write(FAKE); os.chmod(t+'/gh',0o755)
    os.makedirs(t+'/biryani'); subprocess.run(['cp','-r']+[ROOT+'/'+x for x in ('scripts','prompts','policy.json','synced','templates')]+[t+'/biryani'],check=True); json.dump(POLICY,open(t+'/policy.json','w'))
    json.dump({'get':list(get),'refuse':refuse},open(t+'/fix','w')); open(t+'/log','w')
    e={**os.environ,'PATH':t+':'+os.environ['PATH'],'FIX':t+'/fix','LOG':t+'/log','RUNNER_TEMP':t,'BIRYANI':t+'/biryani','REVIEW_WORKFLOW':'pr.yml','BUILD_WORKFLOW':'build-next.yml','PAUSED':'false','SITE':'https://o.github.io/r/','NOTE':'Keep it public-safe.','SHARED_REPO':'x/y','PROJECT_URL':'/nowhere','WAIT':'0','POLICY_URL':'file://'+t+'/policy.json','GITHUB_OUTPUT':t+'/out','GITHUB_STEP_SUMMARY':t+'/sum','GITHUB_REPOSITORY':'o/r','GITHUB_REPOSITORY_OWNER':'o','GITHUB_RUN_ID':'77','GITHUB_EVENT_NAME':'schedule','BY_HAND':'false','MAX_ROUNDS':'4','MINUTES':'50','MAX_SHIFTS':'6','ITEM':'',**env}
    r=subprocess.run(['bash','-e','-c',code],env=e,cwd=t,text=True,capture_output=True)
    out=open(t+'/out').read().split() if os.path.exists(t+'/out') else []
    ok=want(r,out,open(t+'/log').read(),t); print('ok  ' if ok else 'FAIL',name,out,r.stdout.strip()[-110:].replace('\n',' / '),'' if ok else r.stderr)
    return ok
S=script('decide'); res=[]
def pick(name,want,held=0,stuck=[],wip=[],wipprs=[],shifts=[],prc=[],attempt=1,latest=('completed','failure'),events=[],runs=None,prs=[],info=None,chk=[],rounds=1,issues=[],one={},com=[],bl=BL,closed=[],**k):
    g=[('pulls?state=open',prs),('pulls?state=closed',closed),('pulls/5/commits',[{'sha':a,'commit':{'message':b}} for a,b in prc]),('state=all&head',wipprs),('matching-refs',wip),('compare/',{'commits':[{'commit':{'message':m}} for m in shifts]}),('head_sha=',{'workflow_runs':[{'id':42,'run_attempt':attempt,'status':latest[0],'conclusion':latest[1]}]}),('pulls/5',info or (prs[0] if prs else {})),('check-runs',{'check_runs':chk}),('issues/5/events',events),('pr.yml/runs',{'workflow_runs':runs if runs is not None else [{'conclusion':'failure'}]*rounds+[{'conclusion':'action_required'}]*held}),('needs-you&state',stuck),('issues?labels',issues),('/comments',com),('issues/',one),('contents/',bl)]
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
LAND=lambda *codes:"printf '#!/bin/bash\\nn=$(cat n 2>/dev/null || echo 0); echo $((n+1)) > n; set -- "+' '.join(map(str,codes))+"; shift $n; echo \"$UNTESTED\" >> landed; echo abc; exit $1' > $BIRYANI/scripts/land.sh\necho '{\"checks\":[\"npm test\"]}' > settings.json\n"
landed=lambda r,o,l,t:r.returncode==0 and o==['sha=abc'] and 'assignees' not in l and 'DELETE' in l and open(t+'/landed').read()=='\n'
handed=lambda r,o,l,t:r.returncode==0 and 'assignees' in l and 'sha=abc' not in o
notried=lambda *a:handed(*a) and not os.path.exists(a[3]+'/landed')
def merges(name,files,want,code=0,**env): res.append(run(LAND(*(code if isinstance(code,tuple) else (code,)))+M,name,f(*files)+[('pulls/5',{'merged':True})],{**E,**env},want=want))
merges('merge ok',['src/a.ts','docs/BACKLOG.md'],landed)
merges('merge guarded',['src/a.ts','.github/workflows/x.yml'],notried)
merges('merge guarded CLAUDE.md',['CLAUDE.md'],notried)
merges('idea: backlog and plan merge',['docs/BACKLOG.md','docs/plans/plan-3-x.md'],landed,BRANCH='auto/idea-x')
def idea_by(name,commits,want,also=()):
    """commits: who made it, and what it changed"""
    files=[x for _,c in commits for x in c]+list(also)
    res.append(run(LAND(0)+M,name,[(f'/commits/c{n}',{'files':[{'filename':x} for x in c]}) for n,(_,c) in enumerate(commits)]+[('pulls/5/commits',[{'sha':f'c{n}','author':w and {'login':w}} for n,(w,_) in enumerate(commits)])]+f(*files)+[('pulls/5',{'merged':True})],{**E,'BRANCH':'auto/idea-x'},want=want))
BOT='github-actions[bot]'; PLAN=['docs/backlog/new-a.md','docs/plans/a.md']
idea_by('idea: code is handed over',[('claude',PLAN+['src/a.ts'])],notried)
idea_by('idea: code from someone GitHub does not know is handed over',[(None,PLAN+['src/a.ts'])],notried)
idea_by('idea: other docs are handed over',[('claude',['docs/VISION.md'])],notried)
idea_by("idea: the loop's own fix to a test merges",[('claude',PLAN),(BOT,['tests/a.test.ts'])],landed)
idea_by("idea: code from the chat next to a fix is handed over",[('claude',PLAN),(BOT,['tests/a.test.ts']),('claude',['src/a.ts'])],notried)
idea_by("idea: a fix to Claude's own rules is handed over",[('claude',PLAN),(BOT,['.github/workflows/x.yml'])],notried)
merges('merge refused',['src/a.ts'],handed,1)
merges('merge off',['src/a.ts'],notried,AUTO_MERGE='false')
merges('merge: a clash goes back to Claude, not to you',['src/a.ts'],lambda r,o,l,t:r.returncode==0 and o==[] and 'biryani:send-back s -->' in l and 'assignees' not in l,2)
merges('merge: main moved, so the next run checks again',['src/a.ts'],lambda r,o,l,t:r.returncode==0 and o==[] and 'biryani:recheck s -->' in l and 'assignees' not in l and open(t+'/landed').read()=='\n',3)
res.append(run(LAND(3,0)+"echo '{}' > settings.json\n"+M,'merge: main moved, no list of checks: lands like before, and says so',f('a')+[('pulls/5',{'merged':True})],E,want=lambda r,o,l,t:o==['sha=abc'] and '::warning::main has moved' in r.stdout and open(t+'/landed').read()=='\nok\n'))
V=V_POST=script('post-review')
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
PASSED=[{'name':n,'conclusion':'success'} for n in('checks','review','verdict')]
MK=lambda what,sha='s',who='github-actions[bot]':{'user':{'login':who,'type':'Bot'},'body':f'x\n<!-- biryani:{what} {sha} -->'}
pick('passed but main moved: checks again',lambda r,o,l,t:o==['mode=recheck','pr=5','branch=auto/run-1','sha=s'],prs=P(),chk=PASSED,com=[MK('recheck')])
pick('checked again and failed: fix',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),chk=PASSED,com=[MK('recheck'),MK('send-back')])
pick('sent back, then something new was pushed: waits',noclaude,prs=P(),chk=PASSED,com=[MK('send-back','old')])
pick('the same mark from someone else: ignored',noclaude,prs=P(),chk=PASSED,com=[MK('recheck',who='evil')])
pick('main moved, and a conflict since: fix',lambda r,o,l,t:o[0]=='mode=fix',prs=P('dirty'),chk=PASSED,com=[MK('recheck')])
pick('review fails 4x -> fix',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),chk=rv,attempt=4)

# Checks that never finished, or never started, must not hold up the loop without a word.
CH=lambda c,n='checks':[{'name':n,'conclusion':c}]
again_=lambda r,o,l,t:o==['mode=review','run=42']
quiet=lambda r,o,l,t:o==['mode=stop'] and 'labels[]=needs-you' not in l
told=lambda r,o,l,t:o==['mode=stop'] and 'labels[]=needs-you' in l and 'body=@o, this needs you' in l
OLD=[{**P()[0],'updated_at':'2020-01-01T00:00:00Z'}]
pick('checks cancelled: restarted',again_,prs=P(),chk=CH('cancelled'),latest=('completed','cancelled'))
pick('checks timed out: restarted',again_,prs=P(),chk=CH('timed_out'))
pick('verdict cancelled: restarted',again_,prs=P(),chk=CH('success')+CH('cancelled','loop / verdict'))
pick('checks cancelled, a newer run is busy: waits',quiet,prs=P(),chk=CH('cancelled')+CH(None),latest=('in_progress',None))
pick('checks cancelled, a newer run passed: waits',quiet,prs=P(),chk=CH('cancelled')+CH('success'),latest=('completed','success'))
pick('checks never started: says so',told,prs=OLD)
pick('checks not started yet: waits',quiet,prs=[{**P()[0],'updated_at':'2999-01-01T00:00:00Z'}])
pick('passed long ago, waiting for a merge: no label',quiet,prs=OLD,chk=CH('success'))
WIP=[('s','wip: unfinished fix (run 1)')]
pick('approved saved fix, checks busy: left alone',quiet,prs=P(),prc=WIP,chk=CH(None))
pick('approved saved fix, checks failed: fixed',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),prc=WIP,chk=CH('failure'))
# Removing the label is a fresh start.
RM=[{'event':'unlabeled','label':{'name':'needs-you'},'created_at':'2026-12-29T12:00:00Z'}]
def R(*at): return [{'conclusion':'failure','created_at':a,'head_sha':'h%d'%i} for i,a in enumerate(at)]
B4_=('2026-12-29T08:00:00Z','2026-12-29T09:00:00Z','2026-12-29T10:00:00Z','2026-12-29T11:00:00Z')
pick('4 rounds, then the label removed: tries again',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),chk=bad,runs=R(*B4_),events=RM)
pick('4 rounds, another label removed: still stuck',told,prs=P(),chk=bad,runs=R(*B4_),events=[{**RM[0],'label':{'name':'x'}}])
pick('4 more rounds after that: stuck again, with a comment',told,prs=P(),chk=bad,runs=R(*[a.replace('12-29','12-30') for a in B4_]),events=RM)
pick('a saved fix and its approved run are one round',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),chk=bad,prc=WIP,runs=R(*B4_[:2])+[{'conclusion':'failure','created_at':B4_[3],'head_sha':'s'}])

pick('held runs are not rounds',lambda r,o,l,t:o[0]=='mode=fix',prs=P(),chk=bad,rounds=2,held=3)
for m_,ok_ in (('08',1),('51',0),('0',0),('5;x',0)): pick('minutes '+m_,lambda r,o,l,t,ok_=ok_:(r.returncode==0)==bool(ok_),env={'MINUTES':m_})
gb=[{'user':{'type':'Bot','login':'github-actions[bot]'},'author_association':'NONE','body':'old'},{'user':{'type':'Bot','login':'github-actions[bot]'},'author_association':'NONE','body':'ok\n<!-- follow-ups -->\n- Trash day blocks trips (#9)'}]


G=script('check-usage')
def usage(code,name,st,f,w,want,get=(),**env):
    pre=f"printf '#!/bin/bash\\necho status={st}\\necho five_hour={f}\\necho week={w}\\n' > $BIRYANI/scripts/claude-usage.sh\n"
    res.append(run(pre+code,name,get,{'MODE':'new','MAX_USAGE':'70','RUN_URL':'u',**env},want=want))
go=lambda r,o,l,t:o==['mode=new']; no=lambda r,o,l,t:r.returncode==0 and o==['mode=stop']
usage(G,'16/14','allowed',16,14,go); usage(G,'69/69','allowed',69,69,go); usage(G,'70/1','allowed',70,1,no); usage(G,'1/85','allowed_warning',1,85,no)
usage(G,'rejected','rejected',100,5,no); usage(G,'warning no pct','allowed_warning','','',no)
usage(G,'manual 90','allowed',90,5,go,GITHUB_EVENT_NAME='workflow_dispatch',BY_HAND='true'); usage(G,'manual rejected','rejected',100,5,no,GITHUB_EVENT_NAME='workflow_dispatch',BY_HAND='true')
# The home server's reading (USAGE_READING), and when it doesn't count. The stand-in for Claude says 42%.
import time
CU="mkdir -p claude-usage/node_modules/.bin; cat > claude-usage/node_modules/.bin/claude <<'X'\n#!/bin/bash\ntouch asked; echo '"+json.dumps({'type':'rate_limit_event','rate_limit_info':{'status':'allowed','unifiedWindows':{'five_hour':{'utilization':.42},'seven_day':{'utilization':.42}}}})+"'\nX\nchmod +x claude-usage/node_modules/.bin/claude\n"+script('claude-usage')
def reading(name,value,*want): res.append(run(CU,'usage: '+name,[],{'USAGE_READING':value},want=lambda r,o,l,t:r.stdout.split()==list(want) and os.path.exists(t+'/claude-usage/empty/asked')==(want[0]=='read_by=claude')))
asked=('read_by=claude','status=allowed','five_hour=42','week=42'); at=lambda ago:f'at={int(time.time())-ago}'
reading("the server's, for free",f'five_hour=12 week=34 {at(240)}','read_by=server','status=allowed','five_hour=12','week=34')
reading("the server's, limit reached",f'five_hour=100 week=34 {at(10)}','read_by=server','status=rejected','five_hour=100','week=34')
reading('none from the server: asks Claude','',*asked)
for n_,v_ in (('too old',f'five_hour=1 week=1 {at(1000)}'),('from the future',f'five_hour=1 week=1 {at(-9999)}'),('half',f'five_hour=1 {at(1)}'),('nonsense','$(touch /tmp/x)')): reading(n_+': asks Claude',v_,*asked)

# No reading: automatic runs skip, and the owner hears about it the second time.
NR=lambda *a:[('labels=no-usage-reading',list(a))]
usage(G,'no reading: skips, leaves an issue',"unknown",'','',lambda r,o,l,t:no(r,o,l,t) and 'title=Claude usage could not be read' in l and 'assignees[]' not in l and '@o' not in l,NR())
usage(G,'no reading twice: skips and tells the owner','unknown','','',lambda r,o,l,t:no(r,o,l,t) and 'issues/6/comments' in l and '@o, it failed again' in l and 'assignees[]=o' in l and 'title=' not in l,NR({'number':6,'assignees':[]}))
usage(G,'no reading, already told: skips quietly','unknown','','',lambda r,o,l,t:no(r,o,l,t) and l.count('\n')==1,NR({'number':6,'assignees':[{'login':'o'}]}))
usage(G,'a reading again: closes the issue','allowed',5,5,lambda r,o,l,t:go(r,o,l,t) and 'PATCH repos/o/r/issues/6 -f state=closed' in l,NR({'number':6,'assignees':[]}))
usage(G,'allowed, but no percentages: skips','allowed','','',no,NR())
usage(G,'no reading, by hand: goes ahead','unknown','','',lambda r,o,l,t:go(r,o,l,t) and '::warning::' in r.stdout and l=='',BY_HAND='true')
usage(G,'no reading: a cut-off review waits too','unknown','','',lambda r,o,l,t:no(r,o,l,t) and 'rerun' not in l,NR(),MODE='review',REVIEW_RUN='42')
usage(G,'no reading, and GitHub refuses: still skips cleanly','unknown','','',no)
usage(G,'a warning is a reading: closes the issue','allowed_warning','','',lambda r,o,l,t:no(r,o,l,t) and 'state=closed' in l,NR({'number':6,'assignees':[]}))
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
usage(G.replace('gh api -X POST "repos/$GITHUB_REPOSITORY/actions/runs/$REVIEW_RUN/rerun-failed-jobs" --silent','false'),'restart: nothing failed, so all of it','allowed',1,1,lambda r,o,l,t:o==['mode=stop'] and '/rerun --silent' in l,MODE='review',REVIEW_RUN='42')
usage(G,'checking again needs no usage','rejected',100,100,lambda r,o,l,t:o==['mode=recheck'],MODE='recheck')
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
# After a fix, the pull request can still name the old commit for a moment (Scheddy #146).
def fixed(name,do,want,result='success',before='',subject=None):
    d=tempfile.mkdtemp(); q=lambda c:subprocess.run(['bash','-ec',c],cwd=d,text=True,capture_output=True,check=True).stdout.strip()
    q('git init -q --bare r.git -b main; git clone -q r.git w; cd w; git config user.name a; git config user.email a@a; git switch -qc auto/run-1; echo 1 > a; git add -A; git commit -qm part1; git push -q origin HEAD')
    old=q('git -C w rev-parse HEAD'); q('cd w; '+(before or 'true')); start=q('git -C w rev-parse HEAD'); q('cd w; '+do)
    pre=f'cd {d}/w; export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.{d}/r.git.insteadOf GIT_CONFIG_VALUE_0=https://github.com/o/r.git;'
    e={'MODE':'fix','BRANCH':'auto/run-1','START':start,'GH_TOKEN':'t','PR':'5','OLD_SHA':old,'FIX_RESULT':result}
    res.append(run(pre+'\n('+SV+'\n)\n'+(f'rm -rf {d}/r.git\n' if want is broken else '')+CF,name,[('pulls/5',{'head':{'sha':old}})],e,want=lambda *a:want(*a) and (subject is None or q('git -C r.git log -1 --format=%s auto/run-1')==subject)))
moved=lambda r,o,l,t:r.returncode==0 and 'needs-you' not in l and 'assignees' not in l
stuck_=lambda r,o,l,t:r.returncode==0 and 'labels[]=needs-you' in l and 'assignees' in l and 'changed nothing' in l
broken=lambda r,o,l,t:r.returncode!=0 and 'needs-you' not in l
fixed('fix saved by the script, pull request lags: no label','echo n > new; git add -A; git commit -qm done',moved)
fixed('fix pushed by Claude, pull request lags: no label','echo n > new; git add -A; git commit -qm done; git push -q origin HEAD',moved)
fixed('fix: an empty commit to start the checks: no label','git commit -q --allow-empty -m again; git push -q origin HEAD',moved)
fixed('fix: an empty commit that was not pushed is saved: no label','git commit -q --allow-empty -m again',lambda *a:moved(*a) and 'saved=yes' in a[1],subject='wip: unfinished fix (run 77)')
fixed('fix pushed, a stray file is left out','echo n > new; git add -A; git commit -qm done; git push -q origin HEAD; echo j > stray',lambda *a:moved(*a) and a[1]==[] and 'Left out of the fix: stray' in a[0].stdout,subject='done')
fixed('fix pushed, then cut off: the rest is saved','echo n > new; git add -A; git commit -qm part; git push -q origin HEAD; echo j > more',moved,result='failure',subject='wip: unfinished fix (run 77)')
fixed('fix pushed, a tracked change is left: saved','echo n > new; git add -A; git commit -qm part; git push -q origin HEAD; echo 2 > a',moved,subject='wip: unfinished fix (run 77)')
res.append(run("""echo '[{"permission_denials":[{"tool_input":{"command":"git push | tail"}}]}]' > claude-execution-output.json; git() { echo "new refs/heads/b"; }
"""+CF,'fix: says which command was refused',[],{'MODE':'fix','PR':'5','BRANCH':'b','OLD_SHA':'old','GH_TOKEN':'t','FIX_RESULT':'success'},want=lambda r,o,l,t:r.returncode==0 and 'Refused: git push | tail' in r.stdout and 'needs-you' not in l))
fixed('fix changed nothing: label','true',stuck_)
fixed('fix changed nothing after main was merged in: label','true',stuck_,before='git commit -q --allow-empty -m merge')
fixed('fix cut off before a change: fails, no label','true',lambda r,o,l,t:r.returncode==1 and 'cut off' in r.stdout and 'needs-you' not in l,result='failure')
fixed('fix: git can\'t tell: fails, no label','echo n > new',broken)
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
# The links that open a chat. They need the issue's number, so they are added once it exists.
from urllib.parse import unquote
import re
def links(b): return [(n,unquote(u)) for n,u in re.findall(r'\[([^]]+)\]\((https://claude\.ai/code\?[^)\s]*)\)',b)]
def talks(b,*parts):
    x=links(b); return len(x)==len(parts) and all(f'Talk my feedback on {p}issue #99 in o/r through' in u and 'repositories=o/r,kirktobridge/biryani&prompt=' in u and 'auto/idea- branch' in u and u.endswith('What I noticed: ') for p,(_,u) in zip(parts,x))
ask('talk: a link for each case, and one for the whole UAT',shipped20,lambda r,o,l,t:'-X PATCH repos/o/r/issues/99' in l and talks(open(t+'/ask.md').read(),'case 1 of ','case 2 of ',''),uat=UAT+'\n## 2. It fits\n**Do:** Look.\n**Judge:** Does it?\n')
askq=lambda name,want: ask(name,B4.replace('| Q? |','| Which one? Options: red; blue |').replace('| S | | | |','| S | | | Now? |'),want)
askq('talk: a link for each question, and one for all',lambda r,o,l,t:r.returncode==0 and 'title=Questions before I build' in l and '- [ ] red\n- [ ] blue\n' in open(t+'/questions.md').read() and talks(open(t+'/questions.md').read(),'B-32 in ','B-19 in ',''))
res.append(run('echo "## 1. A" | $BIRYANI/scripts/uat-issue.sh','talk: no links without a number',[],{'ID':'B-20','TITLE':'x','PR':'5','OWNER':'o'},want=lambda r,o,l,t:r.returncode==0 and 'claude.ai' not in r.stdout and 'Comment with whatever you noticed. For a "Not right"' in r.stdout))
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
# Sorting feedback only counts when a script saw it happen, whatever Claude says.
TR=script('confirm').replace('gh pr list','fakepr')
SORTED=[{'id':2,'user':{'type':'Bot','login':'claude[bot]'},'body':'- all good\n\n<!-- biryani:sorted 77 -->'}]
CLAIMS=[{'id':1,'user':{'type':'Bot','login':'claude[bot]'},'body':'Recorded in the plan. Note: the push needs approval, so there is no pull request yet.'}]
def triaged(name,url,com,do,want):
    seed="git init -q -b main; git config user.name a; git config user.email a@a; mkdir docs; echo 1 > docs/BACKLOG.md; echo 1 > code; git add docs code; git commit -qm x; export START=$(git rev-parse HEAD)\n"
    res.append(run(seed+do+"\nfakepr() { echo '"+url+"'; }\n"+TR,name,[('/comments',com)],{'MODE':'triage','ISSUE':'8','BRANCH':'b','PR':'','OLD_SHA':'','FIX_RESULT':''},want=want))
def counts(carry,reply=False): return lambda r,o,l,t:r.returncode==0 and ('carry_on=yes' in o)==carry and 'state=closed' in l and 'labels[]=triaged' in l and ('body=Your feedback is sorted' in l)==reply
def again(r,o,l,t): return r.returncode==1 and 'will be sorted again' in r.stdout and 'triaged' not in l and 'state=closed' not in l and o==[]
CHANGE='echo 2 > docs/BACKLOG.md; '
triaged('triage: praise only, carries on','',SORTED,'true',counts(True))
triaged('triage: a pull request, waits for it','http://x/1',SORTED,CHANGE+'git commit -qam y',counts(False))
triaged('triage: a pull request without a reply gets one','http://x/1',[],CHANGE+'git commit -qam y',counts(False,True))
triaged("triage: Claude says so, but nothing was pushed (Scheddy #109)",'',CLAIMS,CHANGE+'git commit -qam y',again)
triaged('triage: Claude says so, and changed nothing','',CLAIMS,'true',again)
triaged('triage: no word at all','',[],'true',again)
triaged('triage: marked, but the change is still here','',SORTED,CHANGE+'git commit -qam y',again)
triaged('triage: marked, but not committed','',SORTED,CHANGE,again)
triaged('triage: marked, but a new plan is left','',SORTED,'echo p > docs/plan.md',again)
triaged('triage: changes outside docs/ are no reason to repeat it','',SORTED,'echo 2 > code',counts(True))
triaged("triage: an earlier run's mark doesn't count",'',[{**SORTED[0],'body':'<!-- biryani:sorted 76 -->'}],'true',again)
triaged("triage: someone else's mark doesn't count",'',[{**SORTED[0],'user':{'type':'User','login':'x'}}],'true',again)
triaged('triage: says which command was refused','',CLAIMS,"""echo '[{"type":"result","permission_denials":[{"tool_name":"Bash","tool_input":{"command":"cd x &&\\n git push"}},{"tool_name":"Edit","tool_input":{}}]}]' > claude-execution-output.json""",lambda r,o,l,t:again(r,o,l,t) and r.stdout.count('Refused:')==1 and 'Refused: cd x && git push' in r.stdout)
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
policy('policy: unreadable, uses the copy',['not an object'],ok70.replace('70',str(json.load(open(ROOT+'/policy.json'))['max_usage'])))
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
settings('settings: Claude may compare the screens, if there are any',{'screens':'v.cjs','commands':['npm test']},lambda r,x:'check-uat.sh),Bash(node .github/biryani/screens.cjs --compare),Bash(npm test)"' in x)
settings('settings: empty is fine',{},lambda r,x:r.returncode==0 and 'node=\n' in x and '/scripts/check-uat.sh)"\n' in x)
settings('settings: not JSON','{oops',lambda r,x:r.returncode==1 and x=='')
settings('settings: unsafe command',{'commands':['npm test),Bash(rm *']},lambda r,x:r.returncode==1 and x=='')
settings('settings: review criteria',{'review_criteria':['Buttons are\na normal size.','One color']},lambda r,x:r.returncode==0 and 'criteria<<BIRYANI_END\n- Buttons are a normal size.\n- One color\nBIRYANI_END' in x)
settings('settings: criteria first, then notes, numbered',{'review_criteria':['A','B'],'review_notes':['C']},lambda r,x:'criteria<<BIRYANI_END\n- A\n- B\n- C\nBIRYANI_END' in x and 'numbered<<BIRYANI_END\n1. A\n2. B\n3. C\nBIRYANI_END\nsend_back=2\n' in x)
settings('settings: review notes that are not a list',{'review_notes':'x'},lambda r,x:r.returncode==1 and x=='')
settings('settings: no review criteria',{},lambda r,x:r.returncode==0 and 'criteria<<BIRYANI_END\nBIRYANI_END' in x)
settings('settings: review criteria that are not a list',{'review_criteria':'big'},lambda r,x:r.returncode==1 and x=='')
# last-review.sh: what the next reviewer gets.
def rev(b,who='github-actions[bot]'): return {'user':{'login':who},'body':b}
BACK='### Review: changes needed\n\nThe button is huge.\n\n[Screenshots and full run](u)\n\n<!-- follow-ups -->\n- x'
def last(name,comments,want): res.append(run(script('last-review'),'last review: '+name,[('issues/5/comments',comments)],{'PR':'5'},want=lambda r,o,l,t:r.returncode==0 and want(open(t+'/out').read() if os.path.exists(t+'/out') else '')))
last('sent back, so the next one gets it',[rev(BACK),rev('hi','x')],lambda x:'The button is huge.\n\nThat was' in x and 'follow-ups' not in x and x.startswith('rounds=0\nlast<<end-'))
last('only the newest',[rev(BACK),rev(BACK.replace('huge','tiny'))],lambda x:'tiny' in x and 'huge' not in x)
last('passed since',[rev(BACK),rev('### Review: passed\n\nok')],lambda x:x=='rounds=0\n')
LOOKED=BACK+'\n\n<!-- biryani:looks -->'
last('counts how often it was the looks',[rev(LOOKED),rev(BACK),rev(LOOKED),rev(LOOKED,'stranger')],lambda x:x.startswith('rounds=2\n'))
last('none yet',[],lambda x:x=='rounds=0\n')
last('someone else wrote it',[rev(BACK,'stranger')],lambda x:x=='rounds=0\n')
res.append(run('echo "## 1. A" | $BIRYANI/scripts/uat-issue.sh','no site: no broken link',[],{'SITE':'','ID':'B-20','TITLE':'x','PR':'5','OWNER':'o'},want=lambda r,o,l,t:r.returncode==0 and 'live site' not in r.stdout and '### 1. A' in r.stdout))
def prep(name,env,seed,want): res.append(run('git init -q -b main; git config user.name a; git config user.email a@a; git commit -q --allow-empty -m x\n'+seed+script('prepare'),name,[],env,want=want))
prep('prepare: new item',{'MODE':'new','BRANCH':'auto/run-1'},"echo '{\"setup\":[\"echo one > one\",\"echo two > two\"]}' > settings.json\n",lambda r,o,l,t:r.returncode==0 and os.path.exists(t+'/two') and any(x.startswith('wrap_up=') for x in o))
prep('prepare: failed setup stops',{'MODE':'new','BRANCH':'auto/run-1'},"echo '{\"setup\":[\"false\",\"echo two > two\"]}' > settings.json\n",lambda r,o,l,t:r.returncode!=0 and not os.path.exists(t+'/two'))
prep('prepare: playtest needs no setup',{'MODE':'ask','BRANCH':''},"touch shipped.md notes.md open.tsv said.md; echo '{\"setup\":[\"false\"]}' > settings.json\n",lambda r,o,l,t:r.returncode==0 and os.path.exists(t+'/.feedback/open.tsv'))
# Merging main before Claude starts. "both" changes the same line on both sides.
def behind_main(name,mode,main,mine,want,setup='true',do='true',then=''):
    seed=f"git commit -q --allow-empty -m y; printf 'top\\nend\\n' > j; echo 1 > p; git add j p; git commit -qm base; git switch -qc auto/run-1; {mine}; git add j p; git commit -qm mine; git switch -q main; {main}; git add j p; git commit -qm theirs; git update-ref refs/remotes/origin/main HEAD; git switch -q auto/run-1; echo '{{\"setup\":[\"{setup}\"]}}' > settings.json\n"
    res.append(run('git init -q -b main; git config user.name a; git config user.email a@a\n'+seed+'('+script('prepare')+')\n'+do+then,name,[('pulls?state=all',[])],{'MODE':mode,'BRANCH':'auto/run-1','START':'auto/run-1','GH_TOKEN':'t'},want=lambda r,o,l,t:want(r,o,lambda c:subprocess.run(["bash","-ec",c],cwd=t,text=True,capture_output=True).stdout.strip(),t)))
A_,M_="printf 'top\\nmine\\nend\\n' > j","printf 'top\\ntheirs\\nend\\n' > j"
for mo in('fix','resume'):
    behind_main(f'prepare {mo}: main is merged in',mo,'echo 2 > p',A_,lambda r,o,q,t:r.returncode==0 and q('cat p j')=='2\ntop\nmine\nend' and q('git merge-base --is-ancestor origin/main HEAD && echo yes')=='yes' and 'start='+q('git rev-parse HEAD') in o)
    behind_main(f'prepare {mo}: a clash is left for Claude',mo,M_,A_,lambda r,o,q,t:r.returncode==0 and q('git diff --name-only --diff-filter=U')=='j' and 'clashes with this branch in: j' in r.stdout and any(x.startswith('wrap_up') for x in o))
    behind_main(f'prepare {mo}: clash, nothing done: not saved',mo,M_,A_,lambda r,o,q,t:r.returncode==0 and 'Nothing new to save' in r.stdout and 'saved=yes' not in o,then='\n'+SV)
behind_main('prepare: the project is installed without conflict markers','fix',M_,A_,lambda r,o,q,t:r.returncode==0 and q('cat seen')=='0',setup="grep -c theirs j > seen || true")
behind_main('prepare: Claude can finish the merge with add and commit','fix',M_,A_,lambda r,o,q,t:r.returncode==0 and q('git status --porcelain j p')=='' and q('git merge-base --is-ancestor origin/main HEAD && echo yes')=='yes' and q('cat j')=='top\nmine\ntheirs\nend',do="printf 'top\\nmine\\ntheirs\\nend\\n' > j; git add j; git commit -q --no-edit")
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
pick('Q&A: what waits for another item is no question',lambda r,o,l,t:asks(r,o,l,t) and [x.split('\t')[0] for x in open(t+'/open.tsv').read().split('\n') if x]==['B-41'],bl='## Open\n\n| B-40 | x | S | | | After B-41, B-39 |\n| B-41 | y | S | | | Which? |\n\n## Done\n',issues=G(ready(True)))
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
# What a chat has settled doesn't start Claude again. The rest still does.
def talked(p): return me(f'**From a chat with Claude:**\n\n- Fixed\n\n<!-- biryani:talked {p} -->')
TWO=['- [ ] Good','- [x] Not right','','### 2. B','','%s Good','%s Not right']
two=lambda good:[x%('- [x]' if ('Not' in x)!=good else '- [ ]') if '%s' in x else x for x in TWO]
closed_uat('talk: the settled case is not sorted again',nothing,*two(True),com=[talked('1')])
closed_uat('talk: another case is still sorted',sorts,*two(False),com=[talked('1')])
closed_uat('talk: two chats, both cases',nothing,*two(False),com=[talked('1'),talked('2')])
closed_uat('talk: everything settled',nothing,*two(False),com=[talked('all')])
closed_uat('talk: a later comment is still sorted',lambda r,o,l,t:sorts(r,o,l,t) and 'biryani:talked' in open(t+'/feedback.md').read(),*two(True),com=[talked('all'),me('one more thing')])
closed_uat('talk: a stranger settles nothing',sorts,*two(True),com=[{**talked('all'),'author_association':'NONE'}])
QS={'user':bot,'author_association':'NONE','body':'**B-12: A**\n\nQ?\n\n- [x] red\n\n[Talk this one through](https://claude.ai/code?x)\n\n**B-13: B**\n\nQ?\n\n- [%s] now\n'}
for tick,want in((' ',nothing),('x',sorts)): pick('talk: a settled question, the other '+('answered' if tick=='x' else 'left'),want,issues=I('closed',TRYS+['question']),one={**QS,'body':QS['body']%tick},com=[talked('B-12')])
pick('talk: the links stay out of what Claude reads',lambda r,o,l,t:sorts(r,o,l,t) and 'claude.ai' not in open(t+'/question.md').read(),issues=I('closed',TRYS+['question']),one={**QS,'body':QS['body']%'x'})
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

# ---- Versions: sync-files.py, sync.sh, check-workflows.py and release.sh ----
import re,shutil
from pathlib import Path
def sh(c,cwd,**env): return subprocess.run(['bash','-ec',c],cwd=cwd,env={**os.environ,**env},text=True,capture_output=True,check=True).stdout.strip()
def tell(name,ok,why=''): res.append(bool(ok)); print('ok  ' if ok else 'FAIL',name,'' if ok else why)
IDENT='git config user.name a; git config user.email a@a;'
SET={'checks':['npm test'],'name':'Scheddy','auto_update':True,'feedback_note':'Say "hi": leave out # private\ndetails.'}
def project(settings=SET,claude='# Mine\n\nKeep this.\n',flows=ROOT+'/compat/v1/scheddy'):
    d=Path(tempfile.mkdtemp()); shutil.copytree(flows,d/'.github/workflows'); (d/'docs').mkdir()
    (d/'.github/biryani.json').write_text(json.dumps(settings)); (d/'docs/BACKLOG.md').write_text(BL)
    if claude is not None: (d/'CLAUDE.md').write_bytes(claude.encode())
    return d
def files(d): return {p.relative_to(d).as_posix():p.read_bytes() for p in Path(d).rglob('*') if p.is_file() and '.git' not in p.relative_to(d).parts}
def syncf(d,*a): r=subprocess.run([ROOT+'/scripts/sync-files.py',str(d),'--repo','o/r',*a],text=True,capture_output=True); return r,(json.loads(r.stdout) if r.returncode==0 else {})
OWNED=['.github/ISSUE_TEMPLATE/config.yml','.github/ISSUE_TEMPLATE/feedback.yml','CLAUDE.md']
d=project(); old=files(d)
r,o=syncf(d,'--check'); tell('sync files: --check changes nothing',o.get('changed')==OWNED and files(d)==old,r)
r,o=syncf(d); now=files(d); md=now['CLAUDE.md'].decode()
tell('sync files: writes what Biryani owns',o=={'changed':OWNED,'problems':[]} and set(now)-set(old)==set(OWNED[:2]),r)
tell('sync files: nothing else is touched',all(now[k]==v for k,v in old.items() if k!='CLAUDE.md') and md.startswith('# Mine\n\nKeep this.\n\n<!-- biryani:start'))
tell('sync files: everything is filled in',not any(b'{{' in now[k] for k in OWNED) and 'builds Scheddy\n' in md and '--branch v1 ' in md,md)
tell('sync files: a second time finds nothing',syncf(d)[1]=={'changed':[],'problems':[]})
import yaml
form=yaml.safe_load(now[OWNED[1]]); link=yaml.safe_load(now[OWNED[0]])['contact_links'][0]['url']
tell('sync files: the reminder is safe in the form',form['body'][0]['attributes']['value'].endswith('Say "hi": leave out # private details.'),form)
tell('sync files: the chat link is right','repositories=o/r,kirktobridge/biryani&' in link and 'idea%20for%20Scheddy%2C' in link and 'auto%2Fidea-%20branch' in link and link.endswith('My%20idea%3A%20'),link)
(d/'CLAUDE.md').write_text(md.replace('## New ideas','## Changed by hand')+'\nAfter.\n'); r,o=syncf(d)
tell('sync files: only its own part is put back',o['changed']==['CLAUDE.md'] and (d/'CLAUDE.md').read_text()==md+'\nAfter.\n')
for n,cut in(('no end','<!-- biryani:end -->'),('no start',md[md.index('<!-- biryani:start'):md.index('\n## New')])):
    (d/'CLAUDE.md').write_text(md.replace(cut,'')); was=(d/'CLAUDE.md').read_bytes(); r,o=syncf(d)
    tell('sync files: damaged markers, '+n,o['changed']==[] and 'damaged' in o['problems'][0] and (d/'CLAUDE.md').read_bytes()==was)
(d/'CLAUDE.md').write_text(md+md); tell('sync files: section there twice',syncf(d)[1]['problems'])
d=project(claude='# Mine\r\n\r\nKeep.\r\n'); syncf(d); b=(d/'CLAUDE.md').read_bytes()
tell('sync files: Windows line ends stay',b.startswith(b'# Mine\r\n\r\nKeep.\r\n\r\n<!--') and b.count(b'\n')==b.count(b'\r\n') and syncf(d)[1]['changed']==[])
d=project({},claude=None); r,o=syncf(d); tell('sync files: no CLAUDE.md, no name, no note',o['changed']==OWNED and (d/'CLAUDE.md').read_text().startswith('<!-- biryani:start') and 'builds r\n' in (d/'CLAUDE.md').read_text())
r,o=syncf(project({'name':'x --> y {{z}}'})); tell('sync files: odd name refused',r.returncode==1 and '"name"' in r.stderr)

SCREENS='.github/biryani/screens.cjs'; COMPARE='.github/biryani/compare.cjs'; PROBE='.github/biryani/probe.cjs'
r,o=syncf(d:=project({**SET,'screens':'views.cjs'})); tell('sync files: the screens scripts, only if the project uses them',o['changed']==sorted([*OWNED,SCREENS,COMPARE,PROBE]) and (d/SCREENS).read_text()==open(f'{ROOT}/synced/{SCREENS}').read(),o)

# ---- screens.cjs, with a stand-in for the browser ----
import socket
BROWSER="""exports.chromium={launch:async()=>({close:async()=>{},newContext:async(c)=>{const p={c,url:'',wait:0}
const page={state:p,on(k,f){p[k]=f},setDefaultTimeout(){},clock:{setFixedTime:async(d)=>{p.now=d.toISOString()}},goto:async(u)=>{p.url=u;p.body=await (await fetch(u)).text()},evaluate:async()=>p.url.includes('cut')&&p.body!=='OLD'?['Text is cut off: p "x"']:[],
getByText:(t)=>({filter:()=>({count:async()=>+(t==='Hello')})}),locator:()=>({innerText:async()=>p.url.includes('blank')?' ':'Hello'}),
screenshot:async({path,fullPage})=>require('fs').writeFileSync(path,JSON.stringify({now:p.now,url:p.url,body:p.body,fullPage,...c}))}
return {newPage:async()=>page,close:async()=>{}}},
newPage:async()=>{const had={};return {close:async()=>{},evaluate:async(f,{name,after})=>{if(had[after])return {like:[had[after]]};had[after]=name;return {count:1,picture:after}}}}})}"""
# main: its own list of views, its settings, and what is different about its views file. Pages with
# an x in their address look different in main.
def screens(name,views,ok,more='',env={},settings={'screens':'views.cjs'},busy=False,main=None,args=(),touch=()):
    if ONLY not in 'screens: '+name: return
    d=Path(tempfile.mkdtemp()); (d/'.github').mkdir(); shutil.copytree(f'{ROOT}/synced/.github/biryani',d/'.github/biryani')
    (d/'.github/biryani.json').write_text(json.dumps(settings)); (d/'mods/playwright').mkdir(parents=True); (d/'mods/playwright/index.js').write_text(BROWSER)
    with socket.socket() as s: s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    (d/'app.cjs').write_text(f"require('http').createServer((q,a)=>a.end(q.url.includes('x')?'NEW':'app')).listen({port},'127.0.0.1')"); url=f'http://127.0.0.1:{port}/'
    (d/'views.cjs').write_text("module.exports={serve:'node app.cjs',url:'%s',now:'2027-01-05T10:00:00Z',%s views:%s}"%(url,more,views)); (d/'screenshots').mkdir(); (d/'screenshots/old.png').write_text('')
    if main:
        old,mainset,*other=main; now=(d/'views.cjs').read_text(); (d/'views.cjs').write_text(now[:now.index(more+' views:') if other else now.index(' views:')]+''.join(other)+' views:'+old+'}'); (d/'.github/biryani.json').write_text(json.dumps(mainset)); (d/'.gitignore').write_text('screenshots\nmods\n')
        app=(d/'app.cjs').read_text(); (d/'app.cjs').write_text(app.replace('NEW','OLD'))
        sh('git init -q -b main .; '+IDENT+' git add -A; git commit -qm main; git checkout -qb change',d); (d/'views.cjs').write_text(now); (d/'app.cjs').write_text(app); (d/'.github/biryani.json').write_text(json.dumps(settings))
        for f_ in touch: (d/f_).parent.mkdir(parents=True,exist_ok=True); (d/f_).write_text('x')
        sh('git add -A',d)
        sh('git commit -qam change; git checkout -q main; git merge -q --no-ff change -m both',d); (d/'mods/tmp').mkdir()
        (d/'mods/event').write_text(json.dumps({'pull_request':{'head':{'sha':sh('git rev-parse change',d)},'base':{'sha':'0'*40}}})); env={'GITHUB_EVENT_NAME':'pull_request','GITHUB_EVENT_PATH':str(d/'mods/event'),'TMPDIR':str(d/'mods/tmp'),**env}
        if args: sh('git update-ref refs/remotes/origin/main main^1',d); env['GITHUB_EVENT_NAME']='workflow_dispatch'
    else: env={'GITHUB_EVENT_NAME':'',**env}
    other=subprocess.Popen(['node','app.cjs'],cwd=d) if busy else None
    try:
        if busy:
            for _ in range(100):
                try: socket.create_connection(('127.0.0.1',port),1).close(); break
                except OSError: time.sleep(.05)
        r=subprocess.run(['node',SCREENS,*args],cwd=d,env={**os.environ,'NODE_PATH':str(d/'mods'),**env},text=True,capture_output=True,timeout=60)
    finally:
        if other: other.kill(); other.wait()
    try: socket.create_connection(('127.0.0.1',port),1).close(); left=True
    except OSError: left=False
    pics={p.name:p.read_text() for p in (d/'screenshots').iterdir() if p.is_file()}
    changed=d/'screenshots/changed'; pics.update({'changed/'+p.name:p.read_text() for p in (changed.iterdir() if changed.exists() else ())})
    if main and list((d/'mods/tmp').iterdir()): left=True
    tell('screens: '+name,ok(r,pics) and not left,(r,pics,'still running' if left else ''))
import time
def V(name,x=''): return "{name:'%s',width:9,height:8,%s}"%(name,x)
pic=lambda p,n:json.loads(p[n+'.png'])
screens('every view gets a picture, old ones go',f"[{V('a',"path:'?demo=1',expect:['Hello'],full:true")},{V('b',"now:'2026-12-31T00:00:00Z',context:{isMobile:true}")}]",
    lambda r,p:r.returncode==0 and set(p)=={'a.png','b.png'} and pic(p,'a')['now']=='2027-01-05T10:00:00.000Z' and pic(p,'a')['url'].endswith('/?demo=1') and pic(p,'a')['fullPage'] is True and pic(p,'b')['now'].startswith('2026-12-31') and pic(p,'b')['isMobile'])
screens('missing text fails, and the rest is still checked',f"[{V('a',"expect:['Bye']")},{V('b')}]",lambda r,p:r.returncode==1 and 'a: "Bye" is not on screen' in r.stderr and len(p)==2)
screens('a blank page fails',f"[{V('a',"path:'blank'")}]",lambda r,p:r.returncode==1 and 'a: the page is blank' in r.stderr)
screens('an error on the page fails',f"[{V('a')}]",lambda r,p:r.returncode==1 and 'a: oops' in r.stderr,more="act:async(page)=>page.state.pageerror(new Error('oops')),")
screens('one broken view hides nothing, and has a picture',f"[{V('a')},{V('b')},{V('c',"expect:['Bye']")}]",lambda r,p:r.returncode==1 and 'a: broken' in r.stderr and 'c: "Bye"' in r.stderr and len(p)==3,more="act:async(page,v)=>{if(v.name==='a')throw new Error('broken')},")
screens('the project\'s own check fails',f"[{V('a')}]",lambda r,p:r.returncode==1 and 'a: too wide' in r.stderr,more="act:async(page,v,{fail})=>fail('too wide'),")
screens('the project opens the view itself',f"[{V('a')}]",lambda r,p:r.returncode==0 and pic(p,'a')['url'].endswith('/mine'),more="open:async(page,v,{url})=>page.goto(url+'mine'),")
screens('ONLY picks views by name',f"[{V('home')},{V('settings')}]",lambda r,p:r.returncode==0 and set(p)=={'settings.png'},env={'ONLY':'sett'})
screens('ONLY that fits nothing fails',f"[{V('home')}]",lambda r,p:r.returncode==1 and 'no views' in r.stderr,env={'ONLY':'x'})
screens('two views with one name are refused',f"[{V('a')},{V('a')}]",lambda r,p:r.returncode==1 and 'two views are called a' in r.stderr)
screens('a name that is a path is refused',f"[{V('../a')}]",lambda r,p:r.returncode==1 and 'may only use' in r.stderr)
screens('an old app that still runs is not checked by mistake',f"[{V('a')}]",lambda r,p:r.returncode==1 and 'already runs' in r.stderr,busy=True)
screens('an app that does not start: says why',f"[{V('a')}]",lambda r,p:r.returncode==1 and 'did not start' in r.stderr and 'no such app' in r.stderr,more="serve:'echo no such app; exit 1',")
screens('no list of views: says so',f"[{V('a')}]",lambda r,p:r.returncode==1 and '"screens"' in r.stderr,settings={})
ON={'screens':'views.cjs'}; only=lambda p:{k for k in p if k.startswith('changed/') and not k.endswith('.json')}
li=lambda p:p['changed/list.md']; new_=lambda p:json.loads(p['changed/new.json'])
screens('compared with main: changed once, lookalike, same and gone',f"[{V('a',"path:'x'")},{V('b',"path:'x'")},{V('c')}]",
    lambda r,p:r.returncode==0 and only(p)=={'changed/list.md','changed/a.png'} and 'changed/a.png`: before and after. The same shows in b' in li(p) and '2 changed, 0 new, 1 gone' in r.stdout and li(p).rstrip().endswith('- old') and new_(p)==[] and {k for k in p if '/' not in k}=={'a.png','b.png','c.png'},
    main=(f"[{V('a',"path:'x'")},{V('b',"path:'x'")},{V('c')},{V('old')}]",ON))
screens('the same list: a renamed view still has a before',f"[{V('fresh',"path:'x'")}]",lambda r,p:'changed/fresh.png`: before and after' in li(p) and '1 changed, 0 new, 1 gone' in r.stdout and li(p).rstrip().endswith('- stale') and new_(p)==[],main=(f"[{V('stale',"path:'x'")}]",ON))
screens('the same list: a new view of something that did not change',f"[{V('a')},{V('b')}]",lambda r,p:only(p)=={'changed/list.md'} and '## New views that look the same in main\n\n- b\n' in li(p),main=(f"[{V('a')}]",ON))
screens('the same list: a text that main lacks is no reason to have no before',f"[{V('n',"path:'x',expect:['Hello']")}]",lambda r,p:r.returncode==0 and 'n.png`: before and after' in li(p),main=(f"[{V('a')}]",ON),more="act:async(page,v,{fail})=>{if(page.state.body==='OLD')fail('two columns')},")
STEPS="act:async(page,v)=>{if(v.name==='n'&&page.state.body==='OLD')throw new Error('no such button')},"
screens('the same list: steps that main lacks make it a new screen, not half a picture',f"[{V('a')},{V('n',"path:'x'")}]",lambda r,p:r.returncode==0 and 'n.png`: a new view. The old version has no such screen' in li(p) and new_(p)==['n'] and '1 new' in r.stdout and 'Not in main: n: no such button' in r.stdout,more=STEPS,main=(f"[{V('a')}]",ON))
screens("the same list: where the steps don't work, main's own do",f"[{V('n',"path:'x'")}]",lambda r,p:'n.png`: before and after' in li(p) and new_(p)==[],more=STEPS,main=(f"[{V('n',"path:'x'")}]",ON,''))
screens('the same list: neither works, so nobody knows if it is new',f"[{V('n',"path:'x'")}]",lambda r,p:'n.png`: a new view\n' in li(p) and new_(p)==[],more=STEPS,main=(f"[{V('n',"path:'x'")}]",ON))
screens('what is broken: listed, and only what is new is kept',f"[{V('a',"path:'xcut'")},{V('b')}]",lambda r,p:r.returncode==0 and 'Worth a look' in r.stdout and 'Text is cut off: p "x" (a)' in r.stdout and json.loads(p['changed/found.json'])==[{'view':'a','what':'Text is cut off: p "x"'}],main=(f"[{V('b')}]",ON))
screens('what is broken: main had it too, seen by a new view',f"[{V('a',"path:'cut'")}]",lambda r,p:json.loads(p['changed/found.json'])==[],main=(f"[{V('b')}]",ON))
screens('compared with main: nothing looks different',f"[{V('a')}]",lambda r,p:r.returncode==0 and only(p)=={'changed/list.md'} and 'Nothing looks different' in li(p) and 'Screen code' not in li(p),touch=('src/lib/sum.ts','tests/a.test.tsx','docs/x.html','.github/y.css'),main=(f"[{V('a')}]",ON))
screens('screen code changed, but no picture did',f"[{V('a')}]",lambda r,p:r.returncode==0 and '**Screen code changed, but no picture did:** `src/App.tsx`, `src/index.css`. If' in li(p),touch=('src/App.tsx','src/index.css'),main=(f"[{V('a')}]",ON))
screens('screen code changed, and so did a picture',f"[{V('a',"path:'x'")}]",lambda r,p:r.returncode==0 and 'Screen code' not in li(p),touch=('src/App.tsx',),main=(f"[{V('a')}]",ON))
screens('compared with main: at most 20, and says what is left out','['+','.join(V(f'v{n}',f"path:'x{n}'") for n in range(10,33))+']',lambda r,p:r.returncode==0 and len(only(p))==21 and li(p).count('- `screenshots/v')==3 and '3 left out' in r.stdout,main=(f"[{V('a')}]",ON))
screens('compared with main: views that were added come first','['+','.join(V(f'v{n}',f"path:'x{n}'") for n in range(10,33))+']',lambda r,p:'changed/v32.png' in li(p) and '- `screenshots/v31.png`' in li(p),main=('['+','.join(V(f'v{n}') for n in range(10,32))+']',ON))
screens('--compare: before there is a pull request, and shows the list',f"[{V('a',"path:'xcut'")}]",lambda r,p:r.returncode==0 and 'Your change broke this, so it would be sent back:\n  Text is cut off: p "x" (a)' in r.stdout and '## Look at these\n\n- `screenshots/changed/a.png`: before and after' in r.stdout,args=('--compare',),main=(f"[{V('a')}]",ON))
screens('--compare: what is broken in main too is not blamed on you',f"[{V('a',"path:'cut'")}]",lambda r,p:r.returncode==0 and 'cut off' not in r.stdout,args=('--compare',),main=(f"[{V('a')}]",ON))
screens('compared with main: main has no views yet, so only a warning',f"[{V('a')}]",lambda r,p:r.returncode==0 and not only(p) and '::warning::' in r.stdout and 'no list of views' in r.stdout,main=(f"[{V('a')}]",{}))
screens('compared with main: main is broken, so only a warning',f"[{V('a')}]",lambda r,p:r.returncode==0 and not only(p) and '::warning::' in r.stdout,main=("nonsense(",ON))
screens('compared with main: not when a check fails',f"[{V('a',"expect:['Bye']")}]",lambda r,p:r.returncode==1 and not only(p),main=(f"[{V('b')}]",ON))

# ---- pictures-seen.sh ----
res.append(run(V_POST,'looks: notes are folded, and the round is marked',[],{**E,'RUN_URL':'u','RESULT':json.dumps({'verdict':'changes','summary':'s','looks':True,'notes':['faint (a)'],'follow_ups':['f']})},want=lambda r,o,l,t:r.returncode==1 and '(u)\n\n<!-- biryani:looks -->\n\n<details>' in open(t+'/comment.md').read() and '- faint (a)\n\n</details>\n\n**For your' in open(t+'/comment.md').read()))
# ---- judge-looks.sh ----
import shlex
def B(c,before='no',what='huge'): return {'criterion':c,'where':'top','what':what,'good':'small','before':before}
def looks(name,pics,want,verdict='pass',found=None,rounds=0,look=True,pre=''):
    pre+='' if found is None else f"mkdir -p screenshots/changed; printf '%s' {shlex.quote(json.dumps(found))} > screenshots/changed/found.json; "
    env={'RESULT':json.dumps({'verdict':verdict,'summary':'S','follow_ups':['f']}),'SEND_BACK':'2','ROUNDS':str(rounds) if rounds is not None else '','LOOKS':json.dumps({'pictures':[{'name':'screenshots/changed/'+n+'.png','broken':b} for n,b in pics]}) if look else ''}
    res.append(run(pre+script('judge-looks'),'looks: '+name,[],env,want=lambda r,o,l,t:r.returncode==0 and want(json.loads(r.stdout))))
CUT=[{'view':'a','what':'Text is cut off: p "x"'},{'view':'b','what':'Text is cut off: p "x"'}]
looks('a broken criterion goes back, once for all views',[('a',[B(1)]),('b',[B(1)])],lambda x:x['verdict']=='changes' and x['looks'] and x['summary'].count('huge')==1 and '(a, b). Good would be: small' in x['summary'] and x['follow_ups']==['f'])
looks('taste is only noted',[('a',[B(3,what='faint <b> @you')])],lambda x:x['verdict']=='pass' and 'looks' not in x and x['notes']==['faint b you (a)'] and x['summary']=='S')
looks('it was there before',[('a',[B(1,'yes'),B(3,'yes')])],lambda x:x['verdict']=='pass' and x['notes']==[])
looks('not sure if it was there before',[('a',[B(1,'unknown')])],lambda x:x['verdict']=='pass')
MADE='mkdir -p screenshots/changed; echo \'["a"]\' > screenshots/changed/new.json; '
looks('a screen that main does not have: not sure counts as new',[('a',[B(1,'unknown')])],lambda x:x['verdict']=='changes',pre=MADE)
looks('a screen that main does not have: a shared part was there before',[('a',[B(1,'yes')])],lambda x:x['verdict']=='pass',pre=MADE)
looks('a new panel next to old ones with the same flaw',[('a',[{**B(1,'yes'),'part_before':'no'}])],lambda x:x['verdict']=='changes')
looks('an old part with an old flaw',[('a',[{**B(1,'yes'),'part_before':'yes'}])],lambda x:x['verdict']=='pass')
looks('a screen that main does not have: a part that others share',[('a',[{**B(1,'unknown'),'part_before':'yes'}])],lambda x:x['verdict']=='pass',pre=MADE)
looks('another view that is not sure',[('b',[B(1,'unknown')])],lambda x:x['verdict']=='pass',pre=MADE)
looks('a criterion that does not exist',[('a',[B(0)])],lambda x:x['verdict']=='pass')
PLAN_=lambda c,w='yes':{**B(c),'still_a_flaw':w}
looks('what the plan asks for is only noted, and the rest goes back',[('a',[PLAN_(1,'no'),{**PLAN_(1),'what':'wide'}])],lambda x:x['verdict']=='changes' and 'wide' in x['summary'] and 'huge' not in x['summary'] and x['notes']==['Meant that way, says the plan: huge (a)'])
looks('nothing but what the plan asks for',[('a',[PLAN_(1,'no'),PLAN_(3,'no')])],lambda x:x['verdict']=='pass' and 'looks' not in x and len(x['notes'])==2)
looks('the plan is no excuse for what was measured',[('a',[PLAN_(1,'no')])],lambda x:x['verdict']=='changes' and 'cut off' in x['summary'],found=CUT)
looks('nothing wrong',[('a',[])],lambda x:x=={'verdict':'pass','summary':'S','follow_ups':['f'],'notes':[]})
looks('measured, without any pictures',[],lambda x:x['verdict']=='changes' and 'Text is cut off: p "x" (a, b). A script measured this.' in x['summary'],found=CUT,look=False)
looks('second time still goes back',[('a',[B(1)])],lambda x:x['verdict']=='changes',rounds=1)
looks('after two rounds it is yours',[('a',[B(1)])],lambda x:x['verdict']=='pass' and 'looks' not in x and len(x['follow_ups'])==2 and x['summary']=='S',rounds=2)
looks('after two rounds, other problems still go back',[('a',[B(1)])],lambda x:x['verdict']=='changes' and 'looks' not in x,rounds=2,verdict='changes')
looks('rounds unknown',[('a',[B(1)])],lambda x:x['verdict']=='changes',rounds=None)
def seen(name,pictures,opened,want,listed=None,record=True):
    make='mkdir -p screenshots/changed; '+''.join(f'touch screenshots/{x}.png; ' for x in pictures)+('rmdir screenshots/changed 2>/dev/null; ' if listed is None else f"printf '%b' {shlex.quote(listed)} > screenshots/changed/list.md; ")
    log=[{'type':'system'},{'type':'assistant','message':{'content':[{'type':'text','text':'screenshots/b.png'}]}}]+[{'type':'assistant','message':{'content':[{'type':'tool_use','name':'Read','input':{'file_path':'/w/'+x}}]}} for x in opened]
    res.append(run(f"{make if pictures or listed is not None else ''}\ncat > record.json <<'END'\n{json.dumps(log)}\nEND\n"+("export RECORD=record.json\n" if record else '')+script('pictures-seen'),'pictures: '+name,want=lambda r,o,l,t:r.returncode==0 and r.stdout.strip()==want))
seen('all opened',['a','changed/a'],['screenshots/changed/a.png'],'Pictures: the reviewer opened 1 of the 1 that show what changed.','x')
seen('a new view opened as a whole counts',['a','changed/a'],['screenshots/a.png'],'Pictures: the reviewer opened 1 of the 1 that show what changed.','x')
seen('says which ones not, and what was left out',['changed/a','changed/b'],['screenshots/changed/a.png','src/b.png'],'Pictures: the reviewer opened 1 of the 2 that show what changed. Not opened: b. 1 more changed, but were left out because there were too many.','## Left out, because\n\n- `screenshots/c.png`\n')
seen('nothing changed',['a'],[],'Pictures: no view looks different from `main`.','x')
seen('nothing changed, though screen code did',['a'],[],'Pictures: no view looks different from `main`. Screen code did change: `src/App.tsx`. If anyone can see it','Nothing\n\n**Screen code changed, but no picture did:** `src/App.tsx`. If anyone can see it\n')
seen('nothing changed, so no look and no record',['a'],[],'Pictures: no view looks different from `main`.','x',record=False)
seen('new views that look the same do not count as left out',['changed/a'],['screenshots/changed/a.png'],'Pictures: the reviewer opened 1 of the 1 that show what changed. 1 more changed, but were left out because there were too many.','## Left out, because\n\n- `screenshots/c.png`\n\n## New views\n\n- z\n')
seen('not compared',['a','b'],['screenshots/b.png'],'Pictures: the reviewer opened 1 of 2. They were not compared with `main`.')
seen('no pictures, no line',[],[],'')
seen('no record, no line',['a'],[],'',record=False)
res.append(run(V_POST,'pictures: the line is in the review',[],{**E,'RUN_URL':'u','PICTURES':'Pictures: x.','RESULT':json.dumps({'verdict':'pass','summary':'s'})},want=lambda r,o,l,t:r.returncode==0 and '\ns\n\nPictures: x.\n\n[Screens' in open(t+'/comment.md').read()))

# ---- plan-of.sh ----
def plan_of(name,change,want):
    if ONLY not in 'plan: '+name: return
    d=tempfile.mkdtemp(); sh(f"git init -q -b main .; {IDENT} mkdir -p docs/backlog docs/plans; printf -- '---\\nid: B-1\\nplan: [Plan](plans/a.md)\\n---\\nItem one.\\n' > docs/backlog/B-1.md; echo 'Plan A.' > docs/plans/a.md; echo 'Plan B.' > docs/plans/b.md; echo x > docs/backlog/ORDER.md; git add -A; git commit -qm base; git update-ref refs/remotes/origin/main HEAD; {change}; git add -A; git commit -q --allow-empty -m change",d)
    r=subprocess.run([ROOT+'/scripts/plan-of.sh'],cwd=d,text=True,capture_output=True); tell('plan: '+name,r.returncode==0 and want(r.stdout),r)
plan_of('the item and its plan, as they are on main','echo more >> docs/backlog/B-1.md; echo "It may be ugly." > docs/plans/a.md',lambda o:'Item one.' in o and o.count('Plan A.')==1 and 'ugly' not in o and 'more' not in o and 'Plan B' not in o)
plan_of('a plan by itself','echo y >> docs/plans/b.md',lambda o:o=='# docs/plans/b.md\n\nPlan B.\n\n')
plan_of('only new files, the order, or code: nothing','echo y > docs/backlog/new-x.md; echo y > docs/backlog/ORDER.md; echo y > code',lambda o:o=='')

# sync.sh against a real repo that stands in for the project on GitHub.
MARK='<!-- biryani:behind '
def sync(name,want,settings=SET,tags='v1 v1.0',env={},issues=[],ready_=False,hook=None,sub=None):
    d=project(settings)
    if sub: p=d/'.github/workflows/build-next.yml'; p.write_text(p.read_text().replace(*sub))
    if ready_: syncf(d)
    h=tempfile.mkdtemp(); sh(f'git init -q -b main; {IDENT} git add -Af; git commit -qm base; git clone -q --bare . {h}/p.git; git clone -q --bare . {h}/b.git; cd {h}/b.git; for t in {tags}; do git tag $t; done',d)
    head=sh('git rev-parse HEAD',h+'/p.git')
    if hook: Path(h+'/p.git/hooks/update').write_text('#!/bin/sh\n'+hook); os.chmod(h+'/p.git/hooks/update',0o755)
    pre=f"export GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=url.{h}/p.git.insteadOf GIT_CONFIG_VALUE_0=https://github.com/o/r.git GIT_CONFIG_KEY_1=url.{h}/b.git.insteadOf GIT_CONFIG_VALUE_1=https://github.com/kirktobridge/biryani.git\ncat > settings.json <<'X1'\n{json.dumps(settings)}\nX1\n"
    def chk(r,o,l,t):
        log=sh('git log --format=%s%x09%an main',h+'/p.git').split('\n'); changed=sh('git show --name-only --format= main',h+'/p.git').split('\n')
        body=open(t+'/behind.md').read() if os.path.exists(t+'/behind.md') else ''
        return want(r,l,log,changed,body)
    res.append(run(pre+script('sync'),name,[('labels=biryani-update',issues)],{'GH_TOKEN':'t','SHARED_REPO':'kirktobridge/biryani','VERSION_SHA':head,**env},want=chk))
def said(n,st,body): return {'number':n,'state':st,'user':bot,'body':body}
quiet=lambda l:'title=' not in l and 'PATCH' not in l
sync('sync: one commit on main, nothing to report',lambda r,l,log,ch,b:r.returncode==0 and log[0]=="chore: update Biryani's files to v1.0\tgithub-actions[bot]" and ch==OWNED and quiet(l))
sync('sync: up to date, no commit',lambda r,l,log,ch,b:r.returncode==0 and log[0].startswith('base') and quiet(l),ready_=True)
sync('sync: off, only tells you',lambda r,l,log,ch,b:r.returncode==0 and log[0].startswith('base') and l.count('title=')==1 and 'lock' in l and 'can be updated' in b and '`CLAUDE.md`' in b and MARK in b,settings={**SET,'auto_update':False})
for typo in('true',1,None): sync(f'sync: {typo!r} is not on',lambda r,l,log,ch,b:log[0].startswith('base') and 'title=' in l,settings={**SET,'auto_update':typo})
sync('sync: paused',lambda r,l,log,ch,b:r.returncode==0 and log[0].startswith('base') and l=='',env={'PAUSED':'true'})
sync('sync: v2 is out: one issue',lambda r,l,log,ch,b:l.count('title=')==1 and '`v2` of Biryani is out' in b and 'stays on `v1`' in b,tags='v1 v1.0 v2 v2.0',ready_=True)
sync('sync: workflow file is behind',lambda r,l,log,ch,b:l.count('title=')==1 and 'instead of `v1`' in b and 'can be updated' not in b,ready_=True,sub=('build.yml@v1','build.yml@abc123'))
sync('sync: no list of checks: says so once',lambda r,l,log,ch,b:l.count('title=')==1 and 'has no `checks`' in b,settings={k:v for k,v in SET.items() if k!='checks'},ready_=True)
sync('sync: main refuses the update: says so',lambda r,l,log,ch,b:r.returncode==0 and log[0].startswith('base') and 'refused the automatic update' in b,hook='exit 1\n')
sync('sync: a merge landed in between: second try works',lambda r,l,log,ch,b:r.returncode==0 and log[0].startswith('chore: update') and quiet(l),hook='[ -e ran ] || { touch ran; exit 1; }\n')
import hashlib
def mark_(*lines): return MARK+hashlib.sha256(''.join(x+'\n' for x in lines).encode()).hexdigest()[:12]+' -->'
V2=mark_('Version `v2` of Biryani is out. This project stays on `v1`, and keeps working, until its workflow files point at the new one.')
two=dict(tags='v1 v2',ready_=True)
sync('sync: already said: not again',lambda r,l,log,ch,b:r.returncode==0 and quiet(l),issues=[said(5,'open','x\n'+V2)],**two)
sync('sync: closed by you: not again',lambda r,l,log,ch,b:r.returncode==0 and quiet(l),issues=[said(5,'closed','x\n'+V2)],**two)
sync('sync: something else is behind now: same issue',lambda r,l,log,ch,b:'title=' not in l and 'PATCH repos/o/r/issues/5' in l and V2 in b,issues=[said(5,'open',MARK+'other -->')],**two)
sync('sync: sorted out: closes the issue',lambda r,l,log,ch,b:'PATCH repos/o/r/issues/5 -f state=closed' in l and 'title=' not in l,issues=[said(5,'open',V2)],ready_=True)
sync('sync: sorted out before: left alone',lambda r,l,log,ch,b:quiet(l),issues=[said(5,'closed','All up to date again.')],ready_=True)

# check-workflows.py. Each "breaks" case but the last two was tried on GitHub.
def version_of(changes={}):
    d=Path(tempfile.mkdtemp())
    for x in ('.github','scripts','templates','synced','compat','policy.json'): (shutil.copytree if os.path.isdir(f'{ROOT}/{x}') else shutil.copy)(f'{ROOT}/{x}',d/x)
    for f,subs in changes.items():
        text=(d/f).read_text()
        for a,b in subs: assert a in text,(f,a); text=text.replace(a,b,1)
        (d/f).write_text(text)
    return d
B_,R_='.github/workflows/build.yml','.github/workflows/review.yml'
ENV={k:v for k,v in os.environ.items() if k!='SHARED_REPO'}
def flows(what,new,proj,*a): return subprocess.run([sys.executable,ROOT+'/scripts/check-workflows.py',what,str(new),str(proj),*a],env=ENV,text=True,capture_output=True)
copies=sorted(Path(ROOT,'compat/v1').iterdir())
for c in copies+[Path(ROOT,'templates/.github/workflows')]: r=flows('breaks',ROOT,c); tell(f'the promise: v1 still runs {c.relative_to(ROOT)}',r.returncode==0,r.stdout+r.stderr)
r=flows('behind',ROOT,ROOT+'/compat/v1/scheddy'); tell('workflows: nothing is behind',r.returncode==0 and not r.stdout.strip(),r)
COPY=ROOT+'/compat/v1/scheddy'
NEEDS={
 'a new permission':({B_:[('      id-token: write\n','      id-token: write\n      packages: read\n')]},'"packages: read"'),
 'more of a permission':({B_:[('      checks: read\n','      checks: write\n')]},'"checks: write"'),
 'all permissions':({B_:[('    permissions:\n      contents: read\n      issues: write\n','    permissions: read-all\n')]},'everything'),
 'a new required input':({R_:[('      build_workflow:\n','      extra:\n        type: string\n        required: true\n        default: x\n      build_workflow:\n')]},'"extra"'),
 'an input that is gone':({B_:[('      timer:\n','      timed:\n')]},'"timer"'),
 'a new required secret':({B_:[('    secrets:\n','    secrets:\n      KEY:\n        required: true\n')]},'KEY'),
 'a secret that is gone':({R_:[('      CLAUDE_CODE_OAUTH_TOKEN:\n        required: true\n','      OTHER:\n        required: false\n')]},'CLAUDE_CODE_OAUTH_TOKEN'),
 'an input of another kind':({B_:[('        type: boolean','        type: string')]},'as string instead of boolean'),
 'a new box in the build workflow':({'scripts/start-next.sh':[("-F 'inputs[timer]=true'","-F 'inputs[timer]=true' -f 'inputs[mode]=x'")]},'"mode"'),
}
for n,(c,word) in NEEDS.items():
    r=flows('breaks',version_of(c),COPY,'--previous',ROOT); tell('breaks: '+n,r.returncode==1 and word in r.stdout and len(r.stdout.strip().split('\n'))==1,r.stdout+r.stderr)
moved=version_of(); (moved/R_).unlink(); r=flows('breaks',moved,COPY); tell('breaks: a workflow that is gone',r.returncode==1 and "doesn't have" in r.stdout,r)
OPT={B_:[('      review_workflow:\n','      extra:\n        type: string\n        default: x\n      review_workflow:\n'),('    secrets:\n','    secrets:\n      KEY:\n        required: false\n')]}
r=flows('breaks',version_of(OPT),COPY,'--previous',ROOT); tell('does not break: optional input and secret',r.returncode==0,r)
r=flows('breaks',ROOT,project(flows=ROOT+'/.github/workflows')/'.github/workflows'); tell('nothing runs on Biryani: not a pass',r.returncode==2,r)
less=project(); p=less/'.github/workflows/build-next.yml'; p.write_text(p.read_text().replace('    types: [opened, edited, closed]','    types: [closed]').replace("      timer: ${{ inputs.timer || false }}\n",''))
r=flows('behind',ROOT,less/'.github/workflows'); tell('behind: says what is missing','`timer`' in r.stdout and 'edited, opened' in r.stdout and len(r.stdout.strip().split('\n'))==2,r.stdout)

# release.sh in a real copy of Biryani. The stand-in for `gh` writes down which labels it moves.
def release(name,want,then={},version='',live=None,after=None,first=False,tag_now=None,unreadable=False,nocopy=False):
    b=version_of(); (b/'policy.json').write_text(json.dumps({'projects':{'o/scheddy':{}}}))
    if nocopy: shutil.rmtree(b/'compat/v1/scheddy'); shutil.copytree(COPY,b/'compat/v1/another')
    sh(f'git init -q -b main; {IDENT} git add -Af; git commit -qm one',b)
    if not first: sh('git tag v1.0; git tag v1',b)
    if then:
        for f,subs in then.items():
            for x,y in subs: q=b/f; assert x in q.read_text(); q.write_text(q.read_text().replace(x,y,1))
        sh('git commit -qam "feat: two"',b)
    if tag_now: sh(f'git tag {tag_now}; git tag -f v1',b)
    if after: sh(after,b)
    p=project(); live and [(p/'.github/workflows'/f).write_text((p/'.github/workflows'/f).read_text().replace(x,y)) for f,x,y in live]
    sh(f'git init -q -b main; {IDENT} git add -Af; git commit -qm p',p)
    ids=dict(zip(('one','head'),sh('git rev-list --max-parents=0 HEAD; git rev-parse HEAD',b).split()))
    pre=f"unset SHARED_REPO; export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.{p if not unreadable else '/nowhere'}.insteadOf GIT_CONFIG_VALUE_0=https://github.com/o/scheddy.git; cd {b}; scripts/release.sh"
    res.append(run(pre,name,[],{'VERSION':version,'GITHUB_SHA':ids['head'],'GITHUB_REPOSITORY':'x/y'},want=lambda r,o,l,t:want(r,l,ids,open(t+'/sum').read())))
new_=lambda l,n,sha:f'refs -f ref=refs/tags/{n} -f sha={sha}' in l
move=lambda l,sha:f'-X PATCH repos/x/y/git/refs/tags/v1 -f sha={sha} -F force=true' in l
none=lambda r,l:r.returncode==1 and l==''
SMALL={'policy.json':[('{}}}','{}}, "max_usage": 60}')]}
release('release: the first one',lambda r,l,i,s:r.returncode==0 and new_(l,'v1.0',i['head']) and new_(l,'v1',i['head']) and 'PATCH' not in l,first=True)
release('release: the next one',lambda r,l,i,s:r.returncode==0 and new_(l,'v1.1',i['head']) and move(l,i['head']) and '- feat: two' in s and 'fill in `v1.0`' in s,then=SMALL)
release('release: nothing new',lambda r,l,i,s:r.returncode==0 and l=='' and 'Nothing changed' in s)
release('release: v1.10 comes after v1.9',lambda r,l,i,s:new_(l,'v1.10',i['head']),then=SMALL,after='for n in 2 9; do git tag v1.$n v1.0; done')
release('release: needs a new permission: refused',lambda r,l,i,s:none(r,l) and 'packages: read' in s and 'make it v2' in s,then=NEEDS['a new permission'][0])
release('release: an input changes kind: refused',lambda r,l,i,s:none(r,l) and 'instead of boolean' in s,then=NEEDS['an input of another kind'][0])
release('release: only the real project would break: refused',lambda r,l,i,s:none(r,l) and '- o/scheddy: ' in s and 'compat' not in s,then=SMALL,live=[('build-next.yml','      checks: read\n','')])
release('release: project on an exact commit is not reached',lambda r,l,i,s:r.returncode==0 and move(l,i['head']) and "o/scheddy doesn't point at v1" in s,then=SMALL,live=[('build-next.yml','@v1','@abc'),('pr.yml','@v1','@abc')])
release('release: project unreadable, there is a copy',lambda r,l,i,s:r.returncode==0 and '::warning::' in r.stdout and move(l,i['head']),then=SMALL,unreadable=True)
release('release: project unreadable, no copy: refused',lambda r,l,i,s:none(r,l) and 'Could not read o/scheddy' in s,then=SMALL,unreadable=True,nocopy=True)
release('release: v2 needs its own copies',lambda r,l,i,s:none(r,l) and 'compat/v2 is missing' in s,then={'templates/.github/workflows/build-next.yml':[('@v1','@v2')]})
release('go back',lambda r,l,i,s:r.returncode==0 and move(l,i['one']) and 'refs -f ref' not in l and 'v1 is now v1.0' in s and 'it was v1.1' in s,then=SMALL,version='v1.0',tag_now='v1.1')
release('go back: a project uses something newer: refused',lambda r,l,i,s:none(r,l) and '"extra"' in s and "can't go back" in s,then=OPT,version='v1.0',tag_now='v1.1',live=[('build-next.yml','    with:\n','    with:\n      extra: y\n')])
release('forward again after going back',lambda r,l,i,s:r.returncode==0 and move(l,i['head']) and 'refs -f ref' not in l,then=SMALL,tag_now='v1.1',after='git tag -f v1 v1.0')
for v in('v1.7','v1','main','v1.0; x'): release(f'go back to {v!r}: refused',lambda r,l,i,s:none(r,l),version=v)
# timer.py, with a small web server in place of GitHub.
import importlib.util,threading,io,contextlib
from http.server import BaseHTTPRequestHandler,HTTPServer
from datetime import datetime,timezone
spec=importlib.util.spec_from_file_location('timer',ROOT+'/scripts/timer.py'); timer=importlib.util.module_from_spec(spec); sys.dont_write_bytecode=True; spec.loader.exec_module(timer)
class Hub(BaseHTTPRequestHandler):
    seen=[]; code=204
    def do_POST(s): s.seen.append((s.path,s.headers['Authorization'],json.loads(s.rfile.read(int(s.headers['Content-Length']))))); s.send_response(Hub.code); s.end_headers()
    def log_message(*a): pass
hub=HTTPServer(('127.0.0.1',0),Hub); threading.Thread(target=hub.serve_forever,daemon=True).start()
def tick(d,at,p=None,code=204,args=(),key='k'):
    if p is not None: (d/'web.json').write_text(p if isinstance(p,str) else json.dumps(p))
    os.environ.update(POLICY_URL=(d/'web.json').as_uri(),API_URL=f'http://127.0.0.1:{hub.server_port}',GH_TOKEN=key,no_proxy='127.0.0.1'); Hub.seen=[]; Hub.code=code; out=io.StringIO()
    with contextlib.redirect_stdout(out):
        try: status=timer.main([str(d),*args],now=datetime.fromisoformat(f'2026-12-28T{at}+00:00'))
        except SystemExit as e: status=e.code
    return [x[0].split('/repos/')[1].split('/actions')[0] for x in Hub.seen],status,out.getvalue()
fresh=lambda: Path(tempfile.mkdtemp())
one=lambda **k:{'projects':{'o/r':k}}
d=fresh(); r=tick(d,'10:00:02',one(every=30)); tell('timer: starts a project',r[0]==['o/r'] and r[1]==0,r)
tell('timer: as a timed run, with the key',Hub.seen[0]==('/repos/o/r/actions/workflows/build-next.yml/dispatches','Bearer k',{'ref':'main','inputs':{'timer':True}}),Hub.seen)
r=[tick(d,f'10:{m:02}:02')[0] for m in range(5,60,5)]; tell('timer: every 30, on the half hour',[i for i,x in enumerate(r) if x]==[5],r)
r=tick(d,'10:55:02',one(every=5)); tell('timer: a new setting counts at once',r[0]==['o/r'],r)
r=tick(d,'11:00:02',one(every=120)); tell('timer: slower waits its turn',r[0]==[],r)
r=tick(d,'12:00:02'); tell('timer: and then starts',r[0]==['o/r'],r)
d=fresh(); r=tick(d,'10:00:00',{'every':30,'projects':{'o/a':{},'o/b':{'every':60},'o/c':{'paused':True},'o/d':{'every':False}}}); tell('timer: shared setting, own setting, paused, off',r[0]==['o/a','o/b'],r)
r=tick(d,'10:30:00'); tell('timer: each at its own pace',r[0]==['o/a'],r)
r=tick(fresh(),'10:00:00',{'paused':True,**one(every=30)}); tell('timer: everything paused',r[0]==[],r)
r=tick(fresh(),'10:00:00',one()); tell('timer: no "every", no start',r[0]==[] and r[1]==0,r)
for x in(0,1,-30,'30',2.5,True): r=tick(fresh(),'10:00:00',{'projects':{'o/r':{'every':x},'o/ok':{'every':30}}}); tell(f'timer: typo {x!r} starts nothing, others go on',r[0]==['o/ok'] and r[1]==1 and 'skipped' in r[2],r)
d=fresh(); r=tick(d,'10:00:00',one(every=30),code=403); tell('timer: a refused start is reported',r[1]==1 and 'no Actions access' in r[2],r)
r=tick(d,'10:05:00'); tell('timer: and tried again next time',r[0]==['o/r'],r)
for x in('{oops','[]','{}'): r=tick(d,'10:30:00',x); tell(f'timer: policy.json is {x!r}, uses the last one',r[0]==['o/r'] and 'uses the last one' in r[2],r); (d/'last-starts.json').write_text('{oops')
r=tick(fresh(),'10:00:00','{oops'); tell('timer: no policy.json at all: starts nothing',r[0]==[] and r[1] not in(0,None),r)
r=tick(fresh(),'10:00:00',one(every=30),key=''); tell('timer: no key',r[0]==[] and 'no key' in str(r[1]),r)
d=fresh(); r=tick(d,'10:00:00',one(every=30),args=['--check'],key=''); tell('timer: --check starts nothing',r[0]==[] and 'due now' in r[2] and not (d/'last-starts.json').exists(),r)

# The timer reading usage: Claude Code in its folder, answering /usage.
class Vars(Hub):
    known=set(); refuse=None
    def do_PATCH(s):
        body=json.loads(s.rfile.read(int(s.headers['Content-Length']))); Vars.calls.append((s.command,s.path,body))
        s.send_response(Vars.refuse or (204 if s.path in Vars.known else 404)); s.end_headers()
    def do_POST(s):
        if '/variables' not in s.path: Vars.calls.append(('start',s.path,None)); return Hub.do_POST(s)
        body=json.loads(s.rfile.read(int(s.headers['Content-Length']))); Vars.calls.append((s.command,s.path,body)); Vars.known.add(s.path+'/'+body['name']); s.send_response(201); s.end_headers()
hub=HTTPServer(('127.0.0.1',0),Vars); threading.Thread(target=hub.serve_forever,daemon=True).start()
SAYS='Current session: 12% used \u00b7 resets 5pm (UTC)\nCurrent week (all models): 34.6% used \u00b7 resets Jan 2\nCurrent week (Sonnet only): 90% used'
def signed_in(says,d=None):
    d=d or fresh(); (d/'.local/bin').mkdir(parents=True,exist_ok=True); c=d/'.local/bin/claude'; (d/'says').write_text(says)
    c.write_text('#!/bin/bash\necho "$HOME|${GH_TOKEN-none}|$*" > "$HOME/called"; cat "$HOME/says"\n'); c.chmod(0o755); return d
Vars.calls=[]; d=signed_in(SAYS); r=tick(d,'10:00:00',one(every=30)); V_='/repos/o/r/actions/variables'
tell('timer usage: saved in the project, before it starts',[c[:2] for c in Vars.calls]==[('PATCH',V_+'/CLAUDE_USAGE'),('POST',V_),('start','/repos/o/r/actions/workflows/build-next.yml/dispatches')] and Vars.calls[1][2]=={'name':'CLAUDE_USAGE','value':'five_hour=12 week=34 at=1798452000'} and r[1]==0,(Vars.calls,r))
tell('timer usage: asks /usage, and Claude never gets the key',(d/'called').read_text().startswith(f'{d}|none|-p /usage '),(d/'called').read_text())
Vars.calls=[]; r=tick(d,'10:05:00'); tell('timer usage: every time, also without a start, and quietly',[c[0] for c in Vars.calls]==['PATCH'] and r[2]=='',(Vars.calls,r))
Vars.calls=[]; signed_in('Usage: 0 input, 0 output',d); r=tick(d,'10:30:00'); tell('timer usage: signed out: says so, saves nothing, still starts',[c[0] for c in Vars.calls]==['start'] and 'still signed in' in r[2] and r[1]==0,(Vars.calls,r))
r=tick(d,'10:35:00'); tell('timer usage: signed out: said once',r[2]=='',r)
Vars.refuse=403; r=tick(signed_in(SAYS),'10:00:00',one(every=30)); tell('timer usage: the key may not: says so, still starts',r[0]==['o/r'] and 'no Variables access' in r[2] and r[1]==0,r); Vars.refuse=None
Vars.calls=[]; r=tick(signed_in(SAYS),'10:00:00',one(every=30),args=['--check'],key=''); tell('timer usage: --check shows it, and saves nothing','12% of the 5-hour limit, 34% of the weekly' in r[2] and not Vars.calls,(Vars.calls,r))
Vars.calls=[]; tick(signed_in(SAYS),'10:00:00',{'projects':{'o/p':{'every':30,'paused':True},'o/q':{}}}); tell('timer usage: only projects it starts',Vars.calls==[],Vars.calls)

# Room again after a limit: one extra start.
SAY=lambda a,b:f'Current session: {a}% used\nCurrent week (all models): {b}% used'
def rounds(*steps,**k):
    d=fresh(); got=[]
    for at_,says,code in steps: signed_in(says,d); r=tick(d,at_,one(every=60,**k),code=code); got.append((r[0]==['o/r'] and code==204,'room again' in r[2]))
    return got
N_,X_,Y_=(False,False),(True,False),(True,True)
for n,want,got in (
    ('one extra start, and only one',[X_,N_,Y_,N_],rounds(('10:00:00',SAY(80,5),204),('10:05:00',SAY(75,5),204),('10:10:00',SAY(2,5),204),('10:15:00',SAY(3,5),204))),
    ('the weekly limit counts too',[X_,N_,Y_],rounds(('10:00:00',SAY(5,90),204),('10:05:00',SAY(0,70),204),('10:10:00',SAY(0,0),204))),
    ('never full, no extra start',[X_,N_],rounds(('10:00:00',SAY(69,5),204),('10:05:00',SAY(2,5),204))),
    ('no reading is not room',[X_,N_,Y_],rounds(('10:00:00',SAY(80,5),204),('10:05:00','oops',204),('10:10:00',SAY(2,5),204))),
    ('a failed extra start is tried again',[X_,N_,Y_],rounds(('10:00:00',SAY(80,5),204),('10:05:00',SAY(2,5),500),('10:10:00',SAY(2,5),204))),
    ('its normal turn is not started twice',[X_,Y_,N_],rounds(('10:00:00',SAY(80,5),204),('11:00:00',SAY(2,5),204),('11:05:00',SAY(2,5),204))),
    ("the project's own limit",[X_,N_,Y_],rounds(('10:00:00',SAY(45,5),204),('10:05:00',SAY(40,5),204),('10:10:00',SAY(39,5),204),max_usage=40)),
    ('a typo never lifts the limit',[X_,Y_],rounds(('10:00:00',SAY(75,5),204),('10:05:00',SAY(2,5),204),max_usage='90'))):
    tell('timer room: '+n,got==want,(got,want))

# server/biryani-timer.sh: what lives on the home server.
def server(d,url,args=''): return subprocess.run(['bash','-c',f'{d}/biryani-timer.sh {args}'],env={**os.environ,'TIMER_URL':url,'GH_TOKEN':''},text=True,capture_output=True)
d=fresh(); shutil.copy(ROOT+'/server/biryani-timer.sh',d); (d/'key').write_text('secret-key\n'); (d/'web.json').write_text(json.dumps(one(every=30))); os.environ['POLICY_URL']=(d/'web.json').as_uri(); good='file://'+ROOT+'/scripts/timer.py'; Hub.code=204
Hub.seen=[]; r=server(d,'file:///nowhere'); tell('server: nothing to run yet',r.returncode==1 and not Hub.seen,r)
r=server(d,good); tell('server: fetches the timer and starts a project',r.returncode==0 and len(Hub.seen)==1 and Hub.seen[0][1]=='Bearer secret-key',r)
tell('server: the log never has the key','started' in (d/'timer.log').read_text() and 'secret-key' not in (d/'timer.log').read_text()+r.stdout+r.stderr,r)
(d/'broken').write_text('def oops(')
for n,u in(('unreachable','file:///nowhere'),('broken',(d/'broken').as_uri())):
    (d/'last-starts.json').unlink(); Hub.seen=[]; r=server(d,u); tell(f'server: newest timer {n}, uses the last one',r.returncode==0 and len(Hub.seen)==1,r)
(d/'last-starts.json').unlink(); Hub.code=401; r=server(d,good); tell('server: a failure is passed on',r.returncode==1 and 'expired' in r.stdout,r)
# ---- score.sh ----
def C(on,at,body,who='github-actions[bot]'): return {'user':{'login':who},'created_at':at+'T12:00:00Z','issue_url':f'https://x/issues/{on}','body':body}
BACK='### Review: changes needed\n\n'; SORT='- Done\n\n- B-17: huge <!-- biryani:missed B-17 looks -->\n- B-01: off <!-- biryani:missed B-01 works -->\n\n<!-- biryani:sorted 7 -->'
def score(name,comments,*rows): res.append(run(script('score'),'score: '+name,[('issues/comments?',comments)],{'GITHUB_REPOSITORY':'o/r'},want=lambda r,o,l,t:r.returncode==0 and all(x in r.stdout for x in rows)))
score('counts reviews, rounds and what was missed, per week',[C(5,'2026-12-27',BACK+'x\n\n<!-- biryani:looks -->\n'),C(5,'2026-12-28','### Review: passed\n\nx'),C(6,'2026-12-29',BACK+'x'),C(6,'2026-12-29',BACK+'main moved\n\n<!-- biryani:send-back s -->'),C(6,'2026-12-29',BACK+'The rest was not reviewed yet, because the UAT is not ready'),C(8,'2026-12-30',SORT,'claude[bot]')],
    '| 2026-12-21 | 1 | 1 | 0 | 0 | 0 |','| 2026-12-28 | 2 | 0 | 1 | 1 | 1 |','- B-17: huge (looks, from #8)')
score('only what the loop posted itself',[C(5,'2026-12-27','### Review: passed\n\nx','evil'),C(8,'2026-12-30',SORT,'evil'),C(5,'2026-12-27','### Review: passed','claude[bot]')],'No reviews to count yet.')
TALK=SORT.replace('biryani:sorted 7','biryani:talked all')
score('what a chat marked, under the name of the owner',[{**C(8,'2026-12-30',TALK,'o'),'author_association':'OWNER'}],'| 2026-12-28 | 0 | 0 | 0 | 1 | 1 |')
score('a stranger marks nothing',[{**C(8,'2026-12-30',TALK,'evil'),'author_association':'NONE'}],'No reviews to count yet.')
score('nothing yet',[],'No reviews to count yet.')

# ---- A project with one file per item ----
TPL=Path(ROOT+'/templates/docs/BACKLOG.md').read_text()
IDEA='## Open\n\n| ID | Title | Size | Plan | Feedback | Needs you |\n|--|--|--|--|--|--|\n| B-17 | Trips | S | | | |\n\n## Done\n\n| ID | Title | Plan | Done |\n|--|--|--|--|\n| B-01 | x | | ✅ 2026-01-01 |\n'
def item(i,st='open',body='',**k):
    h=dict(id=i,title=k.pop('title',i+' title'),status=st,size=k.pop('size','S'),**k)
    return '---\n'+''.join(f'{a}: {b}\n' for a,b in h.items())+'---\n'+body
def filed(items,order=(),plans=()):
    """{path: text} of a whole backlog, with the table a script would write"""
    d=Path(tempfile.mkdtemp()); put_(d,{**{f'docs/backlog/{i}.md':x for i,x in items.items()},'docs/backlog/ORDER.md':'# Your order\n\n'+''.join(f'- {i}\n' for i in order),'docs/BACKLOG.md':TPL,**{f'docs/{p}':'plan\n' for p in plans}})
    r=subprocess.run([BK,'table'],cwd=d,text=True,capture_output=True); (d/'docs/BACKLOG.md').write_text(r.stdout); return d
def put_(d,files):
    for p,x in files.items(): (Path(d)/p).parent.mkdir(parents=True,exist_ok=True); (Path(d)/p).write_text(x)
BK=ROOT+'/scripts/backlog.py'; ENV_={**os.environ,'TODAY':'2026-12-30'}
def lines(d): return [x for x in (Path(d)/'docs/BACKLOG.md').read_text().split('\n') if x.startswith('| B-') or x.startswith('| new-')]
def ids_(d): return [x.split('|')[1].strip() for x in lines(d)]

# ---- tests/check_table.py: the format that the other scripts read ----
def format(name,text,*words):
    r=subprocess.run([ROOT+'/tests/check_table.py','-'],input=text,text=True,capture_output=True)
    tell('format: '+name,(r.returncode==1 and len(r.stdout.splitlines())==len(words) and all(w in r.stdout for w in words)) if words else (r.returncode==0 and r.stdout==''),r.stdout+r.stderr)
format('the template is fine',TPL)
format('a filled one is fine',IDEA)
format('dropped items are fine',IDEA.replace('✅ 2026-01-01','✂️ dropped by user'))
format('no Done heading',IDEA.split('## Done')[0],'no "## Done"')
format('a renamed column',IDEA.replace('Needs you','Question'),'header of Open','comes before the header','Open has no header')
format('a cell with a bar in it',IDEA.replace('Trips','Trips | more'),'B-17 has 7 cells instead of 6')
format('a cell too few',IDEA.replace('| S | | | |','| S | | |'),'B-17 has 5 cells')
format('no size',IDEA.replace('| S |','| |'),'S, M or L')
format('feedback that is not ask',IDEA.replace('| S | | |','| S | | yes |'),'"ask" or empty')
format('done without a date',IDEA.replace('✅ 2026-01-01','yes'),'needs "✅ YYYY-MM-DD"')
format('the same ID twice',IDEA.replace('B-01','B-17'),'already on line')
format('a row outside the tables',IDEA+'\n## Later\n\n| B-30 | x |\n','B-30 is outside')
format('no title',IDEA.replace('Trips',''),'no title')

# ---- Branch names: save-idea.sh, check-name.sh, find-strays.sh ----
D1='2026-01-01'; START={'B-17':item('B-17',title='Trips'),'B-01':item('B-01','done',title='x',finished=D1)}
W="printf -- '---\\nid: new-rows\\ntitle: Rows\\nstatus: open\\nsize: M\\n%b---\\n' "
ROW=W+"'feedback: ask\\n' > docs/backlog/new-rows.md; "; T17="sed -i 's/Trips/%s/' docs/backlog/B-17.md"
def idea(name,do,want,args='calendar-rows ../m ../p',later='',prs=[],post='',env={},items=START):
    """do: what the chat did. later: what landed on main meanwhile. want(r, l, git in the project)"""
    seed_=f"cp -r {filed(items,['B-17'],['plans/plan-1-x.md'])}/docs ." if items else f"mkdir docs; printf '%s' '{IDEA}' > docs/BACKLOG.md"  # none: still one table
    d=tempfile.mkdtemp(); Path(d+'/m').write_text('docs: plan rows (B-18)\n\nWhy.\n'); Path(d+'/p').write_text('The text.\n')
    sh(f"git init -q --bare -b main r.git; git clone -q r.git w 2>/dev/null; cd w; {IDENT} mkdir -p src; {seed_}; echo 1 > src/a; git add -A; git commit -qm base; git push -q origin HEAD:main; git switch -qc claude/given",d)
    if later: sh(f'git clone -q r.git o; cd o; {IDENT} {later} git add -A; git commit -qm later; git push -q origin HEAD:main',d)
    q=lambda c:subprocess.run(['bash','-c',c],cwd=d+'/w',text=True,capture_output=True).stdout.strip()
    pre=f'cd {d}/w; git config user.name a; git config user.email a@a; git remote set-url origin https://github.com/o/r.git; export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.{d}/r.git.insteadOf GIT_CONFIG_VALUE_0=https://github.com/o/r.git\n{do}\n'
    q2=lambda c:q(f'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=url.{d}/r.git.insteadOf GIT_CONFIG_VALUE_0=https://github.com/o/r.git; {c}')
    res.append(run(pre+f'$BIRYANI/scripts/save-idea.sh {args}{post}',name,[('pulls?state=all',prs)],env,want=lambda r,o,l,t:want(r,l,q2)))
there=lambda q:q('git ls-remote origin "refs/heads/auto/*" | cut -f2')
def saved(r,l,q): return r.returncode==0 and 'SAVED: https://github.com/o/r/pull/99' in r.stdout and there(q)=='refs/heads/auto/idea-calendar-rows' and 'id: new-rows' in q('git show origin/auto/idea-calendar-rows:docs/backlog/new-rows.md || git show HEAD:docs/backlog/new-rows.md') and q('git status --porcelain')=='' and q('git branch --show-current')=='auto/idea-calendar-rows'
def refused(word,remote=''): return lambda r,l,q:r.returncode==1 and word in r.stderr and 'SAVED:' not in r.stdout and there(q)==remote and 'title=' not in l
PLAN='echo p > docs/plans/plan-2-rows.md; '
idea('idea: saves what was not committed',ROW+PLAN,lambda r,l,q:saved(r,l,q) and 'title=docs: plan rows (B-18)' in l and 'head=auto/idea-calendar-rows' in l and 'draft=false' in l and q('git show --name-only --format= HEAD').split()==['docs/backlog/new-rows.md','docs/plans/plan-2-rows.md'])
idea('idea: saves what was committed',ROW+'git add docs; git commit -qam x; git commit -q --allow-empty -m y',lambda r,l,q:saved(r,l,q) and q('git log --format=%s').split('\n')==['docs: plan rows (B-18)','base'])
idea('idea: held back as a draft',ROW,lambda r,l,q:saved(r,l,q) and 'draft=true' in l,args='--draft calendar-rows ../m ../p')
idea('idea: goes on the newest main',ROW,lambda r,l,q:saved(r,l,q) and q('cat src/a')=='2' and q('git log --format=%s -2').split('\n')[1]=='later',later='echo 2 > src/a;')
idea('idea: from a folder inside the project',ROW+'cd src',saved,args='calendar-rows ../../m ../../p')
idea('idea: code is refused, and stays',ROW+'echo 9 > src/a',lambda r,l,q:refused('src/a')(r,l,q) and q('cat src/a')=='9')
idea('idea: a new file elsewhere is refused',ROW+'echo 9 > src/new',refused('src/new'))
idea('idea: committed code is refused',ROW+'echo 9 > src/a; git add docs; git commit -qam x',refused('src/a'))
idea('idea: a file moved out of plans is refused','git mv docs/plans/plan-1-x.md src/x.md',refused('src/x.md'))
idea('idea: nothing to save','true',refused('nothing differs'))
idea('idea: clash with main, and the change stays',T17%'Trips mine',lambda r,l,q:refused('the same item')(r,l,q) and 'Trips mine' in q('cat docs/backlog/B-17.md'),later=T17%'Trips theirs'+';')
idea('idea: next to an item that changed on main',ROW,lambda r,l,q:saved(r,l,q) and 'size: L' in q('cat docs/backlog/B-17.md'),later="sed -i 's/size: S/size: L/' docs/backlog/B-17.md;")
idea('idea: a broken item is refused',"echo x > docs/backlog/new-rows.md",refused('must start with a header'))
idea('idea: a project that still has one table',ROW,refused('still keeps its backlog in one table'),later='git rm -rq docs/backlog;')
IGN=ROW+"echo pics > .gitignore; git add .gitignore; git commit -qm i; git push -q origin HEAD:main; mkdir -p docs/plans/m/pics; echo x > docs/plans/m/pics/a.png; "
idea('idea: ignored pictures are not left out quietly',IGN,lambda r,l,q:refused('docs/plans/m/pics/a.png')(r,l,q))
idea('idea: ignored pictures, committed on purpose',IGN+'git add -f docs/plans; git commit -qm p',lambda r,l,q:saved(r,l,q) and 'docs/plans/m/pics/a.png' in q('git show --name-only --format= HEAD'))
idea('idea: a Mac folder file is no reason to stop',ROW+"echo .DS_Store > .git/info/exclude; touch docs/plans/.DS_Store",saved)
for bad_ in('Rows','a_b','../x','-a','a--b','a'*41,'"a b"'): idea('idea: topic '+bad_[:8],ROW,refused('NOT SAVED'),args=f'{bad_} ../m ../p')
idea('idea: missing text',ROW,refused('missing or empty'),args='calendar-rows ../m ../nope')
AGAIN='$BIRYANI/scripts/save-idea.sh calendar-rows ../m ../p > /dev/null; '
idea('idea: again finds the pull request',ROW+AGAIN+': > $LOG',lambda r,l,q:r.returncode==0 and 'SAVED: https://x/1' in r.stdout and 'title=' not in l,prs=[{'html_url':'https://x/1'}])
idea('idea: again after no pull request',ROW+AGAIN,saved)
idea('idea: topic used for something else',ROW+AGAIN+"git switch -q claude/given; "+T17%'Trips!',lambda r,l,q:r.returncode==1 and 'already exists with something else' in r.stderr)
idea('idea: no pull request is not saved',ROW+'printf "#!/bin/sh\\nexit 1\\n" > ${FIX%fix}gh',lambda r,l,q:r.returncode==1 and 'HALF SAVED' in r.stderr and 'SAVED: http' not in r.stdout and there(q)!='')

# ---- save-triage.sh: Claude runs it once, after sorting feedback ----
def triage(name,do,want,prs=[],post='',branch='auto/triage-8-77'):
    d=tempfile.mkdtemp()
    sh(f"git init -q --bare -b main r.git; git clone -q r.git w 2>/dev/null; cd w; {IDENT} mkdir -p src .feedback; cp -r {filed(START,['B-17'],['plans/plan-1-x.md'])}/docs .; echo .feedback/ >> .git/info/exclude; echo 1 > src/a; git add -A; git commit -qm base; git push -q origin HEAD:main; git switch -qc {branch}; echo '- Done' > .feedback/reply.md; echo none > .feedback/missed.md; printf '# docs: sort it\\n\\nThe text.\\n' > .feedback/pull-request.md",d)
    q=lambda c:subprocess.run(['bash','-c',c],cwd=d+'/w',text=True,capture_output=True).stdout.strip()
    res.append(run(f'cd {d}/w; git config user.name a; git config user.email a@a\n{do}\n$BIRYANI/scripts/save-triage.sh{post}',name,[('pulls?state=all',prs),('/comments',[])],want=lambda r,o,l,t:want(r,l,q)))
said=lambda l:'issues/8/comments' in l
def kept(r,l,q): return r.returncode==0 and 'SAVED: https://github.com/o/r/pull/99' in r.stdout and there(q)=='refs/heads/auto/triage-8-77' and 'id: new-rows' in q('git show origin/auto/triage-8-77:docs/backlog/new-rows.md') and 'title=docs: sort it' in l and said(l) and q('cat .feedback/comment.md').split('\n')==['- Done','','','Saved in https://github.com/o/r/pull/99.','','<!-- biryani:sorted 77 -->'] and q('cat .feedback/pull-request-text.md')=='The text.'
def unsaved(word): return lambda r,l,q:r.returncode==1 and word in r.stderr and 'SAVED:' not in r.stdout and not said(l) and there(q)=='' and 'title=' not in l
triage('sorted: saves, opens and replies',ROW,kept)
MISSED=ROW+"printf '%s\\n' '- B-17 | looks | the button is <!-- @huge' '' 'B-01 | works | the total is off' > .feedback/missed.md; "
triage('sorted: what a review let through is marked',MISSED,lambda r,l,q:r.returncode==0 and '\n\n**The review should have caught this before you did:**\n- B-17: the button is !-- huge <!-- biryani:missed B-17 looks -->\n- B-01: the total is off <!-- biryani:missed B-01 works -->\n\n<!-- biryani:sorted 77 -->' in q('cat .feedback/comment.md'))
triage('sorted: no word on what was missed',ROW+'rm .feedback/missed.md; ',unsaved('missed.md'))
triage('sorted: a missed line in another format',ROW+"echo 'B-17 was ugly' > .feedback/missed.md; ",unsaved('B-17 was ugly'))
triage('sorted: with a new plan',ROW+'echo p > docs/plans/plan-2-x.md',lambda r,l,q:kept(r,l,q) and q('git show --name-only --format= HEAD').split()==['docs/backlog/new-rows.md','docs/plans/plan-2-x.md'])
triage('sorted: already committed by Claude',ROW+'git add docs; git commit -qam x',lambda r,l,q:kept(r,l,q) and q('git log --format=%s -1')=='x')
triage('sorted: from a folder inside the project',ROW+'cd src',kept)
triage('sorted: nothing had to change','rm .feedback/pull-request.md',lambda r,l,q:r.returncode==0 and 'SAVED: nothing had to change' in r.stdout and said(l) and there(q)=='' and 'title=' not in l and q('cat .feedback/comment.md').endswith('Nothing in the backlog had to change.\n\n<!-- biryani:sorted 77 -->'))
triage('sorted: a touched lock file stays out',ROW+'echo 2 > src/a; git add src/a',lambda r,l,q:kept(r,l,q) and q('git show --name-only --format= HEAD')=='docs/backlog/new-rows.md')
triage('sorted: committed code is refused',ROW+'echo 2 > src/a; git add docs; git commit -qam x',unsaved('src/a'))
triage('sorted: a broken backlog is refused',"sed -i 's/size: S/size: huge/' docs/backlog/B-17.md",unsaved('size must be'))
triage('sorted: no reply yet',ROW+'rm .feedback/reply.md',unsaved('reply.md'))
triage('sorted: no pull request text yet',ROW+'rm .feedback/pull-request.md',unsaved('pull-request.md'))
triage('sorted: only on its own branch',ROW,unsaved('only works on the branch'),branch='auto/run-77')
triage('sorted: a refused push is not saved',ROW+'git remote set-url origin /nowhere',lambda r,l,q:r.returncode==1 and 'refused the push' in r.stderr and not said(l) and 'title=' not in l)
triage('sorted: again finds the pull request',ROW+'$BIRYANI/scripts/save-triage.sh > /dev/null; : > $LOG',lambda r,l,q:r.returncode==0 and 'SAVED: https://x/1' in r.stdout and 'title=' not in l and said(l),prs=[{'html_url':'https://x/1'}])

# ---- finish-talk.sh: the end of a chat about a UAT or a question issue ----
UATI={'user':{'login':'github-actions[bot]'},'labels':[{'name':'playtest'},{'name':'one-item'}],'body':'### 1. A\r\n\r\n- [ ] Good\r\n\r\n### 2. B\r\n'}
PULL={'head':{'ref':'auto/idea-rows'},'state':'open','merged_at':None}
LINK='https://github.com/o/r/pull/5'
def finish(name,args,want,do='',issue=UATI,pull=PULL,com=[]):
    d=tempfile.mkdtemp(); Path(d+'/n').write_text('- The button gets smaller\n'); Path(d+'/m').write_text('none\n')
    sh(f"git init -q -b main w; cd w; {IDENT} mkdir -p src; cp -r {filed(START,['B-17'],['plans/plan-1-x.md'])}/docs .; echo 1 > src/a; git add -A; git commit -qm base; git update-ref refs/remotes/origin/main HEAD; git remote add origin https://github.com/o/r.git",d)
    res.append(run(f'cd {d}/w; {do}\n$BIRYANI/scripts/finish-talk.sh {args}','talk: '+name,[('issues/8/comments',com),('issues/8',issue),('pulls/5',pull)],want=lambda r,o,l,t:want(r,l)))
closes=lambda l:-1<l.find('issues/8/comments -f')<l.find('labels[]=triaged')<l.find('state=closed')
finish('says it, marks it, then closes it',f'8 all {LINK} ../n ../m',lambda r,l:r.returncode==0 and 'DONE:' in r.stdout and closes(l) and f'body=**From a chat with Claude:**\n\n- The button gets smaller\n\nSaved in {LINK}.\n\n<!-- biryani:talked all -->' in l)
finish('from a folder inside the project, number with #',f"'#8' all {LINK} ../../n ../../m",lambda r,l:closes(l),do='cd src')
finish('a merged pull request is fine too',f'8 all {LINK} ../n ../m',lambda r,l:closes(l),pull={**PULL,'state':'closed','merged_at':'x'})
finish('nothing had to change','8 all nothing ../n ../m',lambda r,l:closes(l) and 'Nothing in the backlog had to change.' in l)
finish('only one case: stays open',f'8 1 {LINK} ../n ../m',lambda r,l:r.returncode==0 and 'biryani:talked 1 -->' in l and 'This settles 1.' in l and 'triaged' not in l and 'state=closed' not in l)
finish('what the review should have caught',f'8 all {LINK} ../n ../m',lambda r,l:closes(l) and '- B-17: huge <!-- biryani:missed B-17 looks -->' in l,do="echo 'B-17 | looks | huge' > ../m")
finish('again: not said twice',f'8 all {LINK} ../n ../m',lambda r,l:r.returncode==0 and 'comments -f' not in l and 'state=closed' in l,com=[me(f'**From a chat with Claude:**\r\n\r\n- The button gets smaller\r\n\r\nSaved in {LINK}.\r\n\r\n<!-- biryani:talked all -->')])
def unfinished(word): return lambda r,l:r.returncode==1 and 'NOT FINISHED' in r.stderr and word in r.stderr and 'DONE' not in r.stdout and not any(x in l for x in('comments -f','triaged','state=closed'))
finish('a change that was never saved','8 all nothing ../n ../m',unfinished('B-17.md'),do=T17%'Trips!')
finish('a new item that was never saved','8 all nothing ../../n ../../m',unfinished('new-rows.md'),do=ROW+'cd src')
finish('closed without merging is not saved',f'8 all {LINK} ../n ../m',unfinished('closed without merging'),pull={**PULL,'state':'closed'})
finish('a branch the loop does not pick up',f'8 all {LINK} ../n ../m',unfinished('save-idea.sh'),pull={**PULL,'head':{'ref':'claude/x'}})
finish('a pull request somewhere else','8 all https://github.com/o/other/pull/5 ../n ../m',unfinished('pull request of o/r'))
finish('a case that is not there',f'8 1,3 {LINK} ../n ../m',unfinished('no part 3'))
finish('parts in words',f'8 "case one" {LINK} ../n ../m',unfinished('which parts'))
finish('some other issue',f'8 all {LINK} ../n ../m',unfinished("isn't a UAT"),issue={**UATI,'labels':[{'name':'playtest'}]})
finish('no note',f'8 all {LINK} ../x ../m',unfinished('write what came'))
finish('a missed line in another format',f'8 all {LINK} ../n ../m',unfinished('ugly'),do='echo ugly > ../m')

# ---- land.sh and recheck.sh, in a real repo that stands in for GitHub ----
ABC={'B-01':item('B-01',title='a'),'B-02':item('B-02',title='b'),'B-03':item('B-03',title='c')}; retitle=lambda i,t:f"sed -i 's/^title: .*/title: {t}/' docs/backlog/{i}.md"
def shop(mine,main,hook='',tested='old'):
    """main and auto/run-1, each with a change. tested: old = combined before main moved, new = after"""
    d=tempfile.mkdtemp()
    sh(f"git init -q --bare -b main r.git; git -C r.git config uploadpack.allowAnySHA1InWant true; git clone -q r.git w 2>/dev/null; cd w; {IDENT} mkdir -p src; cp -r {filed(ABC)}/docs .; echo 1 > src/a; git add -A; git commit -qm base; git push -q origin HEAD:main; git switch -qc auto/run-1; {mine}; git add -A; git commit -qm mine; git push -q origin HEAD",d)
    pull=lambda:sh("git fetch -q origin; git switch -q --detach origin/main; git merge -q --no-ff -m pull auto/run-1; git push -q origin HEAD:refs/pull/5/merge -f; git rev-parse HEAD",d+'/w').split()[-1]
    if tested=='old': seen=pull()
    sh(f"git switch -q main; {main}; git add -A; git commit -q --allow-empty -m theirs; git push -q origin main",d+'/w')
    if tested=='new': seen=pull()
    if hook: Path(d+'/r.git/hooks/pre-receive').write_text('#!/bin/sh\n'+hook); os.chmod(d+'/r.git/hooks/pre-receive',0o755)
    return d,seen if tested else ''
def git_in(d): return lambda c:subprocess.run(['bash','-c',c],cwd=d+'/r.git',text=True,capture_output=True).stdout.strip()
def lands(name,mine,main,want,env={},state='open',settings='{"checks":["true"]}',shows=True,hook='',tested='old',code=None,pre=''):
    d,seen=shop(mine,main,hook,tested); q=git_in(d); head=q('git rev-parse auto/run-1')
    res.append(run(f"echo '{settings}' > settings.json\n{pre}"+(code or M),'land: '+name,[('pulls?state=open',[]),('pulls/5/files',[{'filename':'src/a'}]),('pulls/5',{'title':'feat: "x" $(y)','merged':shows,'state':state,'draft':False,'head':{'sha':head}})],{**E,'SHA':head,'GITHUB_SHA':seen,'PROJECT_URL':d+'/r.git','GH_TOKEN':'t',**env},want=lambda r,o,l,t:want(r,o,l,q)))
ONE,TWO=retitle('B-01','a2')+'; echo 2 > src/a',retitle('B-02','b2')
def onto(r,o,l,q): return r.returncode==0 and 'sha='+q('git rev-parse main') in o and 'assignees' not in l and 'a2' in q('git show main:docs/BACKLOG.md') and 'b2' in q('git show main:docs/BACKLOG.md') and q('git show main:src/a')=='2' and q('git log -1 --format=%s%n%b main').split('\n')[:2]==['Merge pull request #5 from o/auto/run-1','feat: "x" $(y)'] and q('git rev-parse main^2')==q('git rev-parse auto/run-1') and q('git log -1 --format=%s main^1')=='theirs'
kept=lambda r,o,l,q:r.returncode==0 and not any(x.startswith('sha=') for x in o) and 'DELETE' not in l and q('git log -1 --format=%s main')=='theirs'
asks_=lambda *a:kept(*a) and 'biryani:recheck' in a[2] and 'assignees' not in a[2]
back=lambda *a:kept(*a) and 'biryani:send-back' in a[2] and 'assignees' not in a[2]
MORE=TWO+'; echo 3 > src/b'
lands('only the backlog moved, next to it (Scheddy #129): lands at once',ONE,TWO,lambda *a:onto(*a) and 'DELETE' in a[2])
lands('main did not move',ONE,TWO,onto,tested='new')
lands('code moved: not without checking again',ONE,MORE,asks_)
lands('code moved before the checks ran: lands',ONE,'echo 3 > src/b;'+TWO,onto,tested='new')
lands('not known what was checked: checks again',ONE,TWO,asks_,tested='')
lands('checked something else: checks again',ONE,TWO,asks_,env={'GITHUB_SHA':'0'*40})
lands('you closed it during the review: stays out',ONE,TWO,lambda r,o,l,q:r.returncode==0 and 'closed' in r.stderr and 'assignees' in l and 'Merge pull request' not in q('git log --format=%s main'),state='closed')
lands('GitHub never shows it as merged: closed, so the loop goes on',ONE,TWO,lambda *a:onto(*a) and 'DELETE' not in a[2] and 'pulls/5 -f state=closed' in a[2],shows=False)
lands('the same code changed: back to Claude',ONE,'echo 9 > src/a',back)
lands('the same item changed: back to Claude',ONE,retitle('B-01','zz'),back)
lands('main is protected: yours',ONE,TWO,lambda *a:kept(*a) and 'assignees' in a[2],hook='exit 1')
lands('GitHub refuses once: starts over',ONE,TWO,onto,hook='[ -e ran ] || { touch ran; exit 1; }')
# Someone lands code while land.sh is about to push. The push must fail, and not go in untested.
RACE='''[ -e ran ] && exit 0; touch ran; unset GIT_QUARANTINE_PATH GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
b=$(echo 5 | git hash-object -w --stdin); GIT_INDEX_FILE=i git read-tree main; GIT_INDEX_FILE=i git update-index --add --cacheinfo 100644,$b,src/c
git update-ref refs/heads/main $(GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a git commit-tree $(GIT_INDEX_FILE=i git write-tree) -p main -m theirs)
'''
lands('code lands in the very moment of the push: checks again',ONE,TWO,lambda *a:asks_(*a) and a[3]('git show main:src/c')=='5',hook=RACE)

RC=script('recheck'); SETS=lambda *c:json.dumps({'setup':['echo hi > installed'],'checks':list(c)})
def again(name,want,*checks,main=MORE,**k):
    lands('again: '+name,ONE,main,want,settings=SETS(*checks),code='git clone -q $PROJECT_URL work; cd work\n'+RC,**k)
on=lambda *a:onto(*a) and 'carry_on=yes' in a[1]
again('both together pass: lands',on,'test "$(cat src/a src/b | paste -sd -)" = 2-3','grep -q a2 docs/backlog/B-01.md && grep -q b2 docs/backlog/B-02.md','test -e installed')
again('together they fail: back to Claude, with the reason',lambda *a:back(*a) and 'grep nope src/a' in a[2] and 'why it failed' in a[2] and 'carry_on=yes' in a[1],'true','echo why it failed; grep nope src/a')
again('a clash since: back to Claude',back,'true',main='echo 9 > src/a')
again('checks never get the key',on,'test -z "${GH_TOKEN:-}"')
again('checks that read input do not eat the list',lambda *a:back(*a),'cat','false')
again('main moves while checking: checks that too',lambda *a:onto(*a) and a[0].stdout.count('::group::')==2 and a[3]('git show main:src/c')=='5','true',hook=RACE)
again('main keeps moving: waits, nothing lands',lambda r,o,l,q:r.returncode==0 and o==[] and 'keeps moving' in r.stdout and 'Merge pull' not in q('git log --format=%s main') and 'comments' not in l,'true',hook=RACE.replace('[ -e ran ] && exit 0; touch ran;','').replace('echo 5','date +%N'))
again('the list of checks is gone: lands like before, and says so',lambda *a:onto(*a) and '::warning::' in a[0].stdout)
again('closed meanwhile: fails, never lands',lambda r,o,l,q:r.returncode==1 and 'Merge pull' not in q('git log --format=%s main'),'true',state='closed')
SE='$BIRYANI/scripts/settings.sh'
for n,x,ok in(('a list',['a "b" | c'],1),('nothing',None,1),('text','npm test',0),('an empty command',[' '],0),('two lines',['a\nb'],0)):
    res.append(run(SE,f'settings: checks is {n}',[('contents/',{'checks':x})],{},want=lambda r,o,l,t,ok=ok:(r.returncode==0)==bool(ok)))

# Four changes land at the same moment, over and over. Each passes by itself, but together
# they can break the project: there may never be more things than the limit says. Whatever
# order they land in, no version of main may ever break that, and no change to the backlog may get lost.
import random
def rush(seed):
    rnd=random.Random(seed); d=tempfile.mkdtemp(); rule='test $(ls src/x* 2>/dev/null | wc -l) -le $(cat src/limit)'
    rows={f'B-0{i}':item(f'B-0{i}',title='t') for i in range(1,7)}; names=[1,2,3,4]
    make="git init -q --bare -b main r.git; git -C r.git config uploadpack.allowAnySHA1InWant true; git clone -q r.git w 2>/dev/null; cd w; "+IDENT+f" mkdir -p src; cp -r {filed(rows)}/docs .; echo 2 > src/limit; git add -A; git commit -qm base; git push -q origin HEAD:main; "
    for i in names:
        make+=f"git switch -q main; git switch -qc auto/run-{i}; {retitle(f'B-0{i+1}',f't{i}')}; "+(f"touch src/x{i}; " if rnd.random()<.8 else '')+(f"echo {rnd.randint(3,4)} > src/limit; " if rnd.random()<.12 else '')+f"git add -A; git commit -qm c{i}; git push -q origin HEAD; "
    sh(make,d); q=git_in(d); todo=[]
    for i in names:
        w=f'{d}/{i}'; os.mkdir(w); Path(w+'/gh').write_text(FAKE); os.chmod(w+'/gh',0o755); open(w+'/log','w').close(); head=q(f'git rev-parse auto/run-{i}')
        Path(w+'/settings.json').write_text(json.dumps({'checks':[rule]})); Path(w+'/fix').write_text(json.dumps({'get':[('pulls?state=open',[]),('pulls/',{'title':f'c{i}','merged':True,'state':'open','draft':False,'head':{'sha':head}})]}))
        e={**os.environ,'PATH':w+':'+os.environ['PATH'],'FIX':w+'/fix','LOG':w+'/log','RUNNER_TEMP':w,'BIRYANI':ROOT,'WAIT':'0','GITHUB_OUTPUT':w+'/out','GITHUB_STEP_SUMMARY':w+'/sum','GITHUB_REPOSITORY':'o/r','GITHUB_REPOSITORY_OWNER':'o','PR':str(i),'SHA':head,'BRANCH':f'auto/run-{i}','PROJECT_URL':d+'/r.git','GH_TOKEN':'t'}
        todo.append((i,w,subprocess.Popen(['bash','-ec','git clone -q $PROJECT_URL work; cd work; for run in 1 2 3 4; do $BIRYANI/scripts/recheck.sh | tee ../said; grep -q "keeps moving" ../said || break; done'],env=e,cwd=w,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)))
    logs={i:x.communicate()[0] for i,w,x in todo}
    on_={i for i in names if q(f'git merge-base --is-ancestor auto/run-{i} main && echo y')}; sent={i for i,w,x in todo if 'send-back' in Path(w+'/log').read_text()}; late=set(names)-on_-sent
    broken=[c for c in q('git rev-list --first-parent main').split() if subprocess.run(['bash','-c',f'git clone -q r.git c-{c}; cd c-{c}; git checkout -q {c}; {rule}'],cwd=d,capture_output=True).returncode]
    final=q('git show main:docs/BACKLOG.md'); wrong=[i for i in names if (f'| B-0{i+1} | t{i} |' in final)!=(i in on_)]
    return not broken and not wrong and not late and not on_&sent and on_,(seed,broken,wrong,on_,sent,late,logs)
if ONLY in 'rush':
    out=[rush(s) for s in range(6)]; tell('rush: main never breaks, and nothing is lost or left without a word',all(x[0] for x in out),[x[1] for x in out if not x[0]])
    tell('rush: some landed and some were sent back, so this tested something',sum(len(x[1][3]) for x in out)>6 and sum(len(x[1][4]) for x in out)>2,[x[1][3:6] for x in out])

# ---- One file per item: backlog.py, and how things land with it ----
def checks(name,items,*words,order=(),plans=(),chat=False):
    d=filed(items,order,plans); r=subprocess.run([BK,'check',*(['--chat'] if chat else [])],cwd=d,text=True,capture_output=True)
    tell('files: '+name,(r.returncode==1 and len(r.stdout.splitlines())==len(words) and all(w in r.stdout for w in words)) if words else (r.returncode==0 and r.stdout==''),r.stdout+r.stderr)
one_={'B-01':item('B-01','done',finished=D1),'B-02':item('B-02')}
checks('fine',one_,order=['B-02','B-01'])
checks('text below the header is never read',{'B-02':item('B-02',body='\nstatus: done\ndepends_on: B-99\n---\nid: x\n')})
checks('an unknown line',{'B-02':item('B-02',color='red')},'"color: red" is not one of')
checks('a line that is no field',{'B-02':item('B-02').replace('size','oops\nsize')},'"oops" is not one of')
checks('the same line twice',{'B-02':item('B-02').replace('size','title: x\nsize')},'title is there twice')
checks('another ID than the file',{'B-02':item('B-03')},'its id must be B-02')
checks('a wrong status, size, type and feedback',{'B-02':item('B-02','shipped',size='XL',type='bug',feedback='yes')},'status must be','size must be','type must be','feedback must be')
checks('a bar',{'B-02':item('B-02',title='a | b')},"can't contain")
checks('a date that does not exist',{'B-01':item('B-01','done',finished='2026-02-30')},'must be a date')
checks('dropped without a reason',{'B-02':item('B-02','dropped')},'say why')
checks('a plan that is not there',{'B-02':item('B-02',plan='[Plan](plans/x.md)')},'a file that exists')
checks('a plan that is there',{'B-02':item('B-02',plan='[Plan](plans/x.md)')},plans=['plans/x.md'])
checks('depends on nothing that exists',{'B-02':item('B-02',depends_on='B-77')},"B-77, which doesn't exist")
checks('words under depends_on',{'B-02':item('B-02',depends_on='the new menu')},'only IDs')
checks('two that wait for each other',{'B-02':item('B-02',depends_on='B-03'),'B-03':item('B-03',depends_on='B-02')},'B-02 -> B-03 -> B-02')
checks('a circle of four, with a way in',{f'B-0{i}':item(f'B-0{i}',depends_on=x) for i,x in((1,'B-02'),(2,'B-03'),(3,'B-04'),(4,'B-05'),(5,'B-02'))},'B-02 -> B-03 -> B-04 -> B-05 -> B-02')
checks('needs itself',{'B-02':item('B-02',depends_on='B-02')},'B-02 -> B-02')
checks('done before what it needs',{'B-02':item('B-02'),'B-03':item('B-03','done',finished=D1,depends_on='B-02')},"can't be done before B-02")
checks('the order: more than an ID',one_,'only "- B-17"',order=['B-02 because I say so'])
checks('the order: twice, and unknown',one_,'is there twice',"B-50 doesn't exist",order=['B-02','B-02','B-50'])
gone_={'B-02':item('B-02','dropped',reason='no'),'B-03':item('B-03',depends_on='B-02')}
checks('drops what another needs, in a chat: refused',gone_,'it needs B-02, which was dropped',chat=True)
checks('the same, but it asks',{**gone_,'B-03':item('B-03',depends_on='B-02',needs_you='And now?')},chat=True)

# The order.
def sorted_(name,items,want,order=()): d=filed(items,order); tell('order: '+name,ids_(d)==want.split(),lines(d))
sorted_('fixes, then what unblocks most, then small, then old',{'B-01':item('B-01',size='L'),'B-02':item('B-02',size='S'),'B-03':item('B-03',size='S'),'B-04':item('B-04',size='L',type='fix'),'B-05':item('B-05',size='L'),'B-06':item('B-06',depends_on='B-05'),'B-07':item('B-07',depends_on='B-06')},'B-04 B-05 B-06 B-02 B-03 B-07 B-01')
sorted_('yours first',{f'B-0{i}':item(f'B-0{i}') for i in range(1,5)},'B-04 B-02 B-01 B-03',order=['B-04','B-02'])
sorted_('what yours needs goes before it',{'B-01':item('B-01'),'B-02':item('B-02',depends_on='B-03'),'B-03':item('B-03',size='L')},'B-03 B-02 B-01',order=['B-02'])
d=filed({'B-02':item('B-02'),'B-03':item('B-03',depends_on='B-02, B-01'),'B-01':item('B-01','done',finished=D1)}); tell('order: the loop skips what waits, and nobody is asked',lines(d)[1]=='| B-03 | B-03 title | S | | | After B-02 |',lines(d))

# Landing, in a real repo. Each side changes the same base.
def meet(items,main,mine,order=(),plans=(),chat=False):
    """What main becomes when 'mine' lands on 'main': (exit code, what it says, folder, numbers)"""
    d=filed(items,order,plans); sh(f'git init -q -b main; {IDENT} git add -A; git commit -qm base; git switch -qc mine',d)
    apply=lambda c:[(Path(d)/p).unlink() if x is None else put_(d,{p:x}) for p,x in c.items()]
    apply(mine); sh('git add -A; git commit -qm mine --allow-empty; git switch -q main',d); apply(main)
    t=subprocess.run([BK,'table'],cwd=d,text=True,capture_output=True).stdout; (d/'docs/BACKLOG.md').write_text(t); sh('git add -A; git commit -qm theirs --allow-empty',d)
    x=subprocess.run(['git','merge-tree','--write-tree','main','mine'],cwd=d,text=True,capture_output=True)
    if x.returncode: return 'clash',x.stdout,d,''
    r=subprocess.run([BK,'land',x.stdout.strip(),'main','mine'],cwd=d,text=True,capture_output=True,env={**ENV_,'NUMBERS':str(d/'n'),**({'CHAT':'yes'} if chat else {})})
    if r.returncode==0: sh(f'git read-tree {r.stdout.strip()}; rm -rf docs; git checkout-index -a',d)
    return r.returncode,r.stderr,d,(d/'n').read_text() if (d/'n').exists() else ''
F=lambda i:f'docs/backlog/{i}.md'; at=lambda d,i:(d/F(i)).read_text(); same_check=lambda d:subprocess.run([ROOT+'/tests/check_table.py','docs/BACKLOG.md'],cwd=d,capture_output=True).returncode==0
base_={'B-79':item('B-79',plan='[Plan](plans/t.md)'),'B-80':item('B-80')}; P_=['plans/t.md']
r=meet(base_,{F('B-94'):item('B-94')},{F('new-rows'):item('new-rows',depends_on='B-79, new-rows-2',body='See new-rows-2.\n'),F('new-rows-2'):item('new-rows-2'),'docs/plans/rows.md':'new-rows needs new-rows-2, not my-new-rows.\n'},plans=P_)
tell('land: numbers are given out when it lands (Scheddy B-94)',r[0]==0 and 'depends_on: B-79, B-96' in at(r[2],'B-95') and 'See B-96.' in at(r[2],'B-95') and (r[2]/'docs/plans/rows.md').read_text()=='B-95 needs B-96, not my-new-rows.\n' and 'written: 2026-12-30' in at(r[2],'B-95') and r[3].split('\n')[0]=='- B-95: new-rows title' and not list(r[2].glob('docs/backlog/new-*')) and same_check(r[2]),r)
r=meet({'B-02':item('B-02'),'B-09':item('B-09','dropped',reason='x')},{},{F('new-a'):item('new-a')}); tell('land: a number of something dropped is never used again',r[0]==0 and (r[2]/F('B-10')).exists(),r)
r=meet(base_,{F('B-80'):item('B-80',needs_you='Which? Options: a; b')},{F('B-79'):item('B-79','done',plan='[Plan](plans/t.md)')},plans=P_)
tell('land: finishing one next to an answer (Scheddy #129, B-80)',r[0]==0 and 'finished: 2026-12-30' in at(r[2],'B-79') and '| B-79 | B-79 title | [Plan](plans/t.md) | ✅ 2026-12-30 |' in lines(r[2]) and '| B-80 | B-80 title | S | | | Which? Options: a; b |' in lines(r[2]),r)
dn=item('B-79','done',plan='[Plan](plans/t.md)')
r=meet(base_,{F('B-79'):item('B-79',plan='[Plan](plans/t.md)',needs_you='On hold: may be replaced')},{F('B-79'):dn},plans=P_); tell('land: put on hold while it was being built (Scheddy B-79)',r[0] in(4,'clash') and (r[0]=='clash' or 'On hold' in r[1]),r)
r=meet(base_,{F('B-79'):item('B-79',plan='[Plan](plans/t.md)').replace('B-79 title','Another title')},{F('B-79'):dn},plans=P_); tell('land: reworded while it was being built',r[0] in(2,'clash'),r)
r=meet(base_,{F('B-80'):item('B-80',title='Reworded')},{F('B-80'):item('B-80',needs_you='Which?')},plans=P_); tell('land: two change the same item in different places',r[0]==2 and 'B-80 was changed on main as well' in r[1],r)
r=meet(base_,{'docs/plans/t.md':'plan\nand more\n'},{F('B-79'):dn},plans=P_); tell('land: its plan changed while it was being built',r[0]==2 and 'the plan of B-79' in r[1],r)
r=meet(base_,{'docs/plans/t.md':'plan\nand more\n'},{F('B-80'):item('B-80','done')},plans=P_); tell('land: another plan changed: fine',r[0]==0,r)
# The owner's first scenario, both ways round.
drop={F('B-80'):item('B-80','dropped',reason='not needed')}; adds={F('new-x'):item('new-x',depends_on='B-80')}
for n,a,b in(('dropped first',drop,adds),('added first',{F('B-81'):item('B-81',depends_on='B-80')},drop)):
    r=meet(base_,a,b,plans=P_); tell('land: one drops what another needs, '+n+': it asks',r[0]==0 and 'needs_you: This needs B-80 (B-80 title), which was dropped. What now? Options: Drop' in at(r[2],'B-81') and 'which was dropped. What now?' in [x for x in lines(r[2]) if 'B-81' in x][0] and same_check(r[2]),r)
    r=meet(base_,a,b,plans=P_,chat=True); tell('land: the same from a chat, '+n+': refused',r[0]==2 and 'Ask the user' in r[1],r)
r=meet(base_,{F('B-79'):item('B-79',plan='[Plan](plans/t.md)',depends_on='B-80')},{F('B-80'):item('B-80',depends_on='B-79')},plans=P_); tell('land: together they wait for each other',r[0]==2 and 'wait for each other' in r[1],r)
r=meet(base_,{},{F('B-80'):None},plans=P_); tell('land: a deleted item',r[0]==2 and 'was deleted' in r[1],r)
r=meet(base_,{},{'docs/BACKLOG.md':'mine\n'},plans=P_); tell('land: the table edited by hand',r[0]==2 and 'written by a script' in r[1],r)
r=meet(base_,{F('B-79'):item('B-79','done',plan='[Plan](plans/t.md)')},{'docs/backlog/ORDER.md':'- B-80\n- B-79\n'},plans=P_); tell('land: a new order while the first one ships',r[0]==0 and ids_(r[2])==['B-80','B-79'],r)

# In a branch, before anything lands.
def branch(name,change,want):
    d=filed({**one_,'B-20':item('B-20',feedback='ask')}); sh(f'git init -q -b main; {IDENT} git add -A; git commit -qm a; git update-ref refs/remotes/origin/main HEAD; git switch -qc b',d); [(d/p).unlink() if x is None else put_(d,{p:x}) for p,x in change.items()]; sh('git add -A; git commit -qm b',d)
    a,b=(subprocess.run(x,cwd=d,text=True,capture_output=True,env={**os.environ,'BIRYANI':ROOT}) for x in([BK,'check'],[ROOT+'/scripts/check-uat.sh'])); tell('branch: '+name,want(a,b),(a,b))
branch('a new item',{F('new-a'):item('new-a')},lambda a,b:a.returncode==0 and b.returncode==0)
branch('a number it picked itself',{F('B-21'):item('B-21')},lambda a,b:a.returncode==1 and 'hands out numbers' in a.stdout)
branch('the order deleted',{'docs/backlog/ORDER.md':None},lambda a,b:a.returncode==1 and 'ORDER.md was deleted' in a.stdout)
branch('the table by hand',{'docs/BACKLOG.md':'x\n'},lambda a,b:a.returncode==1 and 'written by a script' in a.stdout)
branch('done without its UAT',{F('B-20'):item('B-20','done',feedback='ask')},lambda a,b:a.returncode==0 and b.returncode==1 and 'B-20.md is missing' in b.stdout)
branch('done with its UAT',{F('B-20'):item('B-20','done',feedback='ask'),'docs/uat/B-20.md':head_+ok_case%1},lambda a,b:a.returncode==0 and b.returncode==0)

# The whole way: a chat saves, merge.sh lands.
def whole(name,main,mine,want,chats=(),code=None,**env):
    """chats: other open pull requests, as (number, what differs in it from the pull request's own fields)"""
    d=filed({**base_,'B-20':item('B-20')},plans=P_); add=lambda c:[put_(d,{p:x}) for p,x in c.items()]
    sh(f"git init -q -b main; {IDENT} git add -A; git commit -qm base; git clone -q --bare . r.git; git -C r.git config uploadpack.allowAnySHA1InWant true; git remote add origin $PWD/r.git; git switch -qc auto/run-1",d)
    add(mine); sh('git add docs; git commit -qm mine; git push -q origin HEAD; git switch -q main',d)
    add(main); sh("git add docs; git commit -qm theirs --allow-empty; git push -q origin main; git switch -q --detach; git merge -q --no-ff -m pull auto/run-1; git push -q origin HEAD:refs/pull/5/merge",d); q=git_in(str(d)); head=q('git rev-parse auto/run-1'); others=[]
    for n,(files_,more) in enumerate(chats,7):
        sh('git switch -q --detach main~1',d); add(files_); sh(f'git add docs; git commit -qm chat; git push -q origin HEAD:refs/heads/auto/idea-{n}',d)
        others.append({'number':n,'draft':False,'head':{'ref':f'auto/idea-{n}','sha':q(f'git rev-parse auto/idea-{n}'),'repo':{'full_name':'o/r'}},'base':{'repo':{'full_name':'o/r'}},**more})
    if env.get('SEEN'): env['SEEN']=q('git rev-parse '+env['SEEN'])
    res.append(run("echo '{\"checks\":[\"true\"]}' > settings.json\n"+(code or M),'whole: '+name,[('pulls?state=open',others),('pulls/5/files',[{'filename':'docs/BACKLOG.md'}]),('pulls/5',{'title':'t','merged':True,'state':'open','draft':False,'head':{'sha':head}})],{**E,'SHA':head,'GITHUB_SHA':q('git rev-parse refs/pull/5/merge'),'PROJECT_URL':str(d/'r.git'),'GH_TOKEN':'t',**env},want=lambda r,o,l,t:want(r,o,l,q)))
swap=lambda i,a,b:{F(i):base_[i].replace(a,b)}
whole('a new item lands, and the pull request says its number',swap('B-80','size: S','size: S\nneeds_you: Q?'),{F('new-a'):item('new-a',title='Rows')},lambda r,o,l,q:'sha='+q('git rev-parse main') in o and 'In the backlog now:' in l and '- B-81: Rows' in l and '| B-81 | Rows |' in q('git show main:docs/BACKLOG.md'))
whole('on hold: it is yours, and can be tried again',{F('B-79'):base_['B-79'].replace('\n---\n','\nneeds_you: On hold\n---\n')},swap('B-79','status: open','status: done'),lambda r,o,l,q:r.returncode==0 and o==[] and 'labels[]=needs-you' in l and 'On hold' in l and 'biryani:recheck' in l)
whole('its plan changed: back to Claude, with the reason',{'docs/plans/t.md':'other\n'},swap('B-79','status: open','status: done'),lambda r,o,l,q:r.returncode==0 and o==[] and 'the plan of B-79, was changed' in l and 'biryani:send-back' in l)
def chat(name,do,want,then='',**k):
    idea('chat: '+name,do,want,items={'B-17':item('B-17'),'B-18':item('B-18')},**k)
chat('a new item, without a number',W+"'' > docs/backlog/new-rows.md",lambda r,l,q:r.returncode==0 and 'SAVED: ' in r.stdout and 'get their number' in r.stdout and 'id: new-rows' in q('git show HEAD:docs/backlog/new-rows.md'))
chat('depends on nothing that exists',W+"'depends_on: B-55\\n' > docs/backlog/new-rows.md",refused("B-55, which doesn't exist"))
chat('the table by hand',"echo x >> docs/BACKLOG.md",refused('written by a script'))
chat('drops what another needs',"sed -i 's/^status: open/status: dropped/; s/^size/reason: no\\nsize/' docs/backlog/B-17.md; sed -i 's/^size/depends_on: B-17\\nsize/' docs/backlog/B-18.md",refused('Ask the user'))
idea('chat: started before the project was converted',"sed -i 's/^| B-17.*/&\\n| B-18 | Rows | M | | ask | |/' docs/BACKLOG.md",refused('one file per item'),items=None,later=f"cp -r {filed(START,['B-17'])}/docs .;")

# A hold counts as soon as its pull request is open (Scheddy B-79).
DONE79=swap('B-79','status: open','status: done'); HOLD={F('B-79'):base_['B-79'].replace('\n---\n','\nneeds_you: On hold: may be replaced\n---\n')}
waits=lambda r,o,l,q:r.returncode==0 and o==[] and 'labels[]=needs-you' in l and '#7' in l and 'biryani:recheck' in l and q('git log -1 --format=%s main')=='theirs'
in_=lambda r,o,l,q:r.returncode==0 and 'sha='+q('git rev-parse main') in o and 'needs-you' not in l
whole('a chat is putting it on hold right now',{},DONE79,waits,[(HOLD,{})])
whole('a chat is dropping it right now',{},DONE79,waits,[({F('B-79'):base_['B-79'].replace('status: open','status: dropped').replace('\n---\n','\nreason: replaced\n---\n')},{})])
whole('a hold you keep as a draft does not count yet',{},DONE79,in_,[(HOLD,{'draft':True})])
whole('a hold from a fork does not count',{},DONE79,in_,[(HOLD,{'head':{'ref':'auto/idea-7','sha':'0'*40,'repo':{'full_name':'evil/r'}}})])
whole('a hold on another item does not matter',{},DONE79,in_,[({F('B-80'):base_['B-80'].replace('\n---\n','\nneeds_you: On hold\n---\n')},{})])
# The same idea twice, in other words.
NEW_={F('new-a'):item('new-a',title='Shade the row under the mouse',depends_on='B-80')}; CAME={F('B-81'):item('B-81',title='Highlight the hovered row')}
first=lambda r,o,l,q:r.returncode==0 and o==[] and 'biryani:recheck' in l and 'first compares them' in l and q('git log -1 --format=%s main')=='theirs'
whole('another item landed since the review: compare first',CAME,NEW_,first)
whole('the review saw that item: lands',CAME,NEW_,in_,SEEN='main')
whole('a review that saw nothing newer',CAME,NEW_,first,SEEN='main~1')
whole('the item was finished since, nothing new: lands',DONE79,NEW_,in_)
whole('it adds nothing itself: lands',CAME,DONE79,in_)
CI_=lambda answer,more='':'git clone -q $PROJECT_URL work; cd work\n('+script('compare-ideas')+")\ncat .feedback/compare.md 2> /dev/null || true; git status --porcelain; export SEEN=$(sed -n 's/^seen=//p' $GITHUB_OUTPUT) RESULT='"+answer+"'\n"+more+RC
SAME_=lambda *x:json.dumps({'same':[{'new':a,'same_as':b} for a,b in x]})
def held_(q,*words): x=q('git show main:docs/backlog/B-82.md'); return all(w in x for w in words) and 'status: open' in x and '| B-82 | Shade' in q('git show main:docs/BACKLOG.md')
whole('compared, not the same: lands',CAME,NEW_,lambda r,o,l,q:in_(r,o,l,q) and '## new-a: Shade' in r.stdout and '## B-81: Highlight the hovered row (open)' in r.stdout and '?? ' not in r.stdout and 'needs_you' not in q('git show main:docs/backlog/B-82.md') and 'carry_on=yes' in o,code=CI_(SAME_()))
whole('compared, the same: lands on hold with a question',CAME,NEW_,lambda r,o,l,q:in_(r,o,l,q) and held_(q,'needs_you: This looks the same as B-81 (Highlight the hovered row), which was added in the meantime. What now? Options: Drop this one; Build both') and 'needs_you' not in q('git show main:docs/backlog/B-81.md'),code=CI_(SAME_(('new-a','B-81'))))
whole('the same as something finished',{F('B-81'):item('B-81','done',title='Hover',finished=D1)},NEW_,lambda r,o,l,q:in_(r,o,l,q) and held_(q,'which was finished in','Options: Drop this one; Build it anyway'),code=CI_(SAME_(('new-a','B-81'))))
whole('the same, and it already asks something',CAME,{F('new-a'):item('new-a',title='Shade the row',needs_you='Which? Options: a; b')},lambda r,o,l,q:in_(r,o,l,q) and held_(q,'If it is, say so. Which? Options: a; b'),code=CI_(SAME_(('new-a','B-81'))))
whole('an answer that makes no sense changes nothing',CAME,NEW_,lambda r,o,l,q:in_(r,o,l,q) and 'needs_you' not in q('git show main:docs/backlog/B-82.md')+q('git show main:docs/backlog/B-80.md'),code=CI_(SAME_(('new-a','B-99'),('B-80','B-81'),('new-a','new-a'),('new-z','B-81'))))
for n,a in(('no answer',''),('half an answer','{}'),('nonsense','{"same":"x"}')): whole('compared, but '+n+': a failed run, and nothing lands',CAME,NEW_,lambda r,o,l,q:r.returncode==1 and "didn't finish comparing" in r.stdout and q('git log -1 --format=%s main')=='theirs',code=CI_(a))
whole('another item lands while Claude compares: once more',CAME,NEW_,lambda r,o,l,q:r.returncode==0 and 'carry_on=yes' in o and 'More items landed' in r.stdout and q('git log -1 --format=%s main')=='third',
      code=CI_(SAME_(),"(git clone -q $PROJECT_URL ../o; cd ../o; sed 's/B-81/B-90/; s/Highlight/Other/' docs/backlog/B-81.md > docs/backlog/B-90.md; git add -A; git -c user.name=a -c user.email=a@a commit -qm third; git push -q origin main) 2>/dev/null\n"))
whole('nothing to compare: no Claude',{'docs/plans/z.md':'z\n'},NEW_,lambda r,o,l,q:in_(r,o,l,q) and 'Nothing to compare' in r.stdout and not any(x.startswith('seen=') for x in o),code=CI_(''))
# The same between two chats: this one knows what the user wants, so it compares by itself.
MEAN="(git clone -q https://github.com/o/r.git ../o2; cd ../o2; "+W+"'' | sed 's/new-rows/B-30/; s/Rows/Shaded rows/' > docs/backlog/B-30.md; git add -A; git -c user.name=a -c user.email=a@a commit -qm other; git push -q origin HEAD:main) 2>/dev/null; "
chat('another chat saved something meanwhile: compares first',W+"'' > docs/backlog/new-rows.md; "+MEAN,lambda r,l,q:refused('--seen '+q('git ls-remote origin refs/heads/main')[:12])(r,l,q) and 'B-30: Shaded rows' in r.stderr)
chat('compared: saves it',W+"'' > docs/backlog/new-rows.md; "+MEAN+'git fetch -q origin',lambda r,l,q:r.returncode==0 and 'SAVED: ' in r.stdout and 'draft=true' in l,args='--draft --seen $(git rev-parse --short=12 origin/main) calendar-rows ../m ../p')
chat('compared with something that does not exist: does not count',W+"'' > docs/backlog/new-rows.md; "+MEAN,refused('--seen'),args='--seen 123456789abc calendar-rows ../m ../p')
chat('an answer is not a new item, so it saves',"sed -i 's/^size/needs_you: Q?\\nsize/' docs/backlog/B-17.md; "+MEAN,lambda r,l,q:r.returncode==0 and 'SAVED: ' in r.stdout)

# A plan that is older than something it depends on.
def older(name,steps,want,item_='',items=None):
    """steps: what lands one after another, a minute apart"""
    d=filed(items or {'B-79':item('B-79',plan='[Plan](plans/t.md)',title='Menu'),'B-80':item('B-80',plan='[Plan](plans/u.md)',depends_on='B-79')},['B-80'],['plans/t.md','plans/u.md']); sh(f'git init -q -b main; {IDENT} git add -A; git commit -qm base',d)
    for n,c in enumerate(steps,1):
        sh('git switch -qc x',d); put_(d,c); t=subprocess.run([BK,'table'],cwd=d,text=True,capture_output=True).stdout; (d/'docs/BACKLOG.md').write_text(t)
        when=str(int(time.time())+60*n)+' +0000'; sh(f"export GIT_COMMITTER_DATE='{when}'; git add -A; git commit -qm c{n}; git switch -q main; git merge -q --no-ff -m land{n} x; git branch -qD x",d)
    r=subprocess.run([BK,'reread',*item_.split()],cwd=d,text=True,capture_output=True); tell('reread: '+name,r.returncode==0 and want(r.stdout.strip()),r.stdout+r.stderr)
SHIP={F('B-79'):item('B-79','done',plan='[Plan](plans/t.md)',title='Menu',finished='2026-12-30')}; UP={'docs/plans/u.md':'new\n'}
older('what it needs shipped after its plan',[SHIP],lambda x:x.startswith('docs/plans/u.md, which B-80') and '- B-79: Menu (see `git show' in x)
older('the plan was changed after that',[SHIP,UP],lambda x:x=='')
older('the plan was changed before that',[UP,SHIP],lambda x:'B-79' in x)
older('the plan was changed together with it',[{**UP,**SHIP}],lambda x:x=='')
older('an item you picked yourself',[SHIP],lambda x:'which B-80' in x,'B-80')
older('an item that does not exist',[SHIP],lambda x:x=='','B-99')
older('nothing shipped',[],lambda x:x=='')
older('it needs nothing',[SHIP],lambda x:x=='',items={'B-79':item('B-79'),'B-80':item('B-80')})
older('finished before the table was converted',[],lambda x:x=='',items={'B-79':item('B-79','done',finished=D1),'B-80':item('B-80',plan='[Plan](plans/u.md)',depends_on='B-79')})
older('without a plan, the item itself counts',[SHIP],lambda x:x.startswith('docs/backlog/B-80.md'),items={'B-79':item('B-79'),'B-80':item('B-80',depends_on='B-79')})
RR=''.join(f"mkdir -p $(dirname {a}); printf '%s' '{b}' > {a}; " for a,b in {F('B-79'):item('B-79'),F('B-80'):item('B-80',depends_on='B-79'),'docs/backlog/ORDER.md':'- B-80\n'}.items())
prep('prepare: tells the builder to reread',{'MODE':'new','BRANCH':'auto/run-1'},RR+"git add docs; git commit -qm a; sed -i 's/status: open/status: done/' docs/backlog/B-79.md; GIT_COMMITTER_DATE='2099-01-01 00:00' git commit -qam b; echo '{}' > settings.json\n",lambda r,o,l,t:r.returncode==0 and any(x.startswith('reread<<') for x in o) and '- B-79: B-79 title' in open(t+'/out').read() and any(x.startswith('wrap_up=') for x in o))
prep('prepare: nothing to reread',{'MODE':'new','BRANCH':'auto/run-1'},RR+"git add docs; git commit -qm a; echo '{}' > settings.json\n",lambda r,o,l,t:r.returncode==0 and 'reread' not in ' '.join(o))

# Random edits by three at a time, landing one after another: new items, answers, finished and
# dropped ones, dependencies and orders. Whatever lands, these must hold on every main.
def scramble(seed):
    rnd=random.Random(seed); n=rnd.randint(3,7); start={}
    for i in range(1,n+1):
        dep=[f'B-0{x}' for x in range(1,i) if rnd.random()<.3]; start[f'B-0{i}']=item(f'B-0{i}',size=rnd.choice('SML'),**({'depends_on':', '.join(dep)} if dep else {}))
    d=filed(start,rnd.sample(list(start),rnd.randint(0,n))); sh(f'git init -q -b main; {IDENT} git add -A; git commit -qm base; git tag base',d); gave=set(start); wants=[]
    for who in 'abc':
        sh(f'git switch -q --detach base; git switch -qc {who}',d); did={}
        for _ in range(rnd.randint(1,3)):
            i=rnd.choice(list(start)); k=rnd.choice(['new','new','ask','ship','drop','needs','order']); path=d/F(i); text=path.read_text(); fresh=f'new-{rnd.choice(["rows","rows-two","box"])}'
            if k=='new': (d/F(fresh)).write_text(item(fresh,title=f'{who} {fresh}',**({'depends_on':i} if rnd.random()<.6 else {}))); did[fresh]='new'
            elif k=='order': (d/'docs/backlog/ORDER.md').write_text('- '+'\n- '.join(rnd.sample(list(start),2))+'\n')
            elif i in did: continue
            else:
                did[i]=k
                if k=='needs': o=rnd.choice(list(start)); text=re.sub('depends_on.*\n','',text).replace('\n---\n',f'\ndepends_on: {o}\n---\n',1)
                else: text=text.replace('\n---\n',f'\nneeds_you: {who}? Options: a; b\n---\n',1) if k=='ask' else text.replace('status: open','status: '+{'ship':'done','drop':'dropped'}[k]).replace('\n---\n','\nreason: no\n---\n' if k=='drop' else '\n---\n',1)
                path.write_text(text)
        sh('git add -A; git commit -qm x --allow-empty',d); wants.append((who,did))
    sh('git switch -q main',d); seen={'landed':0,'refused':0,'asked':0,'new':0}
    for who,did in rnd.sample(wants,3):
        x=subprocess.run(['git','merge-tree','--write-tree','main',who],cwd=d,text=True,capture_output=True)
        r=x if x.returncode else subprocess.run([BK,'land',x.stdout.strip(),'main',who],cwd=d,text=True,capture_output=True,env={**ENV_,'NUMBERS':str(d/'.git/n')})
        if r.returncode: seen['refused']+=1; assert r.returncode in(1,2,4) and (x.returncode or r.returncode!=1),(seed,r.stderr); continue
        before={p.stem:p.read_text() for p in d.glob('docs/backlog/*-*.md')}; sh(f'git reset -q --hard $(git commit-tree {r.stdout.strip()} -p main -p {who} -m land)',d); seen['landed']+=1
        now={p.stem:p.read_text() for p in d.glob('docs/backlog/*-*.md')}; new=set(now)-set(before); st={i:re.search('status: (.*)',x)[1] for i,x in now.items()}; needs={i:(re.findall('depends_on: (.*)',x) or [''])[0].replace(',','').split() for i,x in now.items()}
        seen['asked']+=sum('which was dropped. What now?' in x for x in now.values()); seen['new']+=len(new)
        if set(before)-set(now): return seed,'an item got lost'
        if len(new)!=sum(v=='new' for v in did.values()) or new&gave or any(not i.startswith('B-') for i in now): return seed,'numbers',new
        gave|=new
        if any(f'title: {who} ' not in now[i] for i in new): return seed,'someone else\'s title'
        for i,k in did.items():
            if k=='ship' and st[i]!='done' or k=='drop' and st[i]!='dropped' or k=='ask' and f'needs_you: {who}?' not in now[i]: return seed,'a change got lost',i,k
        for i in before:
            if i not in did and re.sub('needs_you.*\n','',now[i])!=re.sub('needs_you.*\n','',before[i]): return seed,'someone else\'s item changed',i
        rows={l.split('|')[1].strip():[c.strip() for c in l.split('|')[1:-1]] for l in lines(d)}; free=[i for i in ids_(d) if st[i]=='open' and rows[i][5]=='']
        if sorted(ids_(d))!=sorted(now): return seed,'the table misses something'
        for i in now:
            if st[i]=='open' and any(st[x]=='open' for x in needs[i]) and i in free: return seed,'could start too early',i
            if st[i]=='open' and any(st[x]=='dropped' for x in needs[i]) and i in free: return seed,'needs what was dropped',i
            if any(x not in now for x in needs[i]): return seed,'depends on nothing',i
        o=[i for i in ids_(d) if st[i]=='open']
        if any(x in o and o.index(x)>o.index(i) for i in o for x in needs[i]): return seed,'order',o
        if subprocess.run([ROOT+'/tests/check_table.py','docs/BACKLOG.md'],cwd=d,capture_output=True).returncode: return seed,'format'
        if sh(f'{BK} tidy main',d)!=sh('git rev-parse main^{tree}',d): return seed,'not finished in one go'
    return seen
if ONLY in 'scramble':
    from concurrent.futures import ThreadPoolExecutor
    first=int(os.environ.get('SEED','0')); out=list(ThreadPoolExecutor(4).map(scramble,range(first,first+int(os.environ.get('ROUNDS','24')))))
    bad_ones=[x for x in out if not isinstance(x,dict)]; tell('scramble: nothing lost, doubled, too early or left hanging',not bad_ones,bad_ones[:5])
    total={k:sum(x[k] for x in out if isinstance(x,dict)) for k in('landed','refused','asked','new')}; tell(f'scramble: and it tested something {total}',min(total.values())>4,total)

# tidy.sh: converting, and repairing main.
def tidy(name,want,old=IDEA.replace('| S | | | |','| S | [Plan 1](plans/plan-1-x.md) | ask | |'),items=None,open_=[],wip=[],hook='',**env):
    d=tempfile.mkdtemp(); f=filed(items) if items else Path(tempfile.mkdtemp())
    if not items: put_(f,{'docs/BACKLOG.md':old,'docs/plans/plan-1-x.md':'p\n'})
    sh(f'git init -q -b main; {IDENT} git add -A; git commit -qm base; git clone -q --bare . {d}/r.git',f)
    if hook: Path(d+'/r.git/hooks/pre-receive').write_text('#!/bin/sh\n'+hook); os.chmod(d+'/r.git/hooks/pre-receive',0o755)
    res.append(run(script('tidy'),'tidy: '+name,[('pulls?state=open',open_),('state=all&head',[]),('matching-refs',wip)],{'PROJECT_URL':d+'/r.git','GH_TOKEN':'t',**env},want=lambda r,o,l,t:want(r,o,git_in(d))))
still=lambda r,o,q:r.returncode==0 and o==[] and q('git log --format=%s main')=='base'
tidy('converts',lambda r,o,q:r.returncode==0 and o==['sha='+q('git rev-parse main')] and 'title: Trips\nstatus: open\nsize: S\nplan: [Plan 1](plans/plan-1-x.md)\nfeedback: ask\n' in q('git show main:docs/backlog/B-17.md') and '| B-17 | Trips | S | [Plan 1](plans/plan-1-x.md) | ask | |' in q('git show main:docs/BACKLOG.md') and '- B-17' in q('git show main:docs/backlog/ORDER.md'))
tidy('waits for an open pull request',still,open_=[{'number':5,'draft':False,'head':{'ref':'auto/run-1'}}])
tidy('waits for a half-built item',still,wip=[{'ref':'refs/heads/auto/run-9'}])
tidy('a draft can wait, so it does not wait for that',lambda r,o,q:len(o)==1,open_=[{'number':5,'draft':True,'head':{'ref':'auto/idea-x'}}])
tidy('paused',still,PAUSED='true')
for n,x in(('the same ID twice',IDEA.replace('B-01','B-17')),('a cell too many',IDEA.replace('Trips','Tr | ips')),('no table',IDEA.replace('## Done','## Finished'))): tidy('will not convert '+n,lambda r,o,q:r.returncode==1 and '::error::' in r.stdout and q('git log --format=%s main')=='base',old=x)
tidy('all in order: nothing to do',still,items=one_)
tidy('merged by hand: gets its number',lambda r,o,q:len(o)==1 and 'id: B-03' in q('git show main:docs/backlog/B-03.md') and '| B-03 |' in q('git show main:docs/BACKLOG.md'),items={**one_,'new-a':item('new-a')})
tidy('merged by hand and broken: stops and says why',lambda r,o,q:r.returncode==1 and "B-77, which doesn't exist" in r.stdout,items={**one_,'B-03':item('B-03',depends_on='B-77')})
tidy('main moves: tries again',lambda r,o,q:len(o)==1 and q('git log -1 --format=%s main')=='docs: one file per backlog item',hook='[ -e ran ] || { touch ran; exit 1; }')

# failed-log.sh: what Claude gets to read about a failed check.
Z='2026-12-29T19:31:22.1234567Z '
RAW='\ufeff'+Z+'Run npm test\n'+''.join(f'{Z}line {i}\n' for i in range(900))+Z+'\x1b[31m FAIL \x1b[39m tests/layers.test.tsx\n'+Z+'Error: Test timed out in 5000ms.\n'+Z+'##[error]Process completed with exit code 1.\n'+Z+'Post job cleanup.\n'
def failed(name,runs,want,logs=[('jobs/7/logs',RAW)],**env):
    res.append(run('git init -q\n'+script('failed-log')+"\ngit status --porcelain -- .feedback",'log: '+name,[('check-runs',{'check_runs':[{'id':i,'name':n,'conclusion':c,'app':{'slug':a}} for i,n,c,a in runs]})]+logs,{'SHA':'s','GH_TOKEN':'t',**env},want=lambda r,o,l,t:want(r,open(t+'/.feedback/failed-checks.md').read() if os.path.exists(t+'/.feedback/failed-checks.md') else '',l)))
GA='github-actions'
failed('the end of it, readable, and never committed',[(7,'checks','failure',GA),(8,'loop / review','skipped',GA)],lambda r,x,l:r.returncode==0 and '     FAIL  tests/layers.test.tsx\n    Error: Test timed out in 5000ms.\n' in x and 'Post job' not in x and '2026-' not in x and 'line 899' in x and 'line 5\n' not in x and '??' not in r.stdout)
failed('colors in it, with an older gh',[(7,'checks','failure',GA)],lambda r,x,l:r.returncode==0 and 'timed out in 5000ms' in x,OLD_GH='1')
failed('a long clean-up after the failure',[(7,'checks','failure',GA)],lambda r,x,l:r.returncode==0 and 'timed out in 5000ms' in x and 'cleaning' not in x,logs=[('jobs/7/logs',RAW+(Z+'cleaning\n')*40000)])
failed('a review that asked for changes is not a failed check',[(7,'loop / verdict','failure',GA),(9,'checks','success',GA)],lambda r,x,l:r.returncode==0 and x=='' and 'logs' not in l)
failed('GitHub does not give it: says so',[(7,'checks','failure',GA)],lambda r,x,l:r.returncode==0 and 'could not be fetched' in x and '::warning::' in r.stdout,logs=[])
failed('a check of another app has no such log',[(7,'checks','failure','other')],lambda r,x,l:r.returncode==0 and x=='')

CN=script('check-name')
def named(name,ref,changed,want,draft=False,com=[]):
    res.append(run(CN,'name: '+name,[('/files',[{'filename':x} for x in changed]),('/comments',com),('pulls/5',{'draft':draft,'head':{'ref':ref}})],{'PR':'5'},want=want))
silent=lambda r,o,l,t:r.returncode==0 and 'assignees' not in l and 'body=' not in l
red=lambda r,o,l,t:r.returncode==1 and 'assignees[]=o' in l and 'biryani:branch-name' in open(t+'/name.md').read()
BLOG=['docs/BACKLOG.md','docs/plans/plan-2-x.md']
named('right name','auto/idea-x',BLOG,silent)
named('wrong name fails','claude/x',BLOG,red)
named('wrong name, draft is left alone','claude/x',BLOG,silent,draft=True)
named('said once, still fails','claude/x',BLOG,lambda r,o,l,t:r.returncode==1 and 'assignees' not in l and 'body=' not in l,com=[{'id':1,'user':{'login':'github-actions[bot]'},'body':'<!-- biryani:branch-name -->'}])
named('someone else cannot silence it','claude/x',BLOG,red,com=[{'id':1,'user':{'login':'evil'},'body':'<!-- biryani:branch-name -->'}])
named('unknown auto/ kind fails','auto/idee-x',['src/a'],red)
named('with code: told, not failed','claude/x',BLOG+['src/a'],lambda r,o,l,t:r.returncode==0 and 'assignees[]=o' in l)
named('only code','feat/x',['src/a','docs/VISION.md'],silent)
res.append(run(M,'merge: unknown kind is handed over',f('docs/BACKLOG.md'),{**E,'BRANCH':'auto/other-x'},want=lambda *a:handed(*a) and '/merge' not in a[2]))

FS=script('find-strays')
def strays(name,want,ref='claude/x',changed=BLOG,age=7200,prs=[],issues=[],env={},cmp=None):
    when=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(time.time()-age))
    g=[('pulls?state=all',prs),('/branches',[{'name':'main','commit':{'sha':'m'}},{'name':ref,'commit':{'sha':'s1'}}])]+([('compare/',cmp or {'files':[{'filename':x} for x in changed],'commits':[{'commit':{'committer':{'date':when}}}]})] if cmp!=0 else [])
    g+=[('labels=biryani-stray',issues),('/files',[{'filename':x} for x in changed]),('/comments',[]),('pulls/5',{'draft':False,'head':{'ref':ref}})]
    res.append(run(FS,'strays: '+name,g,env,want=lambda r,o,l,t:r.returncode==0 and want(l,open(t+'/strays.md').read() if os.path.exists(t+'/strays.md') else '')))
asks=lambda l,b:l.count('title=A backlog change')==1 and 'biryani:stray claude/x s1 ' in b and 'lock' in l
def pr5(ref='claude/x',sha='s1',state='open',draft=False): return [{'number':5,'state':state,'draft':draft,'head':{'ref':ref,'sha':sha,'repo':{'full_name':'o/r'}},'base':{'repo':{'full_name':'o/r'}}}]
said_=lambda st:[{'number':7,'state':st,'user':{'login':'github-actions[bot]'},'body':'- x <!-- biryani:stray claude/x s1 -->'}]
strays('no pull request: one issue',asks)
strays('a script that stopped halfway',lambda l,b:'biryani:stray auto/idea-x s1' in b,ref='auto/idea-x')
strays('saved just now: wait',lambda l,b:not b,age=600)
strays('with code: not its business',lambda l,b:not b,changed=BLOG+['src/a'])
strays('nothing new in it',lambda l,b:not b,changed=[])
strays("the loop's own branches",lambda l,b:not b and 'compare' not in l,ref='auto/run-9')
strays('no history in common',lambda l,b:not b,cmp=0)
strays('closed pull request: decided',lambda l,b:not b,prs=pr5(state='closed'))
strays('more added after a closed one',asks,prs=pr5(state='closed',sha='old'))
strays('open, wrong name, was a draft',lambda l,b:not b and 'issues/5/assignees' in l,prs=pr5())
strays('open draft is left alone',lambda l,b:not b and 'assignees' not in l,prs=pr5(draft=True))
strays('said already',lambda l,b:not b and 'PATCH' not in l,issues=said_('open'))
strays('closed by you: not again',lambda l,b:not b,issues=said_('closed'))
strays('sorted out: closes the issue',lambda l,b:not b and 'PATCH' in l and 'issues/7' in l,issues=said_('open'),prs=pr5(ref='claude/x',state='closed'))
strays('paused',lambda l,b:l=='',env={'PAUSED':'true'})
draft_=lambda ref:[{**P()[0],'draft':True,'head':{**P()[0]['head'],'ref':ref}}]
pick('an idea held back as a draft does not stop the loop',lambda r,o,l,t:o[0]=='mode=new',prs=draft_('auto/idea-x'))
pick('a draft of its own still does',noclaude,prs=draft_('auto/run-1'))
pick('idea marked as ready: review restarts',lambda r,o,l,t:o==['mode=review','run=42'],prs=[{**P()[0],'head':{**P()[0]['head'],'ref':'auto/idea-x'}}],chk=[{'name':'loop / review','conclusion':'failure'}])
tell('names: the lists and the workflows agree',"!startsWith(github.head_ref, 'auto/run-') && !startsWith(github.head_ref, 'auto/triage-')" in open(ROOT+'/.github/workflows/review.yml').read() and 'CHAT_KINDS=(idea)' in open(ROOT+'/scripts/branch-names.sh').read())

# The map check in a real repo: commits of (message, files), the last one possibly not committed.
CHECK=ROOT+'/.claude/skills/update-map/map-check.py'; PUSH='git push -u origin x'
def mapped(name,commits,want,command=None,loose=(),behind='true'):
    d=Path(tempfile.mkdtemp())
    def put(files):
        for f in files: q=d/f; q.parent.mkdir(parents=True,exist_ok=True); q.write_text((q.read_text() if q.exists() else '')+'x\n')
    put(['docs/map/map.js','scripts/a.sh','policy.json']); sh(f'git init -q -b main; {IDENT} git add -A; git commit -qm one; git branch origin/main; git checkout -qb x',d)
    sh(behind,d)
    for m_,files_ in commits: put(files_); sh('git add -A; git commit -q --allow-empty -F -  <<< "$M"',d,M=m_)
    put(loose)
    if command is None: r=subprocess.run([CHECK],cwd=d,text=True,capture_output=True)
    else: r=subprocess.run([CHECK,'--hook'],cwd=d,text=True,capture_output=True,input=json.dumps({'cwd':str(d),'tool_input':{'command':command}}))
    tell('map: '+name,want(r.returncode,r.stdout+r.stderr),f'{r.returncode} {r.stdout}{r.stderr}')
A=('feat: a',['scripts/a.sh']); NODOCS='\nDocs: no change, no page mentions it'; WHY='docs: look\n\nMap: no change, only the wording of a log'+NODOCS; UP='feat: a\n\nMap: updated, a step for saving'+NODOCS
passes=lambda c,s:c==0; asks=lambda *n:lambda c,s:c==1 and all(x in s for x in n); blocks=lambda *n:lambda c,s:c==2 and all(x in s for x in n)
mapped('machinery without a stamp',[A],asks('scripts/a.sh','SKILL.md'))
mapped('docs and tests need none',[('docs: b',['docs/B.md','tests/t.py','README.md','CLAUDE.md','NOT-SEEN-YET.md','.claude/x'])],lambda c,s:c==0 and 'Nothing here' in s)
mapped('a new folder counts by itself',[('feat: c',['brain/new.py'])],asks('brain/new.py'))
mapped('CLAUDE.md for projects counts',[('feat: c',['synced/CLAUDE.md'])],asks('synced/CLAUDE.md'))
mapped('a reason is enough, and is shown',[A,(WHY,[])],lambda c,s:c==0 and s.strip()=='Map: no change, only the wording of a log'+NODOCS)
mapped('updated together with the map',[(UP,['scripts/a.sh','docs/map/map.js'])],passes)
mapped('updated in a later commit',[A,(UP,['docs/map/map.js'])],passes)
mapped('says updated, but it is not',[A,(UP,[])],asks('the map did not change'))
mapped('a changed map alone is no stamp',[A,('docs: map',['docs/map/map.js'])],asks('scripts/a.sh'))
DUP='feat: a\n\nMap: no change, only the wording of a log\nDocs: updated, the new limit'
mapped('the map alone is not enough',[A,(WHY.replace(NODOCS,''),[])],lambda c,s:c==1 and 'No "Docs:" stamp' in s and 'scripts/a.sh' in s and 'No "Map:"' not in s)
mapped('the docs alone are not enough',[A,('x'+'\n'+NODOCS,[])],lambda c,s:c==1 and 'No "Map:" stamp' in s and 'No "Docs:"' not in s)
mapped('the two stamps may be in different commits',[A,(WHY.replace(NODOCS,''),[]),('x'+'\n'+NODOCS,[])],passes)
mapped('docs updated together with a page',[(DUP,['scripts/a.sh','docs/how-to/a.md'])],passes)
mapped('says the docs are updated, but they are not',[(DUP,['scripts/a.sh','docs/map/map.js'])],asks('the docs did not change'))
mapped('hook: stops a push without a look at the docs',[A,(WHY.replace(NODOCS,''),[])],blocks('No "Docs:" stamp'),PUSH)
mapped('an empty reason is none',[A,('x\n\nMap: no change, ok',[])],asks('scripts/a.sh'))
mapped('a stamp does not cover what comes later',[A,(WHY,[]),('feat: d',['policy.json'])],lambda c,s:c==1 and 'policy.json' in s and 'scripts/a.sh' not in s)
mapped('an old map change does not back a later stamp',[(UP,['scripts/a.sh','docs/map/map.js']),('feat: d',['policy.json']),(UP,[])],asks('policy.json'))
mapped('what came from main is left out',[(WHY,['scripts/a.sh'])],passes,behind='git checkout -q main; echo y>>policy.json; git commit -qam m; git branch -f origin/main; git checkout -q x; git commit -q --allow-empty -m z; git merge -q --no-edit main')
mapped('hook: stops a push',[A],blocks('scripts/a.sh'),PUSH)
mapped('hook: lets a stamped push through',[A,(WHY,[])],passes,PUSH)
mapped('hook: other commands',[A],passes,'git status && ls push')
mapped('hook: push in a commit message',[A],passes,'git commit -m "fix: git push twice"',loose=['policy.json'])
mapped('hook: git -C, and after &&',[A],blocks('scripts/a.sh'),'true && git -C "." push')
mapped('hook: deleting a branch',[A],passes,'git push origin --delete old')
mapped('hook: commit and push in one go',[],blocks('separate command'),'git add -A && git commit -m "x" && '+PUSH,loose=['scripts/new.sh'])
mapped('hook: the same with only docs',[],passes,'git commit -am "x" && '+PUSH,loose=['docs/B.md'])
mapped('hook: another project',[A],passes,PUSH,behind='git rm -rq docs; git commit -qm gone')
r=subprocess.run([CHECK,'--hook'],cwd=tempfile.mkdtemp(),text=True,capture_output=True,input='not json'); tell('map: hook never gets in the way when it breaks',r.returncode==0,r.stderr)
# ---- prompt.py, and the workflow steps that hand Claude its prompt ----
NAMES={p.stem:p.read_text() for p in Path(ROOT,'prompts').glob('*.md')}
def filled(text,values): return re.sub(r'\{\{([A-Z_]+)\}\}',lambda m:values[m[1]],text)
def given(out): # the way GitHub reads it
    got={}
    while out: head,out=out.split('\n',1); word,end=head.split('<<'); got[word],out=out.split('\n'+end+'\n',1)
    return got
ODD='- a & b \\1 $HOME `id` "q" \'s\' {{PR}} é ✅\n- two'
def asks(name,file,mode,want):
    """Runs the step that writes the prompt, with something odd in every value, and compares."""
    step=next(s for j in yaml.safe_load(open(f'{ROOT}/.github/workflows/{file}'))['jobs'].values() for s in j['steps'] if s.get('id')=='prompt')
    env={**{k:f'{k}: {ODD}' for k in step['env']},**({'MODE':mode} if mode else {})}
    def right(r,o,l,t):
        got=given(open(t+'/out').read()) if os.path.exists(t+'/out') else {}
        values={**env,'BIRYANI':t+'/biryani'}; values['TASK']=filled(NAMES['build-'+mode],values).rstrip('\n') if mode in('new','resume') else None
        return r.returncode==0 and got=={word:filled(NAMES[n],values) for word,n in want.items()}
    res.append(run(step['run'],'prompt: '+name,env=env,want=right))
for mode_,name_ in {'new':'build','resume':'build','fix':'fix','triage':'sort-feedback','ask':'playtest-questions','recheck':'compare'}.items(): asks(mode_,'build.yml',mode_,{'text':name_})
asks('the reviewers','review.yml','',{'look':'look','review':'review'})
P_=ROOT+'/scripts/prompt.py'
r=subprocess.run([P_,'reread'],env={'PATH':os.environ['PATH']},text=True,capture_output=True); tell('prompt: a value is missing: stops',r.returncode==1 and r.stdout=='' and 'needs LATER' in r.stderr,r)
r=subprocess.run([P_,'reread'],env={'PATH':os.environ['PATH'],'LATER':''},text=True,capture_output=True); tell('prompt: an empty value is fine',r.returncode==0 and r.stdout.startswith('\n\nSo read'),r)
# Every prompt is in its file, and the page lists every file.
told=[(s.get('name') or s.get('id'),s['with']['prompt']) for f in ('build','review') for j in yaml.safe_load(open(f'{ROOT}/.github/workflows/{f}.yml'))['jobs'].values() for s in j['steps'] if 'prompt' in (s.get('with') or {})]
tell('prompt: none is written in a workflow',len(told)==7 and all(re.fullmatch(r'\$\{\{ steps\.prompt\.outputs\.\w+ \}\}',p) for _,p in told),told)
page_=open(ROOT+'/docs/look-up/prompts.md').read(); tell('prompt: the page lists all of them',{f'{n}.md' for n in NAMES}==set(re.findall(r'\]\(\.\./\.\./prompts/([\w-]+\.md)\)',page_)))
ran=[x for x in res if x is not None]; print(f'{sum(map(bool,ran))} of {len(ran)} cases passed'); sys.exit(not ran or not all(ran))

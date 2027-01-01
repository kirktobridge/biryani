// What the map says. The update-map skill explains what belongs here and how to change it.
// Statuses are in status.js, how things look is in draw.js, and clicking is in app.js.
//
// A step:  id: [column, row, shape, title, smaller text, who, tooltip, source]
//   shape   end | process | if | io | doc | store | wait | page (goes on in another diagram)
//   who     script | claude | you | link (only for "page")
//   source  the file this step describes, when it isn't the diagram's own `file`.
//           It isn't shown. It tells you which steps to look at when that file changes.
// An arrow:  'from.side>to.side@corners|label'
//   side     l r t b, with an optional offset: ok.b+45
//   corners  where it turns, as c (column) or r (row): @c2.6,r1.5
//   label    starts with ~ to sit on the longest stretch, _ on the last one, < on the left
// `go` sends a "page" step to another box or group: go:{x:'loop'}

// The boxes on the map: shape, title, smaller text, tooltip, source
const BOXES = {
ideas:['io','Your ideas','','Anything you want built, big or small. This is where the loop starts, and it never invents work of its own.'],
interview:['process','Interview','a live chat, or a form\nfor small things'],
'idea-check':['process','Idea check','real example, risk,\nyour OK'],
backlog:['store','Backlog','in build order'],
nas:['end','NAS timer','set in Biryani','Your home server starts each project as often as "every" in policy.json says. It mostly restarts things after a pause, a failure or a quiet spell, because runs already go back to back. It also reads how much of your Claude plan is used and tells the projects, and starts them as soon as there is room again. If the server is off, nothing does this job.','scripts/timer.py'],
pick:['if','What\nneeds doing?',''],
usage:['if','Usage under\nyour limit?',''],
wait:['wait','Wait for\nthe timer','','The run ends without doing any work. The next timer tries again, once there is room. If your home server reads your usage, it starts one within about five minutes of that.','scripts/check-usage.sh'],
build:['process','Claude does\none step','one of five jobs'],
save:['process','Save unfinished\nwork',''],
review:['if','Tests and\nreview pass?',''],
merge:['process','Merge',''],
next:['process','Start next run','right away','Starts the next run at once instead of waiting for the timer. It counts as a timed run, so every limit still applies. You can turn it off with back_to_back in policy.json.','scripts/start-next.sh'],
stuck:['process','Stuck','it stops and\nassigns it to you'],
site:['io','Live site','what you use','After a merge, the loop tells the project to update its live site.','.github/workflows/review.yml'],
uat:['process','UAT',"one feature,\n'ask me' items"],
ready:['doc','Ready to playtest','waits, costs nothing','An issue with one Start box. It appears once, when nothing is left to build. It never goes out of date. Close it without starting to skip the round.','scripts/playtest-state.sh'],
playtest:['process','Playtest','whole app, Q&A,\nbuilding pauses'],
checkin:['process','Daily check-in','books calendar time','Planned, not built. It would book time in your calendar for feedback.','docs/where-its-going/ROADMAP.md'],
comments:['io','You comment\nand close','the issue','Closing the issue means you are done. Ticks and comments both count as answers. If something needs back and forth, a link in the issue opens a chat, and that closes the issue for you. Only you and people with access are listened to, because the project is public.','scripts/decide.sh'],
release:['process','Release button','tests, moves v1'],
update:['process','Self-update','before each run']};
const SK='plugins/loop/skills/',D='scripts/decide.sh';
const to=(x,y,title,sub='')=>[x,y,'page',title,sub,'link'];
// Groups (a title and a sentence), and what's inside each box (steps and arrows)
const VIEWS = {
intake:{title:'Intake',intro:"You decide what's worth building. Nothing gets built without having been checked against a real example."},
trigger:{title:'Trigger',intro:'What starts a run. Besides the timer, the run before it can start the next one, and so can you: by hand, by sending the form, or by closing an issue you were asked to answer.'},
loop:{title:'The loop',intro:'Runs by itself, one step per run. A plain script decides what is next before Claude does any work.'},
versions:{title:'Biryani versions',intro:'How a change to Biryani reaches your projects. Merging changes nothing for them. Pressing Release does.'},
feedback:{title:'Feedback',intro:"You judge what a machine can't. A UAT asks if one feature was built right. A playtest asks what the whole app should become."},
interview:{up:'intake',title:'Interview',intro:'A live chat that asks just enough questions for someone to build your idea without guessing.',file:SK+'interview/SKILL.md',
 nodes:{
 idea:[0,0,'io','Your idea','in any shape','you','Open an issue with "Talk through an idea". That starts a chat with Claude, filled in and ready. The links in a UAT or a question issue do the same for your feedback.'],
 read:[1,0,'process','Read first','code and backlog','claude','Claude looks up facts itself, and checks whether the idea is already planned, shipped or dropped. It also looks for answers you gave before, and tells you if the loop is about to build something your idea would replace.'],
 clear:[2,0,'if','One clear\nthing?','','claude','If there is nothing to decide, it skips the questions.'],
 ask:[2,1,'process','Ask a round','up to 4 questions','claude','Each question comes with a recommended answer. It starts from real life, and looks for the example that would break a rule. Say "you decide" to stop the questions.'],
 done:[1,1,'if','Buildable\nwithout a\nguess?','','claude','It stops as soon as it could build the idea without a guess that would show.'],
 play:[0,1,'process','Play it back','with examples','claude','What you get, an example for each rule, what is not included, and what Claude decided for you.'],
 ok:[0,2,'if','Your OK?','','you','Nothing is written down until you say yes. After that it gets built without you.'],
 write:[1,2,'process','Write it down','rows and a plan','claude','Every example becomes a test later. Private details are swapped for made-up ones, because the project may be public. It also checks that the loop is allowed to do what the plan needs.'],
 pr:[2,2,'doc','Pull request','made by a script','script','A script names the branch, so the loop recognizes it, and lets only backlog changes through. If other items landed while you were talking, the chat compares them with yours first. The idea is saved once the chat gives you a link. If a chat skips the script, checks on GitHub tell you.','scripts/save-idea.sh'],
 r:to(2,3,'Tests and review'),
 form:[0,3,'io','Or send the form','small, clear things','you','If you can say it in two sentences, use the form. It gets sorted as soon as you send it.'],c:to(1,3,'Idea check')
 },go:{r:'review',c:'idea-check'},
 edges:['idea.r>read.l','read.r>clear.l','clear.b>ask.t|no','clear.t>play.l@r-.5,c-.55|~yes','ask.l>done.r','done.b>ask.b@r1.52|no','done.l>play.r|yes','play.b>ok.t','ok.l>play.l@c-.55|no','ok.r>write.l|yes','write.r>pr.l','pr.b>r.t','form.r>c.l']},
'idea-check':{up:'intake',title:'Idea check',intro:'Claude turns raw ideas and feedback into rows that can be built, and holds back anything you did not ask for.',file:SK+'backlog/SKILL.md',
 nodes:{
 i:to(0,0,'Interview'),
 f:to(0,1,'Feedback'),
 split:[1,0,'process','Split it up','one row per thing','claude','One row for each thing that can ship by itself.'],
 dup:[2,0,'if','Already in\nthe backlog?','','claude','Overlap goes into the row that is there, instead of a near-copy.'],
 ext:[3,0,'process','Extend that row','','claude','Something broken in a finished item counts as new.'],
 write:[2,1,'process','Title, size, place','','claude','The title says the outcome. Broken things go first, then what you cared about most, then small before large. Claude also writes down what must be finished first, and a script gives out the number when it is merged.'],
 real:[1,1,'process','Try a real\nexample','','claude','One example from your life, who it helps, and what it could make worse.'],
 mine:[1,2,'if','Does it need\nyour OK?','','claude','Yes for ideas that came from Claude or a reviewer, or that you were not there to discuss. No for a plain bug you reported, or an idea you OK\'d in a chat.'],
 ask:[0,2,'doc','"OK to build?"','example and risk','script','You get an issue once the change merges. Only this item waits.','scripts/ask-user.sh'],
 you:[0,3,'if','What do\nyou say?','','you','Tick or comment, then close the issue. You can also answer in a chat or in a playtest.'],
 drop:[0,4,'end','Dropped','with the reason','claude','It moves to Done with a note, so it does not come back.'],
 bl:to(2,2,'Backlog')
 },go:{i:'interview',f:'feedback',bl:'backlog'},
 edges:['i.r>split.l','f.t>split.l@r.5,c.5','split.r>dup.l','dup.r>ext.l|yes','ext.b>write.r','dup.b>write.t|no','write.l>real.r','real.b>mine.t','mine.r>bl.l|no','mine.l>ask.r|yes','ask.b>you.t','you.r>bl.b|yes','you.b>drop.t|no']},
backlog:{up:'intake',title:'Backlog',intro:'One file per item, in docs/backlog/. A script writes one page from them, docs/BACKLOG.md. The order on that page is the order things get built in.',file:'scripts/backlog.py',
 nodes:{
 open:[0,0,'store','Open table','top row first','script','Each row has a title, a size, maybe a plan, whether you want a UAT, and what it needs from you. Your own order comes first. A script ranks the rest: fixes, then what most others wait for, then small before large.','scripts/backlog.py'],
 top:[1,0,'process','Take the top row','','script','No Claude needed to look.',D],
 q:[2,0,'if','Waiting for\nan answer?','','script','A question under "Needs you" holds back that row alone. The loop moves on to the next one. A row also waits until everything it needs is finished.',D],
 x:to(3,0,'Claude does one step'),
 done:[3,1,'store','Done table','with the date','claude','Finished rows get a date. Dropped rows get a reason. Whatever needed a dropped row gets a question for you.'],
 ask:[2,1,'doc','"Questions before\nI build"','','script','This issue opens as soon as the question lands in the backlog.','scripts/ask-user.sh'],
 ans:[1,1,'io','You answer','tick, comment or chat','you','Close the issue when you are done. Or tap "Talk it through" in it: the chat saves your answer and closes the issue.'],
 file:[0,1,'process','File the answer','','claude','Claude puts your answer in the title or plan, and clears the question.']
 },go:{x:'build'},
 edges:['open.r>top.l','top.r>q.l','q.r>x.l|no','x.b>done.t','q.b>ask.t|yes','ask.l>ans.r','ans.l>file.r','file.t>open.b']},
pick:{up:'loop',title:'What needs doing?',intro:'A plain script asks these in order, and the first yes decides the run. Orange outcomes go on to the usage check. The rest cost nothing.',file:D,
 nodes:{
 q1:[0,0,'if','Paused, or\nfailed twice?','','script','Runs you start by hand skip this question.'],
 s1:[1,0,'end','Stop','','script','Close the failure issue, or unpause the project in policy.json, to carry on.'],
 q2:[0,1,'if','Claude\'s pull\nrequest open?','','script','Only one at a time, so nothing piles up. An idea you are holding back as a draft does not count.'],
 st:[1,1,'if','How is\nit doing?','','script','It looks at the checks, the review and whether it conflicts with main.'],
 fix:[2,1,'process','Fix it','','claude','For failed checks, a review that asked for changes, a conflict, or a fix that was cut short. After four rounds it is yours.'],
 re:[2,2,'process','Restart checks\nor review','','script','Checks or a review that never finished, for example because usage ran out, only need starting again. The review itself does use Claude. If main moved after everything passed, a script checks both together and merges them. That takes no Claude, unless new backlog items have to be compared.'],
 w:[1,2,'end','Stop','wait for it','script','Nothing new starts until this one is settled.'],
 q3:[0,3,'if','Playtest\nunder way?','','script','The app holds still while you test, for up to 24 hours.'],
 s3:[1,3,'end','Stop','','script','Building goes on when you close the playtest.'],
 q4:[0,4,'if','You ticked\nStart?','','script','This is the box in the "Ready to playtest" issue.'],
 qa:[1,4,'process','Sort feedback,\nthen the Q&A','','claude','Feedback that is still waiting gets sorted first, in a run of its own, so the Q&A can take it into account.'],
 q5:[0,5,'if','Item left\nhalf built?','','script','It looks for a branch that has work on it but no pull request.'],
 res:[1,5,'process','Carry on with it','','claude','After six runs on one item, you are asked to take a look.'],
 q6:[0,6,'if','Feedback\nto sort?','','script','Closed UAT, question and playtest issues, and forms you sent. A UAT with only Good ticks is skipped.'],
 tri:[1,6,'process','Turn it into\nbacklog items','','claude','Claude also replies with what became of each piece.'],
 q7:[0,7,'if','Item free\nto build?','','script','The top row with nothing under "Needs you".'],
 bu:[1,7,'process','Build it','','claude','It opens a pull request when it is done.'],
 off:[0,8,'doc','Offer a playtest','once','script','Only if something shipped since the last playtest.'],u:to(2.1,5,'Usage under your limit?')
 },go:{u:'usage'},
 edges:['q1.r>s1.l|yes','q1.b>q2.t|no','q2.r>st.l|yes','st.r>fix.l|failed','st.r>re.l|~cut off','st.b>w.t|fine','q2.b>q3.t|no','q3.r>s3.l|yes','q3.b>q4.t|no','q4.r>qa.l|yes','q4.b>q5.t|no','q5.r>res.l|yes','q5.b>q6.t|no','q6.r>tri.l|yes','q6.b>q7.t|no','q7.r>bu.l|yes','q7.b>off.t|no','qa.r>u.l','res.r>u.l','tri.r>u.l','bu.r>u.l','fix.r>u.r@c2.62']},
usage:{up:'loop',title:'Usage under your limit?',intro:'Keeps room on your Claude plan for your own use. The limit is max_usage in policy.json, and it counts right away in every project.',file:'scripts/check-usage.sh',
 nodes:{
 i:to(0,0,'What needs doing?'),
 srv:[1,0,'if','Recent reading\nfrom the server?','','script','Your home server reads the 5-hour and weekly percentages every 5 minutes, which costs nothing. Older than 15 minutes does not count.','scripts/claude-usage.sh'],
 ask:[1,1,'process','Ask Claude','one tiny request','claude','Only without a recent reading. It sends Claude a one-word question on the smallest model, and reads the percentages that come back.','scripts/claude-usage.sh'],
 lim:[2,0,'if','Plan limit\nreached?','','script','This stops every run, also the ones you start.'],
 s1:[3,0,'wait','Wait','','script','It tries again on a later timer.'],
 hand:[2,1,'if','Started\nby hand?','','script','If you started it yourself, you have decided it is worth it.'],
 read:[2,2,'if','Meters\nreadable?','','script','Without a reading there is no telling how much room is left.','scripts/check-usage.sh'],
 s3:[1,2,'wait','Wait, and\ntell you','','script','The first time it only leaves an issue. The second time in a row you are notified. The issue closes itself once a reading works.','scripts/no-reading.sh'],
 over:[2,3,'if','At your limit\non either?','','script','Either the 5-hour or the weekly meter is enough to skip the turn.'],
 s2:[1,3,'wait','Wait','','script','The run\'s summary says why. The check comes before the work, so one run can still end above the limit.'],
 go:to(3,1,'Claude does one step')
 },go:{i:'pick',go:'build'},
 edges:['i.r>srv.l','srv.r>lim.l|yes','srv.b>ask.t|no','ask.r>lim.l','lim.r>s1.l|yes','lim.b>hand.t|no','hand.r>go.l|yes','hand.b>read.t|no','read.l>s3.r|no','read.b>over.t|yes','over.l>s2.r|yes','over.r>go.b|no']},
build:{up:'loop',title:'Claude does one step',intro:'One job per run, for at most 50 minutes. This is where most of your Claude usage goes.',file:'.github/workflows/build.yml',
 nodes:{
 prep:[0,0,'process','Get ready','newest main, install','script','Fetches the project and installs what it needs. Work that already has a branch gets the newest main merged in first, so Claude only sorts out what really clashes. Different items in the backlog never do. If something the item depends on shipped after its plan was written, the builder is told to check the plan first.','scripts/prepare.sh'],
 job:[0,2,'if','Which job?','','script','Already decided by "What needs doing?".',D],
 bu:[1,0,'process','Build an item','up to 50 minutes','claude','Plans, builds, tests, writes the UAT if you asked for one, and updates the backlog. It saves as it goes. If the change shows on screen, it first has a script compare every screen with the version before, and fixes what looks off, so that the reviewer has less to send back.',SK+'ship/SKILL.md'],
 fin:[1,1,'process','Finish an item','','claude','Reads what the earlier run left and carries on.',SK+'ship/SKILL.md'],
 fix:[1,2,'process','Fix a pull request','','claude','Reads the review and the log of the failed check, which a script puts ready, and fixes each problem at its cause. It may never loosen a test to get past it.','prompts/fix.md'],
 tri:[1,3,'process','Sort feedback','up to 30 minutes','claude','Turns your ticks and comments into backlog rows. A script saves them and replies on the issue. If nothing was really saved, whatever Claude says, the run counts as failed and your feedback is sorted again. It also marks what a review should have caught before you did, and a script keeps the score.',SK+'backlog/SKILL.md'],
 qa:[1,4,'process','Prepare the Q&A','up to 15 minutes','claude','Checks the reviewer\'s notes against the app and picks at most seven questions.','prompts/playtest-questions.md'],
 t:[2,1,'if','Finished\nin time?','','script','A script checks for the pull request, whatever Claude says.','scripts/confirm.sh'],
 s:to(2,2,'Save unfinished work'),
 pr:[3,1,'doc','Pull request','','claude','Says what changes for you, how it was checked, and what Claude is least sure of.'],
 r:to(3,0,'Tests and review'),
 iss:[2,4,'doc','Playtest issue','questions inside','script','A script posts the questions and tells you in a comment.','scripts/post-playtest.sh']
 },go:{s:'save',r:'review'},
 edges:['prep.b>job.t','job.r>bu.l','job.r>fin.l','job.r>fix.l','job.r>tri.l','job.r>qa.l','bu.r>t.l','fin.r>t.l','fix.r>t.l','tri.r>pr.b|~if the backlog changed','qa.r>iss.l','t.r>pr.l|yes','t.b>s.t|no','pr.t>r.b']},
save:{up:'loop',title:'Save unfinished work',intro:'However Claude\'s turn ends (out of time, out of usage or crashed), a plain script keeps what was done.',file:'scripts/save-work.sh',
 nodes:{
 a:[0,0,'end','Claude\'s turn ends','','script','This runs even after a crash or a cancelled run.'],
 pr:[1,0,'if','Pull request\nopened?','','script','A pull request means the item is finished. Fixes to one skip this question.'],
 ok:[2,0,'end','Nothing to save','','script','If Claude made no progress at all on an item, the run counts as failed.'],
 nw:[1,1,'if','Anything\nnew?','','script','Compared with where this run started.'],
 c:[1,2,'process','Save it as "wip"','with a note','script','wip means work in progress. The note tells the next run where things stand.'],
 p:[1,3,'if','Upload\naccepted?','','script','GitHub refuses if the branch has moved on.'],
 side:[0,3,'process','Keep both','on a side branch','script','Nothing is overwritten. The second version goes to auto/saved-…'],n:to(2,3,'The loop','next run carries on')
 },go:{n:'loop'},
 edges:['a.r>pr.l','pr.r>ok.l|yes','pr.b>nw.t|no','nw.r>ok.b|no','nw.b>c.t|yes','c.b>p.t','p.r>n.l|yes','p.l>side.r|no']},
review:{up:'loop',title:'Tests and review',intro:'Two gates. Machines check first, then a second Claude that did not build it tries to show it is wrong.',file:'.github/workflows/review.yml',
 nodes:{
 pr:[0,0,'doc','Pull request','','claude','Opened by the run that did the work.'],
 ck:[1,0,'if','Project\'s own\nchecks pass?','','script','The project\'s own tests. It can also list its screens: then a script of Biryani\'s opens each one in a browser, checks it, looks for text that is cut off, and takes a picture. It opens the same screens in the version before, so there is something to compare. If code for a screen changed and no picture did, it says so.','templates/.github/workflows/pr.yml'],
 u:[2,0,'if','UAT ready, if\nit needs one?','','script','A missing or half-written UAT goes straight back, before any Claude is used. So does a backlog that is not in the format the loop can read.','scripts/check-uat.sh'],
 rd:[2,1,'process','Second Claude\nreads it','read-only','claude','It decides what "done" should mean before reading how the change describes itself. Another one only looks at pictures of what changed on screen, and says which of your criteria are broken, and whether that is still a flaw given the plan. It also compares new backlog items with every title there is. It can\'t change anything.','prompts/review.md'],
 v:[2,2,'if','Good to\nmerge?','','claude','Real problems stop a merge. So does breaking one of your criteria for how it looks: a script decides that, at most twice for the same change. Smaller notes are kept for your next playtest.'],
 bk:[1,2,'process','Post what\'s wrong','','script','The review shows up on the pull request. For failed checks, the log is there.','scripts/post-review.sh'],
 n:to(0,2,'The loop','next run fixes it'),
 m:to(2,3,'Merge')
 },go:{n:'loop',m:'merge'},
 edges:['pr.r>ck.l','ck.r>u.l|yes','ck.b>bk.t|no','u.b>rd.t|yes','u.b-50>bk.t+40@r.5|no','rd.b>v.t','v.l>bk.r|no','v.b>m.t|yes','bk.l>n.r']},
merge:{up:'loop',title:'Merge',intro:'A plain script merges what passed. Anything that touches Claude\'s own rules comes to you instead.',file:'scripts/merge.sh',
 nodes:{
 i:to(0,0,'Tests and review'),
 au:[1,0,'if','Auto-merge\non?','','script','A project can turn it off, and then you merge everything yourself.'],
 ru:[2,0,'if','Touches its\nown rules?','','script','That means .github, .claude or CLAUDE.md. A chat may only change the backlog and plans, but the loop\'s own fixes to it merge like any other. A branch name the loop does not know comes to you as well.'],
 h:[1,1,'doc','Handed to you','you are assigned','you','Being assigned is what sends you the notification.'],
 g:[2,1,'if','Tested with the\nnewest main?','','script','A script puts exactly the version that was reviewed on top of the newest main. Only the backlog may differ from what was tested. If main moves in that very moment, GitHub refuses it and the script starts over. If the item was changed while it was being built, it goes back to Claude. If it was put on hold, it comes to you, even while the chat\'s hold is still waiting to be merged.','scripts/land.sh'],
 rc:[1,2,'if','Do both pass\ntogether?','','script','If other backlog items landed since the review, Claude first compares them with the new ones, with one short question. What looks the same is saved on hold and you are asked. The next run does the project\'s own checks again, on the change and the newest main together. That takes a few minutes and no Claude. If your project has no list of checks, this step is skipped and you are told.','scripts/recheck.sh'],
 bk:to(0,2,'The loop','next run fixes it'),
 d:[2,2,'end','Merged','','script','Three things follow.'],
 s:[0,3,'process','Update the\nlive site','','script','Only if the project has one.','.github/workflows/review.yml'],
 u:[1,3,'doc','Open the UAT,\nask questions','','script','A UAT for "ask me" items, and an issue for anything only you can answer.','scripts/ask-user.sh'],n:to(2,3,'The loop','next run')
 },go:{i:'review',n:'loop',bk:'loop'},
 edges:['i.r>au.l','au.r>ru.l|yes','au.b>h.t|no','ru.b-50>h.t+40@r.5|yes','ru.b>g.t|no','g.b-50>rc.t@r1.5|no','g.b>d.t|yes','rc.r>d.l|yes','rc.l>bk.r|no','d.b>s.t@r2.5','d.b>u.t@r2.5','d.b>n.t']},
stuck:{up:'loop',title:'Stuck',intro:'Three ways the loop gives up instead of burning usage. Each one ends with you being notified.',file:D,
 nodes:{
 a:[0,0,'if','4 rounds on one\npull request?','','script','It also stops when Claude looked at a pull request and changed nothing, or when its checks never started. Removing the label gives it four new rounds.'],
 b:[1,0,'if','6 runs on\none item?','','script','The work so far stays on its branch.'],
 c:[2,0,'if','2 failures\nin a row?','','script','After the first failure it just tries again. Running out of usage does not count.','scripts/remember-failure.sh'],
 m:[1,1,'process','Label it\n"needs-you"','','script','The label is what holds the loop back.'],
 y:[1,2,'doc','Assigned to you','GitHub notifies you','script','A comment on the pull request or issue says what happened.'],
 f:[1,3,'io','You clear it','','you','Remove the label from a pull request, or close the issue. For an item that takes too long, start a run by hand, or delete its branch to drop it.'],x:to(1,4,'What needs doing?')
 },go:{x:'pick'},
 edges:['a.b>m.t|yes','b.b>m.t|yes','c.b>m.t|yes','m.b>y.t','y.b>f.t','f.b>x.t']},
uat:{up:'feedback',title:'UAT',intro:'A UAT is a short list of things to try on one new feature: one to five cases, about a minute each. Only for items marked "ask".',file:SK+'ship/SKILL.md',
 nodes:{
 w:[0,0,'process','Write the cases','','claude','Claude lists everything it would want confirmed. What a machine can settle becomes a test. The rest becomes a case: do this, judge that.'],
 f:[1,0,'if','Written\ncompletely?','','script','Every case needs what to do, what to judge, and why only you can.','scripts/check-uat.sh'],
 j:[2,0,'if','Could a machine\njudge it?','','claude','The reviewer sends such cases back.','.github/workflows/review.yml'],
 i:[2,1,'doc','UAT issue','after the merge','script','It opens as soon as the feature is merged.','scripts/uat-issue.sh'],
 t:[1,1,'io','You tick\nand close','Good, or Not right','you','Skipping is fine. Nothing waits for it.'],
 talk:[2,2,'process','Talk it through','a chat, if you want','claude','A link under each case, and one for the whole UAT. The chat reads your ticks, saves what you agree on, and a script closes the issue, so the same feedback is not sorted twice. Cases you want to judge later keep it open.',SK+'interview/SKILL.md'],
 g:[0,1,'if','All good, no\ncomment?','','script','Then there is nothing to sort, and no Claude is used.',D],
 d:[0,2,'end','Done','','script','Nothing else happens.'],x:to(1,2,'Idea check')
 },go:{x:'idea-check'},
 edges:['w.r>f.l','f.b>w.b@r.52|no','f.r>j.l|yes','j.t>w.t@r-.55|yes','j.b>i.t|no','i.l>t.r','i.b>talk.t|or','talk.l>x.r','t.l>g.r','g.b>d.t|yes','g.b+45>x.t@r1.52|no']},
playtest:{up:'feedback',title:'Playtest',intro:'You roam the whole app while it holds still, with a short Q&A for the decisions only you can make.',file:'scripts/playtest-state.sh',
 nodes:{
 o:[0,0,'doc','Ready to playtest','','script','It waits as long as you like and costs nothing.'],
 t:[1,0,'io','You tick Start','','you','About 15 minutes is enough.'],
 a:[2,0,'process','Say "getting ready"','right away','script','Even if another run is busy. That one finishes first.','scripts/start-playtest.sh'],
 f:[2,1,'if','Feedback\nstill waiting?','','script','For example, a UAT you closed just before.',D],
 s:[1,1,'process','Sort it first','','claude','So the Q&A already knows about it.'],
 q:[2,2,'process','Write the Q&A','7 questions at most','claude','Claude checks the reviewer\'s notes against the app as it is right then. If you are over the usage limit, this waits.','.github/workflows/build.yml'],
 h:[1,2,'wait','App holds still','while you play','script','Nothing new gets built. Tick answers and comment with what you notice. What is ticked gets built.'],
 c:[0,2,'if','Closed within\n24 hours?','','you','Closing it says that you are done.'],x:to(0,3,'Idea check'),
 g:[1,3,'end','Building goes on','','script','The Start box comes back, unless you had already ticked or written something.',D]
 },go:{x:'idea-check'},
 edges:['o.r>t.l','t.r>a.l','a.b>f.t','f.l>s.r|yes','f.b>q.t|no','s.b>q.t-45@r1.5','q.l>h.r','h.l>c.r','c.b>x.t|yes','c.b+45>g.t@r2.52|no']},
release:{up:'versions',title:'Release button',intro:'Projects follow a label called v1. This button moves it, but only if no project would break.',file:'scripts/release.sh',
 nodes:{
 p:[0,0,'end','You press Release','','you','In Biryani on GitHub: Actions, Release, Run workflow.','.github/workflows/release.yml'],
 bk:[1,0,'if','Going back to\nan older one?','','you','Fill in a version such as v1.2 to go back. It passed its tests before, so they are not run again.'],
 t:[2,0,'if','Do all the\ntests pass?','','script','Every script runs against a stand-in for GitHub.','tests/test_scripts.py'],
 f:[2,1,'if','Still fits every\nproject?','','script','It compares v1 with each project\'s workflow files, both the saved copies and the real projects. A mismatch would stop a project without a word.','scripts/check-workflows.py'],
 r:[3,1,'end','Refused','it says why','script','Nothing moves. If the change needs new project files, it has to become v2.'],
 n:[2,2,'process','Name it v1.N','','script','Each release keeps its own name, so there is always a way back.'],
 m:[1,2,'process','Move v1 to it','','script','Projects pick it up on their next run.'],x:to(0,2,'Self-update')
 },go:{x:'update'},
 edges:['p.r>bk.l','bk.r>t.l|no','bk.b>f.l|yes','t.b>f.t|yes','t.r>r.t|no','f.r>r.l|no','f.b>n.t|yes','n.l>m.r','m.l>x.r']},
update:{up:'versions',title:'Self-update',intro:'At the start of each run, a plain script brings the project\'s Biryani files up to date.',file:'scripts/sync.sh',
 nodes:{
 a:[0,0,'end','A run starts','','script','Skipped while a project is paused, unless you started the run.'],
 c:[1,0,'process','Compare files','','script','Only the issue forms, Biryani\'s own part of CLAUDE.md, and the scripts that check the screens if the project uses it. Your backlog, settings and tests are never touched.','scripts/sync-files.py'],
 d:[2,0,'if','Anything\nout of date?','','script','Workflows, scripts and Claude\'s instructions always come from v1, so they are never behind.'],
 au:[2,1,'if','auto_update\non?','','script','A setting in the project\'s .github/biryani.json.'],
 w:[1,1,'process','Write them\nto main','one commit','script','No pull request: pressing Release was your OK.'],
 l:[1,2,'if','Anything left\nfor you?','','script','Such as a workflow file that needs something new, because the loop may not edit those.'],
 i:[0,2,'doc','One issue','closes by itself','script','If you close it, you won\'t hear about the same thing again.'],x:to(1,3,'What needs doing?')
 },go:{x:'pick'},
 edges:['a.r>c.l','c.r>d.l','d.b>au.t|yes','d.r>l.r@c2.6|no','au.l>w.r|yes','au.b>l.r|no','w.b>l.t','l.l>i.r|yes','l.b>x.t|no','i.b>x.l']}
};
// Where each box sits when its group is open: center x, center y, width, height
const SPOT={ideas:[125,168],
 interview:[385,168,190],
 'idea-check':[665,168,190],
 backlog:[1160,168],
 nas:[112,350,140,60],
pick:[350,390,176,112],
 usage:[580,390,170,112],
 build:[790,390],
 review:[1010,390,176,112],
 merge:[1210,390,110],
 wait:[580,512,150,60],
 save:[790,512,160,60],
 next:[580,605,160,60],
ready:[350,790,170],
 playtest:[580,790,170,80],
 comments:[800,790,160],
 uat:[1000,790,140],
 site:[1190,790,130],
 checkin:[350,882,170,60],
 release:[112,775,150,60],
 update:[112,875,150,60]};
// Groups: position when open, title offset, boxes, and the arrows inside
const GROUPS={
intake:{at:[20,84,1270,140],sub:"you decide what's worth building",title:18,boxes:['ideas','interview','idea-check','backlog'],arrows:['ideas.r>interview.l','interview.r>idea-check.l','idea-check.r>backlog.l|~OK: "just ship" or "ask me"']},
trigger:{at:[20,280,190,124],left:1,boxes:['nas'],arrows:[]},
loop:{at:[250,280,1040,370],sub:'runs by itself',title:220,boxes:['pick','usage','build','review','merge','save','wait','next'],arrows:['pick.r>usage.l|work','usage.r>build.l|yes','usage.b>wait.t|no','build.r>review.l|done','build.b>save.t|cut off','review.r>merge.l|yes','review.b>next.r|problems','merge.b-20>next.r','save.b>next.r','next.l>pick.b+44']},
versions:{at:[20,700,190,230],left:1,boxes:['release','update'],arrows:['release.b>update.t']},
feedback:{at:[250,700,1040,230],sub:"you judge what a machine can't",title:125,boxes:['ready','playtest','uat','site','comments','checkin'],arrows:['ready.r>playtest.l|Start','playtest.r>comments.l','site.l>uat.r','uat.l>comments.r','checkin.r>comments.b|~|dash']}};

# Set up the timer

Runs go back to back while there is work. The timer gets things going again after a
pause, a failure or a quiet spell. It runs on a home server that is always on. GitHub has a
timer of its own, but that starts hours late or not at all, so nothing here uses it. If the
server is off or its key stops working, nothing restarts a project, and nobody tells you.

You set this up once, for all projects. The server needs `bash`, `curl` and `python3`.

1. **Make a key.** On GitHub: Settings → Developer settings → Fine-grained tokens. Pick
   only the projects the timer starts, and give it one permission: **Actions: Read and
   write**.
2. **Make a user** on the server just for this, without a password or admin rights. The
   timer runs code it fetches, so it shouldn't run as root.
3. **Make a folder** that belongs to that user and that nobody else can open (mode 700),
   and put [biryani-timer.sh](../../server/biryani-timer.sh) in it.
4. **Save the key** in the same folder, in a file named `key` with nothing else in it
   (mode 600, same user). It never goes in this repo, which is public.
5. **Try it as that user:** `bash /path/to/biryani-timer.sh --check` says what it would do,
   and starts nothing. As root, it would leave files behind that the user can't change. It
   can't tell whether the key works. The first real start shows that.
6. **Switch off** anything that started the project before, or it gets started twice.
7. **Schedule it** as that user, every 5 minutes (`*/5 * * * *`):
   `bash /path/to/biryani-timer.sh`. The first time, it starts every project at once.

On TrueNAS, put the folder on a data pool, because updates can wipe the system disk. Add
the job under System → Advanced Settings → Cron Jobs, not with `crontab`, which TrueNAS
overwrites.

It writes what it did to `timer.log` in that folder.

## Reading usage for free

Optional. Without this, each run that has work spends one tiny Claude request on finding
out how much of your plan is used. With it, the timer reads that every 5 minutes, for free. It also starts a project as soon as
there is room again after a limit, instead of at its next turn.

1. **Give the timer's key one more permission:** **Variables: Read and write**.
2. **Install Claude Code in the timer's folder**, as the timer's user, with your folder in
   place of `/path/to`:
   `cd /path/to && HOME=/path/to bash -c 'curl -fsSL https://claude.ai/install.sh | bash'`
3. **Sign in:** `HOME=/path/to /path/to/.local/bin/claude`, then `/login`, with your normal
   Claude account. A `setup-token` key can't see usage. The login stays in that folder. It can
   use your Claude account, so nobody else should be able to open the folder.
4. **Check it:** `bash /path/to/biryani-timer.sh --check` ends with both percentages.

When the login runs out, `timer.log` says so and runs go back to the tiny request. Sign in
again the same way.

## Changing it later

Once it runs, everything is changed here, not on the server:

- **How often:** `every` in `policy.json`. It counts within about ten minutes. Turns
  follow the clock: 30 means on the hour and the half hour.
- **What the timer does:** [scripts/timer.py](../../scripts/timer.py). The server fetches the
  released version each time, so a change gets there when you press Release.

Three things still need you: the key, when it expires or a project is added, the Claude
login if you use it, and the `v1` in `biryani-timer.sh`, if there is ever a `v2`.

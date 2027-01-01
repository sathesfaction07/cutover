# Cutover

## In plain words

A website's owner switches to newer, stronger encryption. Browsers cope. But other programs connect to the same server: a
desktop app in an office, an app on an older tablet. Some of them will stop connecting, and the owner has to know which ones
before the switch.

- **Why it matters:** on 4 December 2026, India's cyber security agency [advised website operators](https://www.cert-in.org.in/s2cMainServlet?pageid=PUBVLNOTES02&VLCODE=CIAD-2026-0063)
  to move to newer encryption, including quantum-safe connections, and to test before a large rollout. [MOSIP](https://github.com/mosip/infra/issues/605),
  an open-source national ID platform, is making this kind of change. As of 31 December 2026, one unticked item was to list
  the programs that aren't browsers and confirm that they will still work.
- **Why the usual fix isn't enough:** a script that searches the code for known patterns does well on code it was written
  for. On 20 programs it wasn't written for, it got 7 right. Its worst mistakes said "not affected" about programs that do
  connect.
- **What this does:** an AI agent reads each program's code and reports facts, each with the line it came from. Code checks
  that the line is really there, and fixed rules decide. The AI never decides. When the code can't settle it, the answer is
  what to test or whom to ask.
- **Result:** 19 of the same 20 right. For MOSIP's plan, it found that their desktop registration app can't connect. I ran
  the exact Java version that app ships with, which confirmed it and showed a fix.
- **The quiet problem:** when a server turns on quantum-safe encryption, a program that can't use it still connects in the
  old way, and nobody is told. Of the 28 programs that connect, only 4 are ready, and all 4 run in a web browser.
  13 will keep using the older method. The other 11 need a test or an answer first.
- **Why a forward deployed engineer:** the question fits on one line of a checklist, and the answer is spread over a dozen
  programs. Someone has to read them, test what matters, and hand back a fix the team can use.

## See it work

Three real programs, judged by a plain script that searches the code for known patterns, and by Cutover.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/demo/demo-dark-narrow.svg">
  <source media="(max-width: 600px)" srcset="docs/demo/demo-light-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/demo/demo-dark-wide.svg">
  <img src="docs/demo/demo-light-wide.svg" width="860" alt="Cutover demo: which programs stop connecting when a server changes its encryption. The same scenes are written out below.">
</picture>

<details>
<summary>Read the demo as text</summary>

**1. A desktop app.** MOSIP’s Windows app for registering people: Will it still connect after the change?

- *A plain script:* Picks up Java 9.0.4 from a setup script. It can’t connect. **✓ Right, but it named the wrong Java version.**
- *With Cutover:* Finds the Java the app ships with: 11.0.8. A lab test then runs that exact Java. It can’t connect. **✓ Confirmed by the test, which also showed a fix.**

**2. An app it had never seen.** Jellyfin’s Android TV app: Will it still connect after the change?

- *A plain script:* Knows some ways of connecting, not this one. “It makes no connection to the server.” **✗ Wrong. It does connect.**
- *With Cutover:* Finds the line that opens the connection. Code checks that the line is there. “Android 7 to 13 does not trust the new root.” **✓ Right: older versions will be cut off.**

**3. The one it got wrong.** An Android app for community health workers: Will it still connect after the change?

- *A plain script:* “It makes no connection to the server.” **✗ Wrong. It does connect.**
- *With Cutover:* Finds one of the app’s two ways of connecting. “Android 5 to 13 does not trust the new root.” **✗ Too sure. The other way needs a test on real devices.**

20 programs neither was built on: 7 right (A plain script), 19 right (With Cutover). One run each, on real programs. For these 20 the change is a what-if: none of the projects has announced it.

These are saved results on real public programs, shortened: [MOSIP](cases/mosip-605/results), [home and media](cases/home-and-media/results), [health](cases/health-field-tools/results). MOSIP hasn't confirmed the finding yet.

</details>

## For engineers

Cutover reads the public code of each program that connects to a server and works out whether it will survive a TLS change:
TLS 1.3 only, a new certificate root, or quantum-safe key exchange. It gives a verdict for each one, with the lines of code
behind it.

[Full MOSIP report](cases/mosip-605/REPORT.md) · [Engagement readout](ENGAGEMENT.md)

## What it found

On MOSIP's planned certificate chain:

| Program | Verdict | Proof |
|:--|:--|:--|
| Desktop registration app, stable 1.2.0.x | **Can't connect** | Ran the exact Java it ships with (11.0.8) against Let's Encrypt's test site |
| Android registration app | **Can't connect on Android 13 or older** | Its code, and Android's published certificate lists. Not tested on a tablet |

The desktop app's Java handles the new encryption settings. Only the new certificate root (ISRG Root X2) stops it. **Fix:** leave out one certificate option, so the chain also links to the older root. The same Java then connects, and the server keeps its stronger key.

The 1.3 beta of the desktop app ships Java 21.0.3, which trusts the new root by Let's Encrypt's list.

The finding was [posted on MOSIP's issue](https://github.com/mosip/infra/issues/605#issuecomment-8250277554) on 31 December 2026. They have not confirmed it yet.

## Who is quantum-safe after the change

Quantum-safe here means the key exchange `X25519MLKEM768`, offered with no setting changed. As of 1 January 2027:

| Program | What happens | Fix |
|:--|:--|:--|
| DHIS2's Android app for health records | Not quantum-safe, and Android's planned update won't reach it. The app brings its own encryption library, Conscrypt 2.6.3 | Conscrypt [2.7.0 or later](https://github.com/google/conscrypt/releases/tag/2.7.0), which has it on by default. In the lab, 2.6.3 used the older method and 2.7.0 the quantum-safe one, on desktop Java. Not tested in the app |
| 6 other Android apps and libraries | Not yet. [Google plans it](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era) for Android 12 and later in January 2027 | None needed on Android 12 and later once the update arrives |
| 4 programs that **pass the first check** | They connect, and quietly use the older method: MOSIP's `print` and `onboarding`, and two health tools | Java 21.0.14, not released yet. Node 22.20 or 24.5 |

Every answer is in the reports: [MOSIP](cases/mosip-605/REPORT.md), [health](cases/health-field-tools/REPORT.md),
[home and media](cases/home-and-media/REPORT.md). No model call was needed: the facts the agent had already saved were enough.

## How it works

1. **Code gathers clues:** fixed searches for runtimes, connections and certificate checks, plus the exact version inside container images.
2. **An AI agent works out what they mean.** It reads more code where needed and reports facts with quotes.
3. **Code checks every quote** against the file. Facts with a made-up quote are rejected.
4. **Fixed rules decide the verdict.** Each rule names its public source. The AI never decides, and unknown facts never become a pass.
5. **A second set of rules** says whether the connection is quantum-safe. A fixed search first looks for programs that bring
   their own encryption library, because those don't follow their platform.
6. **A lab test** runs the real runtime for the verdicts that matter most.

The agent can only read files. It never runs a program's code.

## Results

The agent is compared with a plain script that uses fixed patterns. Both use the same rules. Model: `gemini-3.1-flash-lite`, free tier. Run on 31 December 2026.

| Programs | Script | Agent |
|:--|:--|:--|
| MOSIP: 12 programs both were built on | 10 of 12 | 12 of 12 |
| **Unseen: 20 programs neither was built on** | **7 of 20** | **19 of 20** |
| Quantum-safe answers: all 32 | 20 of 32 | 31 of 32 |

The script works on code it was written for and fails on code it wasn't. Its worst mistakes said "not affected" about programs that do connect. The agent made none of those here.

Please read these before quoting the numbers:

- Four of the unseen programs ran later the same day, because the day's free requests ran out. The agent was unchanged.
- The agent's one miss is `cht-android`. It uses both Android's in-app browser and a direct connection. The answer key counts the first and the agent reported the second.
- **Two MOSIP answers were corrected** after the agent's evidence showed the key was wrong. Both are marked in `case.json`. The first keys gave the script 12 of 12.
- **One fact in an unseen key was also corrected** (`test-data-generator` switches its certificate check off). It changed no verdict, so it moved neither score.
- The agent was redesigned twice using the MOSIP programs, then frozen before the unseen sets ran. The author had read the health programs before the final redesign, but not the home and media ones. On those 9, the script got 2 and the agent 9.
- One final step, reading exact versions from quoted lines, was applied to the saved MOSIP results without running the model again. It moved the agent from 11 to 12.
- It is one run per program, with a small sample and answer keys written by one author.
- **The quantum-safe row isn't a blind test.** The agent's facts had been seen before the rules and the key were written. The
  pass marks were [set first](docs/quantum-check.md): at least 30 of 32, and nothing wrongly called safe. The one miss is
  `cht-android` again.

### The quantum-safe rules against real programs

Before each run the rules said whether the program is quantum-safe. Then the real program connected, with its default
settings, to a server with MOSIP's planned list and to one that accepts only the quantum-safe method. The pass mark was every
one right.

| Run | Right |
|:--|:--|
| The Java MOSIP's desktop app ships with, Java 17, Node 22, and Python with OpenSSL 3.0 and 3.5 | [6 of 6](lab/quantum-first-run.json) |
| On GitHub's computers: [19 exact versions](lab/runtimes.json) of Java, Node and Conscrypt, from just before and just after the change where both are out | [19 of 19](https://github.com/sathesfaction07/cutover/actions/runs/53065802863) |

Two Java versions in the rules, 17.0.23 and 21.0.14, aren't out yet, so their "yes" is untested. Each version ran once in this test.

## Run it

```
pip install -e .[dev]
python -m cutover fetch  cases/mosip-605      # downloads the public code
python -m cutover script cases/mosip-605      # the plain script, no key needed
python -m cutover agent  cases/mosip-605      # needs GEMINI_API_KEY
python -m cutover score  cases/mosip-605
python -m cutover report cases/mosip-605
pytest
python -m cutover quantum cases/mosip-605    # the quantum-safe answers, no key needed
python checks/replay.py cases/mosip-605      # checks the published results again, no key needed
```

The lab tests' steps are at the top of [lab/run_lab.py](lab/run_lab.py) and [lab/run_quantum.py](lab/run_quantum.py).

## Checked automatically

- **On every change:** the tests run on Linux and Windows. The 32 programs are downloaded again, the plain script has to give the same answers, and every quote the agent gave still has to be in the file it names.
- **When the lab changes, or on request:** the Java that MOSIP's desktop app ships with is run against Let's Encrypt's test site,
  and the quantum-safe rules are tested on 19 real versions of Java, Node and Conscrypt.
- **Not repeated:** the AI agent's own run, because it needs a key, and looking up versions inside container images, because images are rebuilt. The saved answers are used instead.

## Limits

- It knows Java, Android and Node.js. Anything else gets "needs a test", not a guess.
- The quantum-safe rules hold for the versions known on 1 January 2027. Android's answer is due to change this month. No phone was
  tested. One user's [report on Jellyfin](https://github.com/jellyfin/jellyfin-android/issues/2300) and one
  [developer's phone test](https://github.com/home-assistant/android/pull/8147) agree with the Android rule.
- It judges the code at one commit. It can't see a deployment that adds certificates or replaces a runtime.
- It reports and suggests. It doesn't change anyone's settings.

# Cutover

[![test](https://github.com/sathesfaction07/cutover/actions/workflows/test.yml/badge.svg)](https://github.com/sathesfaction07/cutover/actions/workflows/test.yml)

**You're about to change your server's encryption settings. Which programs will stop connecting?**

Cutover reads the public code of each program that connects to a server and works out whether it will survive the change. It gives a verdict for each one, with the lines of code behind it.

## The real problem

- On 4 December 2026, [CERT-In advised website operators](https://www.cert-in.org.in/s2cMainServlet?pageid=PUBVLNOTES02&VLCODE=CIAD-2026-0063) to move to TLS 1.3, stronger certificates and quantum-safe key exchange, and to test before a large rollout.
- [MOSIP](https://github.com/mosip/infra/issues/605), an open-source national ID platform, is making this kind of change. As of 31 December 2026, one unticked item was to list the non-browser programs that connect and confirm that they will still work.

## What it found

On MOSIP's planned certificate chain:

| Program | Verdict | Proof |
|:--|:--|:--|
| Desktop registration app, stable 1.2.0.x | **Can't connect** | Ran the exact Java it ships with (11.0.8) against Let's Encrypt's test site |
| Android registration app | **Can't connect on Android 13 or older** | Its code, and Android's published certificate lists. Not tested on a tablet |

The desktop app's Java handles the new encryption settings. Only the new certificate root (ISRG Root X2) stops it. **Fix:** leave out one certificate option, so the chain also links to the older root. The same Java then connects, and the server keeps its stronger key.

The 1.3 beta of the desktop app ships Java 21.0.3, which trusts the new root by Let's Encrypt's list.

Full report: [cases/mosip-605/REPORT.md](cases/mosip-605/REPORT.md)

The finding was [posted on MOSIP's issue](https://github.com/mosip/infra/issues/605#issuecomment-8250277554) on 31 December 2026. They have not confirmed it yet.

## How it works

1. **Code gathers clues:** fixed searches for runtimes, connections and certificate checks, plus the exact version inside container images.
2. **An AI agent works out what they mean.** It reads more code where needed and reports facts with quotes.
3. **Code checks every quote** against the file. Facts with a made-up quote are rejected.
4. **Fixed rules decide the verdict.** Each rule names its public source. The AI never decides, and unknown facts never become a pass.
5. **A lab test** runs the real runtime for the verdicts that matter most.

The agent can only read files. It never runs a program's code.

## Results

The agent is compared with a plain script that uses fixed patterns. Both use the same rules. Model: `gemini-3.1-flash-lite`, free tier. Run on 31 December 2026.

| Programs | Script | Agent |
|:--|:--|:--|
| MOSIP: 12 programs both were built on | 10 of 12 | 12 of 12 |
| **Unseen: 20 programs neither was built on** | **7 of 20** | **19 of 20** |

The script works on code it was written for and fails on code it wasn't. Its worst mistakes said "not affected" about programs that do connect. The agent made none of those here.

Please read these before quoting the numbers:

- Four of the unseen programs ran later the same day, because the day's free requests ran out. The agent was unchanged.
- The agent's one miss is `cht-android`. It uses both Android's in-app browser and a direct connection. The answer key counts the first and the agent reported the second.
- **Two MOSIP answers were corrected** after the agent's evidence showed the key was wrong. Both are marked in `case.json`. The first keys gave the script 12 of 12.
- **One fact in an unseen key was also corrected** (`test-data-generator` switches its certificate check off). It changed no verdict, so it moved neither score.
- The agent was redesigned twice using the MOSIP programs, then frozen before the unseen sets ran. The author had read the health programs before the final redesign, but not the home and media ones. On those 9, the script got 2 and the agent 9.
- One final step, reading exact versions from quoted lines, was applied to the saved MOSIP results without running the model again. It moved the agent from 11 to 12.
- It is one run per program, with a small sample and answer keys written by one author.

## Run it

```
pip install -e .[dev]
python -m cutover fetch  cases/mosip-605      # downloads the public code
python -m cutover script cases/mosip-605      # the plain script, no key needed
python -m cutover agent  cases/mosip-605      # needs GEMINI_API_KEY
python -m cutover score  cases/mosip-605
python -m cutover report cases/mosip-605
pytest
python checks/replay.py cases/mosip-605      # checks the published results again, no key needed
```

The lab test's steps are at the top of [lab/run_lab.py](lab/run_lab.py).

## Checked automatically

- **On every change:** the tests run on Linux and Windows. The 32 programs are downloaded again, the plain script has to give the same answers, and every quote the agent gave still has to be in the file it names.
- **When the lab changes, or on request:** the Java that MOSIP's desktop app ships with is run against Let's Encrypt's test site.
- **Not repeated:** the AI agent's own run, because it needs a key, and looking up versions inside container images, because images are rebuilt. The saved answers are used instead.

## Limits

- It knows Java, Android and Node.js. Anything else gets "needs a test", not a guess.
- It checks TLS 1.3 and the certificate root. It doesn't yet check which key exchange methods a program supports, so it would miss a case like [Jellyfin's](https://github.com/jellyfin/jellyfin-android/issues/2300).
- It judges the code at one commit. It can't see a deployment that adds certificates or replaces a runtime.
- It reports and suggests. It doesn't change anyone's settings.

# Engagement readout: Cutover

There is no customer here. The brief is a real, public checklist from [MOSIP](https://github.com/mosip/infra/issues/605),
an open-source national ID platform. MOSIP didn't ask for this work and hasn't confirmed the finding yet. The programs and
the test results are real. The rollout below is a plan and hasn't been carried out.

## What was asked for, and what was needed

**The ask:** one unticked item on the checklist, to list the programs that aren't browsers and confirm that they will still
connect after the change.

**The answer from 12 of MOSIP's programs:** a list isn't enough. What matters is the exact version of Java or Android each
program runs on, and that is written in a different place in each one.

| Found | What it means |
|:--|:--|
| The desktop registration app can't connect | It must be dealt with before the switch, not after |
| Its Java copes with the new encryption. Only the new certificate root stops it | One certificate option fixes it, with no new release of the app |
| Three Android programs fail on Android 13 or older | The same certificate option is the first fix to test. Android 9 and older also has the new encryption switched off |
| Two services, `print` and `onboarding`, pass the first check but won't be quantum-safe | Nothing fails, so the switch would look finished when it isn't |
| Three programs can't be judged from their code alone | They are listed as "needs a test" or "needs an answer", with what to test or ask |

**Deliberately not built:** changing anyone's settings, and running a stranger's code. It reads and reports.

## Proof

| Claim | Evidence |
|:--|:--|
| 19 of 20 programs right that it wasn't built on. A plain script got 7 | Saved answers in `cases/`, and a test that compares them with the README |
| The desktop app is cut off, and the fix works | The exact Java it ships with, run against Let's Encrypt's test site: `cases/mosip-605/results/lab.json` |
| The quantum-safe rules match real programs | `lab/quantum-first-run.json`, and the pass marks set first in `docs/quantum-check.md` |
| Its quotes are real | Each one is looked up again in the program's code on every change |
| Android is cut off | Android's published certificate lists. **Not tested on a tablet** |

## Rollout

| Phase | What happens | Move on when |
|:--|:--|:--|
| 1. List | Take the programs from the server's own logs as well as from the code | Every program that connects has an owner |
| 2. Judge | Run Cutover on each one | Each has a verdict or a named question |
| 3. Test | Run the real version of whatever is cut off or unsure | Each verdict that matters has been tested |
| 4. Switch | Change a test server first, with the chain that also links to the older root | No program on the list fails to connect |

## Risks

- **A program nobody knows about.** Reading code can't find it. The server's logs can.
- **"Not affected" is the dangerous mistake.** The plain script made it. The agent didn't in these 32 programs, which is a
  small number.
- **The code isn't the whole story.** A company may add its own certificates or a different Java version when it installs a
  program.

## Next

- Ask Android again once Google's January 2027 update is out, and test it on a phone.
- Add rules for Python and Go programs, which now get "needs a test".

# The quantum-safe check: plan and pass marks

Written on 1 January 2027, before the rules were coded and before the lab runs.

## The question

A server owner turns on quantum-safe key exchange (`X25519MLKEM768`) and keeps an older method as a fallback. For each program
that connects: **is its connection quantum-safe afterwards, or does it quietly use the older method?** Nothing fails, so nobody
is told.

| Answer | Meaning |
|:--|:--|
| `safe` | It offers the quantum-safe method by default |
| `not_safe` | It connects with the older method. It is cut off if the server accepts only the quantum-safe one |
| `needs_info` | It runs on more than one version, and they differ. Someone has to say which is used |
| `needs_test` | The code can't settle it |
| `not_affected` | It makes no connection |

## Facts the rules use, as of 1 January 2027

| What | Offers it by default | Source |
|:--|:--|:--|
| Java 27 | Yes | [JEP 527](https://openjdk.org/jeps/527) |
| Java 25 | From 25.0.5 | [Release notes](https://www.oracle.com/java/technologies/javase/25-0-5-relnotes.html) |
| Java 21 and 17 | From 21.0.14 and 17.0.23, neither released yet. Oracle's own Java 17 gets it in 17.0.22 | [21](https://bugs.openjdk.org/browse/JDK-8397354), [17](https://bugs.openjdk.org/browse/JDK-8399613), [release note](https://bugs.openjdk.org/browse/JDK-8377391) |
| Other Java versions | No | As above: no fix is listed for them |
| Node | From 22.20.0 and 24.5.0, and all of 25 and later. These are the versions built with OpenSSL 3.5 or later | [Node's version list](https://nodejs.org/dist/index.json), [OpenSSL 3.5 notes](https://github.com/openssl/openssl/blob/openssl-3.5.0/NEWS.md) |
| Android's own encryption library | Not yet. Planned for January 2027, on Android 12 and later | [Google, December 2026](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era) |
| Conscrypt, when an app brings its own copy | From 2.7.0 | [Release notes](https://github.com/google/conscrypt/releases/tag/2.7.0) |
| Browsers | Chrome and Edge 131, Firefox 132, Safari 26 | [Cloudflare's list](https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-support/) |

An app that brings its own encryption library, or sets its own list of methods, doesn't follow the table for its platform. Fixed
searches look for that first.

## Pass marks

1. **The rules against real programs.** Real versions of Java, Node, Python and Conscrypt connect to two test servers: one with
   MOSIP's planned list, one that accepts only the quantum-safe method. The rules give their answer before each run. **Every one
   must be right.** One miss is a fail, and is reported.
2. **The 32 programs.** The agent's saved facts go through the new rules. At least **30 of 32** must match the answer key, and
   **none may be called safe when the key says otherwise.**

## What this can't show

- The second mark isn't a blind test. The saved facts had been seen before this plan was written, and the key was written by the
  same person as the rules. It shows whether the facts are good enough for a second question. The first mark is the real test.
- Android phones aren't tested here.
- The rules hold for the versions known on 1 January 2027. Android's answer is due to change this month.

## Results (1 January 2027)

| Pass mark | Result |
|:--|:--|
| Every prediction about a real program right | Met. 6 of 6 on one computer ([answers](../lab/quantum-first-run.json)), then [19 of 19](https://github.com/sathesfaction07/cutover/actions/runs/53065802863) on GitHub |
| At least 30 of 32 programs match the key, and none wrongly called safe | Met. 31 of 32, none wrongly called safe. The miss is `cht-android`, as expected. The plain script got 20 |

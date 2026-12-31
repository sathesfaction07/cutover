# Note for MOSIP infra issue 605

Posted on 31 December 2026: [the comment](https://github.com/mosip/infra/issues/605#issuecomment-8250277554). The text below is what was posted. MOSIP has not confirmed it.

---

> For the open item "Non-browser clients … are listed and confirmed to work with TLS 1.3, P-384 and the ISRG Root X2 chain".

We checked the two registration clients against the planned chain, using public code and the real Java runtime.

**1. The stable desktop registration client (1.2.0.x) can't connect to a server using the X2-only chain.**

- [`configure.sh`](https://github.com/mosip/registration-client/blob/22fe01f99b33969b09c5154aade4af6480d53920/registration/configure.sh#L85) bundles Zulu JRE 11.0.8 (July 2020). Its trust store has ISRG Root X1 but not X2.
- We ran that JRE, downloaded from Azul, against Let's Encrypt's test sites:

  | Chain | Result |
  |:--|:--|
  | Ends at X2 (`valid.x2.test-certs.letsencrypt.org`) | Failed: `PKIX path building failed` |
  | X2, then X1 (`letsencrypt.org`) | HTTP 200 |

- TLS 1.3 with `secp384r1` works on this JRE. Only the root is the problem.
- `develop` and `release-1.3.x` bundle Java 21.0.3. By Let's Encrypt's list, that version trusts X2. We didn't run it.

**2. The Android registration client is affected on Android 13 and earlier.**

- The [user guide](https://docs.mosip.io/1.2.0/modules/android-registration-client/android-registration-client-user-guide) asks for Android 10 to 13.
- Android's [published CA list](https://android.googlesource.com/platform/system/ca-certificates/) has no ISRG Root X2 in the first release of versions 9 to 13. It appears in 14.
- We read the code and the CA lists. We didn't test on a tablet.

**A fix that keeps the P-384 key:** leave out `--preferred-chain "ISRG Root X2"`. Let's Encrypt's default chain then also links to ISRG Root X1. The trade-off is that the chain is no longer all ECDSA, because X1 is an RSA root. The k8s-infra guide already describes this option for older clients.

**What we can't see:** a deployment that adds the root to its own devices or replaces the bundled JRE won't have this problem.

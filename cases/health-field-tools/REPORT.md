# Health field tools: the same change, on programs nobody tuned for

A what-if test. A health server these programs connect to accepts only TLS 1.3 and serves a certificate chain that ends at ISRG Root X2. None of these projects has announced this change.

Source: https://letsencrypt.org/docs/certificate-compatibility/

## Cut off on some versions

**odk-collect** (Android app for filling in survey forms): Android 8 to 13 does not trust the new root.
- [gradle/libs.versions.toml:3](https://github.com/getodk/collect/blob/dce0f30d3a327fd599d92fa624cfc2b56748839b/gradle/libs.versions.toml#L3): `minSdk = "26"`
- [collect_app/src/main/java/org/odk/collect/android/instancemanagement/send/OpenRosaServerInstanceUploader.kt:25](https://github.com/getodk/collect/blob/dce0f30d3a327fd599d92fa624cfc2b56748839b/collect_app/src/main/java/org/odk/collect/android/instancemanagement/send/OpenRosaServerInstanceUploader.kt#L25): `import javax.net.ssl.HttpsURLConnection`
- [open-rosa/src/main/java/org/odk/collect/openrosa/http/okhttp/OkHttpOpenRosaServerClientProvider.java:29](https://github.com/getodk/collect/blob/dce0f30d3a327fd599d92fa624cfc2b56748839b/open-rosa/src/main/java/org/odk/collect/openrosa/http/okhttp/OkHttpOpenRosaServerClientProvider.java#L29): `import okhttp3.OkHttpClient;`
- [collect_app/src/main/res/xml/network_security_config.xml:5](https://github.com/getodk/collect/blob/dce0f30d3a327fd599d92fa624cfc2b56748839b/collect_app/src/main/res/xml/network_security_config.xml#L5): `<certificates src="system"/>`

**dhis2-capture** (Android app for recording health data): Android 6 to 13 does not trust the new root.
- [gradle/libs.versions.toml:7](https://github.com/dhis2/dhis2-android-capture-app/blob/1657a145a160f29e5a91775fe3bbf57d3c315ae9/gradle/libs.versions.toml#L7): `minSdk = "23"`
- [app/src/main/java/org/dhis2/App.kt:188](https://github.com/dhis2/dhis2-android-capture-app/blob/1657a145a160f29e5a91775fe3bbf57d3c315ae9/app/src/main/java/org/dhis2/App.kt#L188): `if (!D2Manager.isD2Instantiated()) setUpServerComponent()`
- [sync/src/androidMain/kotlin/org/dhis2/mobile/sync/data/AndroidSyncRepository.kt:194](https://github.com/dhis2/dhis2-android-capture-app/blob/1657a145a160f29e5a91775fe3bbf57d3c315ae9/sync/src/androidMain/kotlin/org/dhis2/mobile/sync/data/AndroidSyncRepository.kt#L194): `override suspend fun isLoggedIn() = D2Manager.isD2Instantiated() && d2.userModule().blockingIsLogged()`

**cht-android** (Android app used by community health workers): Android 5 to 13 does not trust the new root.
- [src/main/java/org/medicmobile/webapp/mobile/SimpleJsonClient2.java:121](https://github.com/medic/cht-android/blob/11bb3b955eace59b24127db4b8df4ebc9178bfbf/src/main/java/org/medicmobile/webapp/mobile/SimpleJsonClient2.java#L121): `HttpURLConnection conn = (HttpURLConnection) url.openConnection();`
- [build.gradle:123](https://github.com/medic/cht-android/blob/11bb3b955eace59b24127db4b8df4ebc9178bfbf/build.gradle#L123): `minSdkVersion 21 // Android 5.0`

## Needs a test

**cht-couch2pg** (Service that copies health data into a reporting database): Node 10.24.1 may lack the new root.
- [libs/couch2pg.js:16](https://github.com/medic/cht-couch2pg/blob/7d5b5c08d5807305fed0b7db13ba9cb5f2912e75/libs/couch2pg.js#L16): `new PouchDB(couchUrl),`
- [Dockerfile:2](https://github.com/medic/cht-couch2pg/blob/7d5b5c08d5807305fed0b7db13ba9cb5f2912e75/Dockerfile#L2): `ARG node_version=10`
- [Dockerfile:3](https://github.com/medic/cht-couch2pg/blob/7d5b5c08d5807305fed0b7db13ba9cb5f2912e75/Dockerfile#L3): `FROM node:$node_version-buster-slim as base_couch2pg_build`

**pyodk** (Python library for the ODK server): There is no rule for this kind of program yet.
- [pyodk/_utils/session.py:104](https://github.com/getodk/pyodk/blob/cbea8404132f57c623d9692aefeb48f36cea151b/pyodk/_utils/session.py#L104): `class Session(RequestsSession):`
- [pyodk/_utils/session.py:131](https://github.com/getodk/pyodk/blob/cbea8404132f57c623d9692aefeb48f36cea151b/pyodk/_utils/session.py#L131): `self.mount("https://", Adapter(timeout=120, blocksize=self.blocksize))`
- [pyproject.toml:9](https://github.com/getodk/pyodk/blob/cbea8404132f57c623d9692aefeb48f36cea151b/pyproject.toml#L9): `requires-python = ">=3.11"`

## Needs an answer

**openmrs-sync2** (Server add-on that syncs a clinic with a central server): It accepts Java 1.7.0, which has no TLS 1.3 and does not trust the new root. Ask which is used.
- [api/src/main/java/org/openmrs/module/sync2/api/sync/SyncClient.java:50](https://github.com/openmrs/openmrs-module-sync2/blob/24f0cda58967a21be8a2848cac97fde61fc24589/api/src/main/java/org/openmrs/module/sync2/api/sync/SyncClient.java#L50): `private RestTemplate restTemplate = new RestTemplate();`
- [pom.xml:203](https://github.com/openmrs/openmrs-module-sync2/blob/24f0cda58967a21be8a2848cac97fde61fc24589/pom.xml#L203): `<javaVersion>1.7</javaVersion>`

## Will connect

**cht-user-management** (Service that manages health worker accounts): Node 20.20.2 trusts the new root.
- [src/lib/cht-session.ts:45](https://github.com/medic/cht-user-management/blob/c8da184a9eec3e3978ddf7c8016010083323344f/src/lib/cht-session.ts#L45): `this.axiosInstance = axios.create({ baseURL: ChtSession.createUrl(creationDetails.authInfo, ''), headers: { Cookie: creationDetails.sessionT`
- [Dockerfile:1](https://github.com/medic/cht-user-management/blob/c8da184a9eec3e3978ddf7c8016010083323344f/Dockerfile#L1): `FROM node:20-alpine`

**test-data-generator** (Tool that uploads test data): Node 20.20.2 trusts the new root.
- [src/doc-writer.ts:13](https://github.com/medic/test-data-generator/blob/e47dc9501f12136402eacfd72304737650fb0353/src/doc-writer.ts#L13): `const response = await fetch(path, {`
- [src/index.ts:8](https://github.com/medic/test-data-generator/blob/e47dc9501f12136402eacfd72304737650fb0353/src/index.ts#L8): `process.env.NODE_TLS_REJECT_UNAUTHORIZED = String(0); // allow self-signed certificates`
- [Dockerfile:1](https://github.com/medic/test-data-generator/blob/e47dc9501f12136402eacfd72304737650fb0353/Dockerfile#L1): `FROM node:20-slim`

**odk-central-frontend** (Website for managing surveys): Current browsers trust the new root.
- [apps/central/src/main.js:26](https://github.com/getodk/central-frontend/blob/6bccc453f7d64a55a5323437ea7ad0d2bd248699/apps/central/src/main.js#L26): `const { sentryDsn } = await fetch('/client-config.json')`
- [apps/central/src/container.js:12](https://github.com/getodk/central-frontend/blob/6bccc453f7d64a55a5323437ea7ad0d2bd248699/apps/central/src/container.js#L12): `import axios from 'axios';`
- [package.json:10](https://github.com/getodk/central-frontend/blob/6bccc453f7d64a55a5323437ea7ad0d2bd248699/package.json#L10): `"node": "26.13.1",`

## Not affected

**odk-validate** (Tool that checks a form file): It makes no connection to the server.
- [README.md:5](https://github.com/getodk/validate/blob/4ba820e9831582b10e0684d57b4b5278ee3f5974/README.md#L5): `ODK Validate is a desktop Java application for confirming that a form is compliant with the [ODK XForms spec](http://opendatakit.github.io/x`
- [build.gradle:28](https://github.com/getodk/validate/blob/4ba820e9831582b10e0684d57b4b5278ee3f5974/build.gradle#L28): `languageVersion = JavaLanguageVersion.of(17)`

**javarosa** (Library that processes forms): It makes no connection to the server.
- [README.md:7](https://github.com/getodk/javarosa/blob/297297fe3c23e60e7b879f57a41f0c485e420c95/README.md#L7): `JavaRosa is a Java library for rendering forms that are compliant with [ODK XForms spec](http://getodk.github.io/xforms-spec). It is at the `
- [CONTRIBUTING.md:6](https://github.com/getodk/javarosa/blob/297297fe3c23e60e7b879f57a41f0c485e420c95/CONTRIBUTING.md#L6): `JavaRosa is used primarily as a dependency for Android apps, and its main client is [ODK Collect](http://github.com/getodk/collect).`

## If the server also links to the older root (ISRG Root X1)

- **odk-collect**: breaks_on_some → breaks_on_some: Android 8 to 9 has TLS 1.3 off by default.
- **dhis2-capture**: breaks_on_some → breaks_on_some: Android 6 to 9 has TLS 1.3 off by default.
- **cht-android**: breaks_on_some → breaks_on_some: Android 5 to 9 has TLS 1.3 off by default.
- **cht-couch2pg**: needs_test → connects: Node 10.24.1 trusts the new root.
- **openmrs-sync2**: needs_info → needs_info: It accepts Java 1.7.0, which has no TLS 1.3. Ask which is used.

## Is the connection quantum-safe?

If the server offers the quantum-safe method `X25519MLKEM768` and keeps an older one as a fallback. Nothing fails when a program uses the older one, so nobody is told. As of 1 January 2027.

### Connects, but not quantum-safe

- **odk-collect**: Android doesn't offer it yet. Google plans it for Android 12 and later in January 2027. Android 8 to 11 isn't in that plan. [Source](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era)
- **dhis2-capture**: It brings its own encryption library, Conscrypt 2.6.3, so Android's updates don't reach it. The quantum-safe method is the default from 2.7.0. [Source](https://github.com/google/conscrypt/releases/tag/2.7.0)
  - [app/src/main/java/org/dhis2/data/server/SSLContextInitializer.kt:19](https://github.com/dhis2/dhis2-android-capture-app/blob/1657a145a160f29e5a91775fe3bbf57d3c315ae9/app/src/main/java/org/dhis2/data/server/SSLContextInitializer.kt#L19): `Security.insertProviderAt(Conscrypt.newProvider(), 1)`
  - [gradle/libs.versions.toml:52](https://github.com/dhis2/dhis2-android-capture-app/blob/1657a145a160f29e5a91775fe3bbf57d3c315ae9/gradle/libs.versions.toml#L52): `conscrypt = "2.6.3"`
- **cht-android**: Android doesn't offer it yet. Google plans it for Android 12 and later in January 2027. Android 5 to 11 isn't in that plan. [Source](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era)
- **cht-couch2pg**: Node 10.24.1 offers only the older methods. [Source](https://nodejs.org/dist/index.json)
- **cht-user-management**: Node 20.20.2 offers only the older methods. [Source](https://nodejs.org/dist/index.json)
- **test-data-generator**: Node 20.20.2 offers only the older methods. [Source](https://nodejs.org/dist/index.json)

### Needs a test

- **pyodk**: There is no rule for this kind of program yet.

### Needs an answer

- **openmrs-sync2**: It accepts Java 1.7. Not every version from there on offers it. Ask which is used. [Source](https://bugs.openjdk.org/browse/JDK-8377391)

### Quantum-safe

- **odk-central-frontend**: Current browsers offer the quantum-safe method. [Source](https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-support/)

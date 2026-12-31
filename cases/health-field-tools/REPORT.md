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

## If the server also links to the older root (ISRG Root X1)

- **odk-collect**: breaks_on_some → breaks_on_some: Android 8 to 9 has TLS 1.3 off by default.
- **dhis2-capture**: breaks_on_some → breaks_on_some: Android 6 to 9 has TLS 1.3 off by default.
- **cht-android**: breaks_on_some → breaks_on_some: Android 5 to 9 has TLS 1.3 off by default.
- **cht-couch2pg**: needs_test → connects: Node 10.24.1 trusts the new root.
- **openmrs-sync2**: needs_info → needs_info: It accepts Java 1.7.0, which has no TLS 1.3. Ask which is used.

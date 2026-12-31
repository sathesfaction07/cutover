# Home and media tools: a second set nobody tuned for

A what-if test. A server these programs connect to accepts only TLS 1.3 and serves a certificate chain that ends at ISRG Root X2. None of these projects has announced this change.

Source: https://letsencrypt.org/docs/certificate-compatibility/

## Cut off on some versions

**ha-android** (Android companion app for a home server; judge the phone app): Android 7 to 13 does not trust the new root.
- [common/src/main/kotlin/io/homeassistant/companion/android/common/data/HomeAssistantApis.kt:19](https://github.com/home-assistant/android/blob/38a9329c438148e4027e0ce35b08c5092a4244dd/common/src/main/kotlin/io/homeassistant/companion/android/common/data/HomeAssistantApis.kt#L19): `import okhttp3.OkHttpClient`
- [gradle/libs.versions.toml:12](https://github.com/home-assistant/android/blob/38a9329c438148e4027e0ce35b08c5092a4244dd/gradle/libs.versions.toml#L12): `androidSdk-min = "24"`
- [app/src/main/res/xml/network_security_config.xml:8](https://github.com/home-assistant/android/blob/38a9329c438148e4027e0ce35b08c5092a4244dd/app/src/main/res/xml/network_security_config.xml#L8): `<certificates src="system"/>`

**jellyfin-tv** (Android TV app for a media server): Android 7 to 13 does not trust the new root.
- [app/src/main/java/org/jellyfin/androidtv/telemetry/TelemetryService.kt:69](https://github.com/jellyfin/jellyfin-androidtv/blob/f03de2d35b96f443689d08f98790814ded96fbe4/app/src/main/java/org/jellyfin/androidtv/telemetry/TelemetryService.kt#L69): `val connection = URL(url).openConnection() as HttpURLConnection`
- [gradle/libs.versions.toml:8](https://github.com/jellyfin/jellyfin-androidtv/blob/f03de2d35b96f443689d08f98790814ded96fbe4/gradle/libs.versions.toml#L8): `android-minSdk = "24"`
- [app/src/main/res/xml/network_security_config.xml:5](https://github.com/jellyfin/jellyfin-androidtv/blob/f03de2d35b96f443689d08f98790814ded96fbe4/app/src/main/res/xml/network_security_config.xml#L5): `<certificates src="system" />`

## Needs a test

**jellyfin-mpv-shim** (Desktop player for a media server): There is no rule for this kind of program yet.
- [jellyfin_mpv_shim/utils.py:164](https://github.com/jellyfin/jellyfin-mpv-shim/blob/bbeb88ba481aa6f51e5eb02e71725b00f0fa81bd/jellyfin_mpv_shim/utils.py#L164): `def server_tls(): """``(verify, cert)`` for a request to a Jellyfin server, as `requests` takes them: ``verify`` False under ``ignore_ssl_ce`
- [jellyfin_mpv_shim/mpvtk_browser/cast.py:177](https://github.com/jellyfin/jellyfin-mpv-shim/blob/bbeb88ba481aa6f51e5eb02e71725b00f0fa81bd/jellyfin_mpv_shim/mpvtk_browser/cast.py#L177): `r = requests.get(url, timeout=timeout, verify=verify, cert=cert)`
- [pyproject.toml:12](https://github.com/jellyfin/jellyfin-mpv-shim/blob/bbeb88ba481aa6f51e5eb02e71725b00f0fa81bd/pyproject.toml#L12): `requires-python = ">=3.9"`

**passwordless-nodejs** (Node.js library for a sign-in service): Node 18.0 may lack the new root.
- [src/PasswordlessClient.ts:27](https://github.com/bitwarden/passwordless-nodejs/blob/25aa21a8377392438569ed2843a77c9a562ad0c2/src/PasswordlessClient.ts#L27): `this._httpClient = axios.create({`
- [src/PasswordlessClient.ts:28](https://github.com/bitwarden/passwordless-nodejs/blob/25aa21a8377392438569ed2843a77c9a562ad0c2/src/PasswordlessClient.ts#L28): `baseURL: options?.baseUrl || "https://v4.passwordless.dev",`
- [package.json:67](https://github.com/bitwarden/passwordless-nodejs/blob/25aa21a8377392438569ed2843a77c9a562ad0c2/package.json#L67): `"node": ">=18.0"`

**git-pull** (Add-on that copies settings from a Git server): There is no rule for this kind of program yet.
- [git_pull/data/run.sh:31](https://github.com/home-assistant/app-git-pull/blob/e95f6a04bb8eb068c49f77d933f526f35050779d/git_pull/data/run.sh#L31): `echo " StrictHostKeyChecking no"`
- [git_pull/data/run.sh:52](https://github.com/home-assistant/app-git-pull/blob/e95f6a04bb8eb068c49f77d933f526f35050779d/git_pull/data/run.sh#L52): `if ! git clone "$REPOSITORY" "$CLONE_DIR"; then`
- [git_pull/Dockerfile:2](https://github.com/home-assistant/app-git-pull/blob/e95f6a04bb8eb068c49f77d933f526f35050779d/git_pull/Dockerfile#L2): `ARG BUILD_FROM=ghcr.io/home-assistant/base:3.24-2026.12.0@sha256:79952bf1e1155b2b2480898792a3168a133bc4c094ed5c0bf343fc2a0d06f858`

## Needs an answer

**passwordless-java** (Java library for a sign-in service): It accepts Java 8, which has no TLS 1.3 and does not trust the new root. Ask which is used.
- [src/main/java/com/bitwarden/passwordless/PasswordlessClientImpl.java:29](https://github.com/bitwarden/passwordless-java/blob/ab36f2311a050253a43993ff5178eeeb70e8cd5d/src/main/java/com/bitwarden/passwordless/PasswordlessClientImpl.java#L29): `passwordlessHttpClient.sendRequest(request, null);`
- [pom.xml:41](https://github.com/bitwarden/passwordless-java/blob/ab36f2311a050253a43993ff5178eeeb70e8cd5d/pom.xml#L41): `<java.version>8</java.version>`
- [src/main/java/com/bitwarden/passwordless/PasswordlessClientBuilder.java:126](https://github.com/bitwarden/passwordless-java/blob/ab36f2311a050253a43993ff5178eeeb70e8cd5d/src/main/java/com/bitwarden/passwordless/PasswordlessClientBuilder.java#L126): `httpClient = HttpClientBuilder.create()`

## Will connect

**jellyfin-vue** (Website for a media server): Current browsers trust the new root.
- [packages/frontend/src/plugins/remote/axios.ts:14](https://github.com/jellyfin/jellyfin-vue/blob/f884a0997a3c3e1e35d426bf78155571807382fd/packages/frontend/src/plugins/remote/axios.ts#L14): `public readonly instance = axios.create();`
- [packages/frontend/src/utils/external-config.ts:56](https://github.com/jellyfin/jellyfin-vue/blob/f884a0997a3c3e1e35d426bf78155571807382fd/packages/frontend/src/utils/external-config.ts#L56): `await fetch('config.json', { cache: 'no-store' })`
- [packaging/docker/Dockerfile:3](https://github.com/jellyfin/jellyfin-vue/blob/f884a0997a3c3e1e35d426bf78155571807382fd/packaging/docker/Dockerfile#L3): `FROM node:24-slim AS build`

**passman-extension** (Browser extension for a password manager): Current browsers trust the new root.
- [src/entrypoints/background/messages/nextcloudServerMessagingConnectorApi.ts:38](https://github.com/nextcloud/passman-webextension/blob/b3e2deb8a8249a1ef61158a52abe11961aa46c33/src/entrypoints/background/messages/nextcloudServerMessagingConnectorApi.ts#L38): `const response = await fetch(message.data.url, message.data.init)`
- [src/entrypoints/background/messages/nextcloudServerMessagingConnectorApi.ts:38](https://github.com/nextcloud/passman-webextension/blob/b3e2deb8a8249a1ef61158a52abe11961aa46c33/src/entrypoints/background/messages/nextcloudServerMessagingConnectorApi.ts#L38): `const response = await fetch(message.data.url, message.data.init)`

## Not affected

**ha-cli** (Command line tool that runs on the home server itself): It makes no connection to the server.
- [client/transport.go:24](https://github.com/home-assistant/cli/blob/54adcffec09a59dc5314f9190a47c0e0852032b9/client/transport.go#L24): `if req.URL.Scheme != "http" { return nil, fmt.Errorf("unsupported protocol scheme %q, the endpoint has to be plain HTTP or a Unix socket", r`
- [client/transport.go:18](https://github.com/home-assistant/cli/blob/54adcffec09a59dc5314f9190a47c0e0852032b9/client/transport.go#L18): `// This is used instead of http.Client, as http.Transport links TLS and HTTP/2 // support into the binary even if it is never used. The Supe`

## If the server also links to the older root (ISRG Root X1)

- **ha-android**: breaks_on_some → breaks_on_some: Android 7 to 9 has TLS 1.3 off by default.
- **jellyfin-tv**: breaks_on_some → breaks_on_some: Android 7 to 9 has TLS 1.3 off by default.
- **passwordless-java**: needs_info → needs_info: It accepts Java 8, which has no TLS 1.3. Ask which is used.
- **passwordless-nodejs**: needs_test → connects: Node 18.0 trusts the new root.

## Is the connection quantum-safe?

If the server offers the quantum-safe method `X25519MLKEM768` and keeps an older one as a fallback. Nothing fails when a program uses the older one, so nobody is told. As of 1 January 2027.

### Connects, but not quantum-safe

- **ha-android**: Android doesn't offer it yet. Google plans it for Android 12 and later in January 2027. Android 7 to 11 isn't in that plan. [Source](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era)
- **jellyfin-tv**: Android doesn't offer it yet. Google plans it for Android 12 and later in January 2027. Android 7 to 11 isn't in that plan. [Source](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era)

### Needs a test

- **jellyfin-mpv-shim**: There is no rule for this kind of program yet.
- **git-pull**: There is no rule for this kind of program yet.

### Needs an answer

- **passwordless-java**: It accepts Java 8. Not every version from there on offers it. Ask which is used. [Source](https://bugs.openjdk.org/browse/JDK-8377391)
- **passwordless-nodejs**: It accepts Node 18.0. Not every version from there on offers it. Ask which is used. [Source](https://nodejs.org/dist/index.json)

### Quantum-safe

- **jellyfin-vue**: Current browsers offer the quantum-safe method. [Source](https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-support/)
- **passman-extension**: Current browsers offer the quantum-safe method. [Source](https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-support/)

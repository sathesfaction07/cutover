# MOSIP: moving to TLS 1.3 only and the ISRG Root X2 certificate chain

The server accepts only TLS 1.3 and serves a P-384 certificate whose chain ends at ISRG Root X2, with no link to the older ISRG Root X1.

Source: https://github.com/mosip/infra/issues/605

## Will be cut off

**registration-client** (Windows desktop app used to register people): It ships with Java 11.0.8, which does not trust the new root.
- Note: This is the stable 1.2.0.x line (master, latest release v1.2.0.2). The develop and release-1.3.x branches bundle Java 21.0.3, which trusts the new root by Let's Encrypt's list. Checked 2026-12-31.
- [registration/registration-services/src/main/java/io/mosip/registration/config/AppConfig.java:73](https://github.com/mosip/registration-client/blob/22fe01f99b33969b09c5154aade4af6480d53920/registration/registration-services/src/main/java/io/mosip/registration/config/AppConfig.java#L73): `public RestTemplate restTemplate() {`
- [registration/pom.xml:78](https://github.com/mosip/registration-client/blob/22fe01f99b33969b09c5154aade4af6480d53920/registration/pom.xml#L78): `<maven.compiler.source>11</maven.compiler.source>`
- [registration/configure.sh:85](https://github.com/mosip/registration-client/blob/22fe01f99b33969b09c5154aade4af6480d53920/registration/configure.sh#L85): `wget "${artifactory_url}/artifactory/libs-release-local/zulu11.41.23-ca-fx-jre11.0.8-win_x64.zip" -O "${work_dir}"/zulu11.41.23-ca-fx-jre11.`
- **Tested:** Its bundled Java 11.0.8, chain ending at the new root only: failed (FAILED PKIX path building failed: sun.security.provider.certpath.SunCertPathBuilderException: unable to find valid certification path to requested target)
- **Tested:** Same Java, chain that also links to the older root: connected (OK HTTP 200 TLS_AES_128_GCM_SHA256)
- **Tested:** Same Java, planned TLS 1.3 and key exchange settings, root installed: connected (OK HTTP 200 TLS_AES_256_GCM_SHA384; server saw ['TLSv1.3 secp384r1'])

## Cut off on some versions

**android-registration-client** (Android tablet app used to register people): Android 9 to 13 does not trust the new root.
- Note: MOSIP's user guide asks for Android 10 to 13: https://docs.mosip.io/1.2.0/modules/android-registration-client/android-registration-client-user-guide
- [android/clientmanager/src/main/java/io/mosip/registration/clientmanager/config/NetworkModule.java:17](https://github.com/mosip/android-registration-client/blob/99a9575fdd509fbc527b89ff505fc0dca19967fa/android/clientmanager/src/main/java/io/mosip/registration/clientmanager/config/NetworkModule.java#L17): `import okhttp3.OkHttpClient;`
- [android/clientmanager/src/main/java/io/mosip/registration/clientmanager/config/NetworkModule.java:73](https://github.com/mosip/android-registration-client/blob/99a9575fdd509fbc527b89ff505fc0dca19967fa/android/clientmanager/src/main/java/io/mosip/registration/clientmanager/config/NetworkModule.java#L73): `return client.build();`
- [android/app/build.gradle:72](https://github.com/mosip/android-registration-client/blob/99a9575fdd509fbc527b89ff505fc0dca19967fa/android/app/build.gradle#L72): `minSdkVersion 28`

**inji-wallet** (Mobile wallet app; judge the Android app): Android 7 to 13 does not trust the new root.
- [android/app/src/main/AndroidManifest.xml:21](https://github.com/inji/inji-wallet/blob/1bd8e369ed5b39f7ed9bd03f161cd76ccaf15388/android/app/src/main/AndroidManifest.xml#L21): `<uses-permission android:name="android.permission.INTERNET" />`
- [shared/request.ts:48](https://github.com/inji/inji-wallet/blob/1bd8e369ed5b39f7ed9bd03f161cd76ccaf15388/shared/request.ts#L48): `response = await fetch(requestUrl, {`
- [android/build.gradle:6](https://github.com/inji/inji-wallet/blob/1bd8e369ed5b39f7ed9bd03f161cd76ccaf15388/android/build.gradle#L6): `minSdkVersion = 24`

**mobileid-sdk** (Face matching library; judge the library, not its example app): Android 5 to 13 does not trust the new root.
- [src/index.tsx:81](https://github.com/mosip/mosip-mobileid-sdk/blob/8bbe67e66a476373c45490e712eba5d098dae9c2/src/index.tsx#L81): `let downloadRes: DownloadResult = await RNFS.downloadFile({ fromUrl: url, toFile: toFile, }).promise;`
- [android/gradle.properties:2](https://github.com/mosip/mosip-mobileid-sdk/blob/8bbe67e66a476373c45490e712eba5d098dae9c2/android/gradle.properties#L2): `MosipInjiFaceSdk_minSdkVersion=21`

## Needs a test

**compliance-toolkit-ui** (Compliance test tool; judge the Android app): Android's in-app browser must be tested on real versions.
- [android/app/src/main/AndroidManifest.xml:47](https://github.com/mosip/mosip-compliance-toolkit-ui/blob/3bf45b7d5158095f143249d6245db729416f2cc3/android/app/src/main/AndroidManifest.xml#L47): `<uses-permission android:name="android.permission.INTERNET" />`
- [android/variables.gradle:2](https://github.com/mosip/mosip-compliance-toolkit-ui/blob/3bf45b7d5158095f143249d6245db729416f2cc3/android/variables.gradle#L2): `minSdkVersion = 22`
- [src/app/app-config.service.ts:22](https://github.com/mosip/mosip-compliance-toolkit-ui/blob/3bf45b7d5158095f143249d6245db729416f2cc3/src/app/app-config.service.ts#L22): `this.http.get(this.appConfig.SERVICES_BASE_URL + "configs",{ withCredentials: true }).subscribe(`

## Needs an answer

**mock-mds** (Simulated fingerprint, iris and face device service, run by hand on a computer): It accepts Java 21, which does not trust the new root. Ask which is used.
- [MockMDS/src/main/java/io/mosip/mock/sbi/service/SBIServiceResponse.java:2306](https://github.com/mosip/mosip-mock-services/blob/3d2174d641ab77e2debb3b1227d79f810f7f11a6/MockMDS/src/main/java/io/mosip/mock/sbi/service/SBIServiceResponse.java#L2306): `OkHttpClient client = new OkHttpClient();`
- [MockMDS/src/main/java/io/mosip/mock/sbi/service/SBIServiceResponse.java:2318](https://github.com/mosip/mosip-mock-services/blob/3d2174d641ab77e2debb3b1227d79f810f7f11a6/MockMDS/src/main/java/io/mosip/mock/sbi/service/SBIServiceResponse.java#L2318): `Response response = client.newCall(requestInfo).execute();`
- [MockMDS/pom.xml:17](https://github.com/mosip/mosip-mock-services/blob/3d2174d641ab77e2debb3b1227d79f810f7f11a6/MockMDS/pom.xml#L17): `<java.version>21</java.version>`

**functional-tests** (Shared code for the API tests): It accepts Java 21, which does not trust the new root. Ask which is used.
- [apitest-commons/src/main/java/io/mosip/testrig/apirig/utils/RestClient.java:55](https://github.com/mosip/mosip-functional-tests/blob/085cfa94301738d901c5b70547dbf005cb762c2b/apitest-commons/src/main/java/io/mosip/testrig/apirig/utils/RestClient.java#L55): `getResponse = given().cookie(builder.build()).relaxedHTTPSValidation().filter(RestAssuredPrettyLogger.getMaskingFilter()).when().get(url);`
- [apitest-commons/pom.xml:42](https://github.com/mosip/mosip-functional-tests/blob/085cfa94301738d901c5b70547dbf005cb762c2b/apitest-commons/pom.xml#L42): `<maven.compiler.target>21</maven.compiler.target>`
- [apitest-commons/src/main/java/io/mosip/testrig/apirig/utils/Encrypt.java:33](https://github.com/mosip/mosip-functional-tests/blob/085cfa94301738d901c5b70547dbf005cb762c2b/apitest-commons/src/main/java/io/mosip/testrig/apirig/utils/Encrypt.java#L33): `HttpsURLConnection.setDefaultSSLSocketFactory(sc.getSocketFactory());`

## Will connect

**authentication-demo-ui** (Desktop demo that calls the ID authentication service): Java 11 meets the new settings. Its certificate check is switched off.
- [authentication-demo-ui/pom.xml:17](https://github.com/mosip/authentication-demo-ui/blob/064ed91800ed88b17fa6aacaa3de93af38d2f021/authentication-demo-ui/pom.xml#L17): `<maven.compiler.source>11</maven.compiler.source>`
- [authentication-demo-ui/src/main/java/io/mosip/authentication/demo/service/IdaController.java:986](https://github.com/mosip/authentication-demo-ui/blob/064ed91800ed88b17fa6aacaa3de93af38d2f021/authentication-demo-ui/src/main/java/io/mosip/authentication/demo/service/IdaController.java#L986): `RestTemplate restTemplate = new RestTemplate();`
- [authentication-demo-ui/src/main/java/io/mosip/authentication/demo/service/IdaController.java:1053](https://github.com/mosip/authentication-demo-ui/blob/064ed91800ed88b17fa6aacaa3de93af38d2f021/authentication-demo-ui/src/main/java/io/mosip/authentication/demo/service/IdaController.java#L1053): `HttpsURLConnection.setDefaultSSLSocketFactory(sc.getSocketFactory());`
- **Tested:** Certificate check switched off as in its code, on Java 11.0.8: connected (OK HTTP 200 TLS_AES_128_GCM_SHA256)

**print** (Service that prints ID cards): Java 21.0.13 meets the new settings.
- [src/main/java/io/mosip/print/util/RestApiClient.java:19](https://github.com/mosip/print/blob/fc3b844ba357423bafc296f6a63db56ba42a6821/src/main/java/io/mosip/print/util/RestApiClient.java#L19): `import org.springframework.web.client.RestTemplate;`
- [src/main/java/io/mosip/print/util/RestApiClient.java:36](https://github.com/mosip/print/blob/fc3b844ba357423bafc296f6a63db56ba42a6821/src/main/java/io/mosip/print/util/RestApiClient.java#L36): `private RestTemplate restTemplate;`
- [Dockerfile:1](https://github.com/mosip/print/blob/fc3b844ba357423bafc296f6a63db56ba42a6821/Dockerfile#L1): `FROM eclipse-temurin:21-jre-alpine`

**partner-portal** (Partner management website): Current browsers trust the new root.
- [pmp-ui-v2/src/services/HttpService.js:13](https://github.com/mosip/partner-management-portal/blob/ded004a7b3970235ca23eae19da0fe2e605550fe/pmp-ui-v2/src/services/HttpService.js#L13): `export const HttpService = axios.create({`
- [pmp-ui-v2/src/services/HttpService.js:15](https://github.com/mosip/partner-management-portal/blob/ded004a7b3970235ca23eae19da0fe2e605550fe/pmp-ui-v2/src/services/HttpService.js#L15): `baseURL: process.env.NODE_ENV !== 'production' ? '' : window._env_.REACT_APP_PARTNER_MANAGER_API_BASE_URL,`
- [pmp-ui-v2/Dockerfile:1](https://github.com/mosip/partner-management-portal/blob/ded004a7b3970235ca23eae19da0fe2e605550fe/pmp-ui-v2/Dockerfile#L1): `FROM node:21.7.3-alpine as build_pmp_uiv2`
- [pmp-ui-v2/Dockerfile:20](https://github.com/mosip/partner-management-portal/blob/ded004a7b3970235ca23eae19da0fe2e605550fe/pmp-ui-v2/Dockerfile#L20): `FROM nginx:1.29-alpine3.22-slim`

**onboarding** (Container job that sets up partners): Node 20.10.0 trusts the new root.
- [Dockerfile:1](https://github.com/mosip/mosip-onboarding/blob/c02b238684a0d4aa1228eb5eccd48e925f7f01c1/Dockerfile#L1): `FROM node:lts-alpine3.17`
- [certs/create-jwks.sh:17](https://github.com/mosip/mosip-onboarding/blob/c02b238684a0d4aa1228eb5eccd48e925f7f01c1/certs/create-jwks.sh#L17): `curl $ADD_SSL_CURL -s -D - -o /dev/null -X "POST" \`
- [default.sh:13](https://github.com/mosip/mosip-onboarding/blob/c02b238684a0d4aa1228eb5eccd48e925f7f01c1/default.sh#L13): `newman run onboarding.postman_collection.json --delay-request 2000 -e onboarding.postman_environment.json --bail \`

## Not affected

**ble-verifier-sdk** (Bluetooth library; judge the library, not its example app): It makes no connection to the server.
- [package.json:85](https://github.com/mosip/ble-verifier-sdk/blob/201bc1610951027cda7c21f466f31de20a13c12c/package.json#L85): `"react-native": "*"`
- [example/android/build.gradle:6](https://github.com/mosip/ble-verifier-sdk/blob/201bc1610951027cda7c21f466f31de20a13c12c/example/android/build.gradle#L6): `minSdkVersion = 21`

## If the server also links to the older root (ISRG Root X1)

- **registration-client**: breaks → connects: Java 11.0.8 meets the new settings.
- **android-registration-client**: breaks_on_some → breaks_on_some: Android 9 has TLS 1.3 off by default.
- **inji-wallet**: breaks_on_some → breaks_on_some: Android 7 to 9 has TLS 1.3 off by default.
- **mock-mds**: needs_info → connects: Java 21 meets the new settings.
- **functional-tests**: needs_info → connects: Java 21 meets the new settings.
- **mobileid-sdk**: breaks_on_some → breaks_on_some: Android 5 to 9 has TLS 1.3 off by default.

## Is the connection quantum-safe?

If the server offers the quantum-safe method `X25519MLKEM768` and keeps an older one as a fallback. Nothing fails when a program uses the older one, so nobody is told. As of 1 January 2027.

### Connects, but not quantum-safe

- **registration-client**: Java 11.0.8 offers only the older methods. [Source](https://bugs.openjdk.org/browse/JDK-8377391)
- **android-registration-client**: Android doesn't offer it yet. Google plans it for Android 12 and later in January 2027. Android 9 to 11 isn't in that plan. [Source](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era)
- **inji-wallet**: Android doesn't offer it yet. Google plans it for Android 12 and later in January 2027. Android 7 to 11 isn't in that plan. [Source](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era)
- **print**: Java 21.0.13.1 offers only the older methods. [Source](https://bugs.openjdk.org/browse/JDK-8377391)
- **onboarding**: Node 20.10.0 offers only the older methods. [Source](https://nodejs.org/dist/index.json)
- **mobileid-sdk**: Android doesn't offer it yet. Google plans it for Android 12 and later in January 2027. Android 5 to 11 isn't in that plan. [Source](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era)

### Needs a test

- **compliance-toolkit-ui**: Android's in-app browser offers it only where it is kept up to date. [Source](https://developer.android.com/blog/posts/securing-androids-network-connections-for-the-quantum-era)

### Needs an answer

- **mock-mds**: It accepts Java 21. Not every version from there on offers it. Ask which is used. [Source](https://bugs.openjdk.org/browse/JDK-8377391)
- **functional-tests**: It accepts Java 21. Not every version from there on offers it. Ask which is used. [Source](https://bugs.openjdk.org/browse/JDK-8377391)
- **authentication-demo-ui**: It accepts Java 11. Not every version from there on offers it. Ask which is used. [Source](https://bugs.openjdk.org/browse/JDK-8377391)

### Quantum-safe

- **partner-portal**: Current browsers offer the quantum-safe method. [Source](https://developers.cloudflare.com/ssl/post-quantum-cryptography/pqc-support/)

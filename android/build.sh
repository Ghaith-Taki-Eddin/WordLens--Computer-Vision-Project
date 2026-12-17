#!/bin/bash
set -eu
cd "$(dirname "$0")"
SDK="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
TOOLS="$SDK/build-tools/${BUILD_TOOLS:-36.1.0}"
JAR="$SDK/platforms/android-35/android.jar"
if [ -z "${JAVA_HOME:-}" ] && [ -d "/Applications/Android Studio.app" ]; then
  export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"
fi
export PATH="${JAVA_HOME:+$JAVA_HOME/bin:}$TOOLS:$PATH"
mkdir -p build/{classes,dex,assets}
python3 tools/pack.py build/assets/WordLens.html
aapt2 compile --dir app/src/main/res -o build/res.zip
aapt2 link -I "$JAR" --manifest app/src/main/AndroidManifest.xml -A build/assets -o build/base.apk build/res.zip
javac --release 11 -classpath "$JAR" -d build/classes app/src/main/java/app/wordlens/camera/MainActivity.java
jar cf build/classes.jar -C build/classes .
d8 --min-api 26 --lib "$JAR" --output build/dex build/classes.jar
(cd build/dex && zip -q -u ../base.apk classes.dex)
zipalign -f 4 build/base.apk build/aligned.apk
KEY="${KEYSTORE:-build/local-test.jks}"
if [ ! -f "$KEY" ]; then
 keytool -genkeypair -storetype JKS -keystore "$KEY" -alias local -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=WordLens Local Build" -storepass android -keypass android
fi
export SIGN_PASS="${SIGN_PASS:-android}"
apksigner sign --ks "$KEY" --ks-pass env:SIGN_PASS --out build/WordLens.apk build/aligned.apk
apksigner verify --verbose build/WordLens.apk

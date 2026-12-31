#!/usr/bin/env bash
# Build Tiny Voca Fast for Android.
#   scripts/build.sh            phone APK (arm64-v8a) -> dist/TinyVocaFast-<version>-arm64.apk
#   ABI=x86_64 scripts/build.sh emulator APK
# The repository has everything the app needs. Native libraries (eSpeak NG 1.52.0, libtvfspeed) are
# built from pinned sources when missing (REBUILD_NATIVE=1 rebuilds them). If the desktop add-on Tiny
# Voca Fast is installed (ADDON, default ~/.config/linda/addons/tinyVocaFast), its Python libraries,
# language front ends, eSpeak data and voice catalog are copied in first, to update them.
set -euo pipefail
cd "$(dirname "$0")/.."
ADDON=${ADDON:-$HOME/.config/linda/addons/tinyVocaFast}
LIB=$ADDON/lib
ABI=${ABI:-arm64-v8a}
MAIN=app/src/main
mkdir -p build

# Android SDK and NDK: ANDROID_HOME, else sdk.dir in local.properties, else ~/Android/Sdk
SDK=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
[ -n "$SDK" ] || [ ! -f local.properties ] || SDK=$(sed -n 's/^sdk\.dir=//p' local.properties)
SDK=${SDK:-$HOME/Android/Sdk}
[ -d "$SDK" ] || { echo "Android SDK not found: set ANDROID_HOME"; exit 1; }
[ -f local.properties ] || echo "sdk.dir=$SDK" > local.properties
export NDK=${NDK:-$(ls -d "$SDK"/ndk/* 2>/dev/null | sort -V | tail -1)}
[ -d "$NDK" ] || { echo "Android NDK not found: install it with the SDK manager, or set NDK"; exit 1; }

# eSpeak NG for Android (same output as the add-on's library: checked with scripts/sentences.json)
if [ "${REBUILD_NATIVE:-}" = 1 ] || [ ! -f $MAIN/jniLibs/$ABI/libespeak-ng.so ]; then
if [ ! -f native/build-$ABI/src/libespeak-ng/libespeak-ng.so ]; then
	if [ ! -d native/espeak-ng-1.52.0 ]; then
		[ -f native/espeak-ng-1.52.0.tar.gz ] || curl -fsSL -o native/espeak-ng-1.52.0.tar.gz https://github.com/espeak-ng/espeak-ng/archive/refs/tags/1.52.0.tar.gz
		[ "$(gzip -dc native/espeak-ng-1.52.0.tar.gz | git get-tar-commit-id)" = 4870adfa25b1a32b4361592f1be8a40337c58d6c ] \
			|| { echo "espeak-ng: not the 1.52.0 release"; exit 1; }
		tar -C native -xzf native/espeak-ng-1.52.0.tar.gz
	fi
	cmake -S native/espeak-ng-1.52.0 -B native/build-$ABI -G Ninja -DCMAKE_TOOLCHAIN_FILE=$NDK/build/cmake/android.toolchain.cmake \
		-DANDROID_ABI=$ABI -DANDROID_PLATFORM=26 -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DUSE_MBROLA=OFF -DUSE_LIBSONIC=OFF \
		-DUSE_LIBPCAUDIO=OFF -DUSE_KLATT=OFF -DUSE_SPEECHPLAYER=OFF -DUSE_ASYNC=OFF -DCMAKE_SHARED_LINKER_FLAGS="-Wl,-z,max-page-size=16384"
	cmake --build native/build-$ABI --target espeak-ng
fi
mkdir -p $MAIN/jniLibs/$ABI
"$NDK"/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip -o $MAIN/jniLibs/$ABI/libespeak-ng.so native/build-$ABI/src/libespeak-ng/libespeak-ng.so
fi
# The Egyptian voice's phonemizer: oddadmix's fork of eSpeak NG (GPL-3.0; only the library, its data is the voice package arz-g2p)
if [ "${REBUILD_NATIVE:-}" = 1 ] || [ ! -f $MAIN/jniLibs/$ABI/libespeak-arz.so ]; then
if [ ! -d native/espeak-ng-arz ]; then
	[ -f native/espeak-ng-arz.tar.gz ] || curl -fsSL -o native/espeak-ng-arz.tar.gz https://huggingface.co/oddadmix/tiny-voca-neural-egyptian-code-switching/resolve/608ae27657690b44f18559a44f68b743e7c5604e/espeak-ng-arz.tar.gz
	echo "d6d1c6444acd0263b2aebcebf87fe516e3a8708fed012af8607ecb8044e9030f  native/espeak-ng-arz.tar.gz" | sha256sum -c --quiet || exit 1
	mkdir -p native/espeak-ng-arz && tar -C native/espeak-ng-arz -xzf native/espeak-ng-arz.tar.gz
fi
cmake -S native/espeak-ng-arz -B native/build-arz-$ABI -G Ninja -DCMAKE_TOOLCHAIN_FILE=$NDK/build/cmake/android.toolchain.cmake \
	-DANDROID_ABI=$ABI -DANDROID_PLATFORM=26 -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DUSE_MBROLA=OFF -DUSE_LIBSONIC=OFF \
	-DUSE_LIBPCAUDIO=OFF -DUSE_KLATT=OFF -DUSE_SPEECHPLAYER=OFF -DUSE_ASYNC=OFF \
	-DCMAKE_SHARED_LINKER_FLAGS="-Wl,-z,max-page-size=16384 -Wl,-Bsymbolic"
cmake --build native/build-arz-$ABI --target espeak-ng
"$NDK"/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip -o $MAIN/jniLibs/$ABI/libespeak-arz.so native/build-arz-$ABI/src/libespeak-ng/libespeak-ng.so
fi
# Speed-up library (Rubber Band 4.0.0 and Sonic)
if [ "${REBUILD_NATIVE:-}" = 1 ] || [ ! -f $MAIN/jniLibs/$ABI/libtvfspeed.so ]; then scripts/build_speed.sh $ABI; fi

PY=$MAIN/python
if [ -d "$ADDON" ]; then
echo "updating the Python code, eSpeak data and catalog from the add-on at $ADDON"
# Python front ends (pure Python) and their data, from the add-on
for d in dizione tiny_voca_ru tiny_vanya phonemizer attr attrs segments joblib cloudpickle num2words; do
	rm -rf $PY/$d; cp -r $LIB/$d $PY/
done
cp $LIB/typing_extensions.py $PY/
for d in attrs cloudpickle dizione espeakng_loader joblib num2words phonemizer_fork tiny_vanya tiny_voca_ru typing_extensions; do
	rm -rf $PY/$d-*.dist-info; cp -r $LIB/$d-*.dist-info $PY/
done
# only the add-on's own language folders: the repository has more, and its own list of them (__init__.py, SOURCES.md)
for d in $ADDON/synthDrivers/_tinyVocaFast/frontends/*/; do
	d=$(basename "$d"); [ "$d" = __pycache__ ] && continue
	rm -rf $PY/tvf/frontends/$d; cp -r $ADDON/synthDrivers/_tinyVocaFast/frontends/$d $PY/tvf/frontends/
done
find $PY -name __pycache__ -prune -exec rm -rf {} +
# training, export and test code is never run by the app: leave it out (less code to trust)
(cd $PY/tiny_vanya && rm -f align.py annotate.py asr.py assets.py corpus.py data.py dump_mels.py evaluate.py export.py \
	export_coreml.py infer.py onnx_infer.py parallel.py prepare.py refine.py teacher.py train.py train_vocoder.py losses.py \
	model.py vocoder.py)  # journal.py stays: bilingual.py imports it
(cd $PY/tiny_voca_ru && rm -f checkpoint.py export.py infer.py model.py)
rm -rf $PY/joblib/test $PY/joblib/_dask.py $PY/phonemizer/main.py
rm -rf $MAIN/assets/espeak; mkdir -p $MAIN/assets/espeak; cp -r $LIB/espeakng_loader/espeak-ng-data $MAIN/assets/espeak/
# Catalog: the add-on's public packages (its local test voices are left out) and extra_catalog.json
python3 scripts/make_catalog.py $ADDON/synthDrivers/_tinyVocaFast/catalog.json $MAIN/assets/catalog.json
else
echo "no add-on at $ADDON: building with the Python code, eSpeak data and catalog in the repository"
# Catalog: the repository's, with any change to extra_catalog.json merged in
python3 scripts/make_catalog.py $MAIN/assets/catalog.json $MAIN/assets/catalog.json
fi
# front ends the add-on does not have (extra/frontends/<folder>, registered from FORKS.txt)
cp -r extra/frontends/*/ $PY/tvf/frontends/
python3 - "$PY/tvf/frontends/__init__.py" extra/frontends/FORKS.txt <<'PYEOF'
import sys
path, forks = sys.argv[1], sys.argv[2]
s = open(path).read(); head, sep, tail = s.partition("FORKS = {\n")
for line in open(forks):
	folder, env, note = line.rstrip("\n").split("\t")
	if f'\t"{folder}":' not in tail.split("}\n", 1)[0] + "}":
		tail = f'\t"{folder}": {env},  # Tiny Voca Fast for Android: {note}\n' + tail
open(path, "w").write(head + sep + tail)
PYEOF
find $PY -name __pycache__ -prune -exec rm -rf {} +
# security: the bundled libraries must be byte-identical to their published packages
python3 scripts/verify_python.py $PY
# security: every risky line of the Python the app runs must have been read (scripts/audit_reviewed.txt)
python3 scripts/audit_frontend.py $PY 2>/dev/null | sed "s|^$PY/||" | sort > build/audit.txt || true
if ! diff -q build/audit.txt scripts/audit_reviewed.txt >/dev/null; then
	echo "front-end code has lines that were not reviewed:"; diff scripts/audit_reviewed.txt build/audit.txt | head -40; exit 1
fi

# Pronunciation dictionaries (published in TinyVocaResources): rebuilt only with DICTIONARIES=1 (downloads ~1 GB once, into build/)
if [ "${DICTIONARIES:-}" = 1 ]; then python3 scripts/make_dictionaries.py; fi

# Samples: one sentence per speaker, spoken by the add-on's engine (needs the add-on and a Python with
# onnxruntime: VENV_PYTHON). The app plays the published ones: commit build/samples to
# the "voices" branch, then set SAMPLES_COMMIT in extra_packages.py and run scripts/pin_samples.py.
if [ -n "${VENV_PYTHON:-}" ]; then
	[ -d "$ADDON" ] || { echo "VENV_PYTHON: making samples needs the add-on at $ADDON"; exit 1; }
	TINY_VOCA_FAST_DATA=$PWD/build/voices "$VENV_PYTHON" scripts/make_samples.py $MAIN/assets/catalog.json build/samples-wav scripts/sentences.json
	mkdir -p build/samples
	for f in build/samples-wav/*.wav; do ffmpeg -loglevel error -y -i "$f" -map_metadata -1 -c:a libopus -b:a 32k build/samples/$(basename "${f%.wav}").ogg; done
fi

./gradlew --no-daemon -q testDebugUnitTest assembleRelease -Pabi=$ABI
VERSION=$(sed -n 's/.*versionName = "\(.*\)"/\1/p' app/build.gradle.kts)
mkdir -p dist
OUT=dist/TinyVocaFast-$VERSION-${ABI%%-*}.apk
cp app/build/outputs/apk/release/app-release.apk "$OUT"
ls -lh "$OUT"

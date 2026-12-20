#!/usr/bin/env bash
# Build Tiny Voca Fast for Android. Everything it packs comes from the Linda add-on Tiny Voca Fast
# (installed at ~/.config/linda/addons/tinyVocaFast) plus eSpeak NG 1.52.0 built here for Android.
#   scripts/build.sh            phone APK (arm64-v8a) -> dist/TinyVocaFast-<version>-arm64.apk
#   ABI=x86_64 scripts/build.sh emulator APK
set -euo pipefail
cd "$(dirname "$0")/.."
ADDON=$HOME/.config/linda/addons/tinyVocaFast
LIB=$ADDON/lib
NDK=$(ls -d "$HOME"/Android/Sdk/ndk/* | sort -V | tail -1)
ABI=${ABI:-arm64-v8a}
MAIN=app/src/main

# eSpeak NG for Android (same output as the add-on's library: checked with scripts/sentences.json)
if [ ! -f native/build-$ABI/src/libespeak-ng/libespeak-ng.so ]; then
	[ -d native/espeak-ng-1.52.0 ] || (cd native && curl -sL https://github.com/espeak-ng/espeak-ng/archive/refs/tags/1.52.0.tar.gz | tar xz)
	cmake -S native/espeak-ng-1.52.0 -B native/build-$ABI -G Ninja -DCMAKE_TOOLCHAIN_FILE=$NDK/build/cmake/android.toolchain.cmake \
		-DANDROID_ABI=$ABI -DANDROID_PLATFORM=26 -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DUSE_MBROLA=OFF -DUSE_LIBSONIC=OFF \
		-DUSE_LIBPCAUDIO=OFF -DUSE_KLATT=OFF -DUSE_SPEECHPLAYER=OFF -DUSE_ASYNC=OFF -DCMAKE_SHARED_LINKER_FLAGS="-Wl,-z,max-page-size=16384"
	cmake --build native/build-$ABI --target espeak-ng
fi
mkdir -p $MAIN/jniLibs/$ABI
"$NDK"/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip -o $MAIN/jniLibs/$ABI/libespeak-ng.so native/build-$ABI/src/libespeak-ng/libespeak-ng.so

# Python front ends (pure Python) and their data, from the add-on
PY=$MAIN/python
for d in dizione tiny_voca_ru tiny_vanya phonemizer attr attrs segments joblib cloudpickle num2words; do
	rm -rf $PY/$d; cp -r $LIB/$d $PY/
done
cp $LIB/typing_extensions.py $PY/
rm -rf $PY/*.dist-info; cp -r $LIB/{attrs,cloudpickle,dizione,espeakng_loader,joblib,num2words,phonemizer_fork,tiny_vanya,tiny_voca_ru,typing_extensions}-*.dist-info $PY/
rm -rf $PY/tvf/frontends; cp -r $ADDON/synthDrivers/_tinyVocaFast/frontends $PY/tvf/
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
# training, export and test code is never run by the app: leave it out (less code to trust)
(cd $PY/tiny_vanya && rm -f align.py annotate.py asr.py assets.py corpus.py data.py dump_mels.py evaluate.py export.py \
	export_coreml.py infer.py onnx_infer.py parallel.py prepare.py refine.py teacher.py train.py train_vocoder.py losses.py \
	model.py vocoder.py journal.py)
(cd $PY/tiny_voca_ru && rm -f checkpoint.py export.py infer.py model.py)
rm -rf $PY/joblib/test $PY/joblib/_dask.py $PY/dizione/__main__.py $PY/phonemizer/main.py
# security: every risky line of the Python the app runs must have been read (scripts/audit_reviewed.txt)
python3 scripts/audit_frontend.py $PY 2>/dev/null | sed "s|^$PY/||" | sort > build/audit.txt || true
if ! diff -q build/audit.txt scripts/audit_reviewed.txt >/dev/null; then
	echo "front-end code has lines that were not reviewed:"; diff scripts/audit_reviewed.txt build/audit.txt | head -40; exit 1
fi
rm -rf $MAIN/assets/espeak; mkdir -p $MAIN/assets/espeak; cp -r $LIB/espeakng_loader/espeak-ng-data $MAIN/assets/espeak/

# Pronunciation dictionaries (assets/dictionaries): rebuilt only with DICTIONARIES=1 (downloads ~1 GB once, into build/)
if [ "${DICTIONARIES:-}" = 1 ]; then python3 scripts/make_dictionaries.py; fi

# Catalog: the add-on's public packages (its local test voices are left out)
python3 scripts/make_catalog.py $ADDON/synthDrivers/_tinyVocaFast/catalog.json $MAIN/assets/catalog.json

# Samples: one sentence per speaker, spoken by the add-on's engine (needs a Python with onnxruntime: VENV_PYTHON)
if [ -n "${VENV_PYTHON:-}" ]; then
	TINY_VOCA_FAST_DATA=$PWD/build/voices "$VENV_PYTHON" scripts/make_samples.py $MAIN/assets/catalog.json build/samples-wav scripts/sentences.json
	mkdir -p $MAIN/assets/samples
	for f in build/samples-wav/*.wav; do ffmpeg -loglevel error -y -i "$f" -c:a libopus -b:a 32k $MAIN/assets/samples/$(basename "${f%.wav}").ogg; done
fi

gradle --no-daemon -q assembleRelease -Pabi=$ABI
VERSION=$(sed -n 's/.*versionName = "\(.*\)"/\1/p' app/build.gradle.kts)
mkdir -p dist
OUT=dist/TinyVocaFast-$VERSION-${ABI%%-*}.apk
cp app/build/outputs/apk/release/app-release.apk "$OUT"
ls -lh "$OUT"

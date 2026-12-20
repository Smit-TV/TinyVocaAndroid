#!/usr/bin/env bash
# Build libtvfspeed.so (native/speed/speed.cpp with Rubber Band 4.0.0 and Sonic) for one ABI into
# app/src/main/jniLibs/<ABI>/. Sources are downloaded once into native/ and checked by SHA-256.
#   scripts/build_speed.sh arm64-v8a|x86_64     (needs NDK; see scripts/build.sh for how it is found)
set -euo pipefail
cd "$(dirname "$0")/.."
ABI=$1
: "${NDK:?set NDK to the Android NDK folder}"
RB=rubberband-4.0.0
RB_SHA=af050313ee63bc18b35b2e064e5dce05b276aaf6d1aa2b8a82ced1fe2f8028e9
SONIC_COMMIT=b93885dcb70aae50c6f76b0fe4e0868f029a077e

fetch() {  # url file sha256
	[ -f "native/$2" ] || curl -fsSL -o "native/$2" "$1"
	echo "$3  native/$2" | sha256sum -c --quiet - || { echo "checksum mismatch: native/$2"; exit 1; }
}
fetch https://breakfastquay.com/files/releases/$RB.tar.bz2 $RB.tar.bz2 $RB_SHA
[ -d native/$RB ] || tar -C native -xjf native/$RB.tar.bz2
if [ ! -d native/sonic ]; then
	# GitHub archives are not byte-stable, so the commit is checked instead of a hash
	curl -fsSL -o native/sonic.tar.gz https://github.com/waywardgeek/sonic/archive/$SONIC_COMMIT.tar.gz
	[ "$(gzip -dc native/sonic.tar.gz | git get-tar-commit-id)" = $SONIC_COMMIT ] || { echo "sonic: wrong commit"; exit 1; }
	mkdir native/sonic && tar -C native/sonic --strip-components=1 -xzf native/sonic.tar.gz
fi

case $ABI in
	arm64-v8a) TARGET=aarch64-linux-android26 ;;
	x86_64) TARGET=x86_64-linux-android26 ;;
	*) echo "unknown ABI $ABI"; exit 1 ;;
esac
BIN=$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin
OUT=native/speed/build-$ABI
mkdir -p $OUT app/src/main/jniLibs/$ABI
$BIN/clang --target=$TARGET -O2 -fPIC -c native/sonic/sonic.c -o $OUT/sonic.o
$BIN/clang++ --target=$TARGET -O2 -fPIC -std=c++17 -shared -static-libstdc++ \
	-I native/$RB -I native/sonic \
	native/speed/speed.cpp native/$RB/single/RubberBandSingle.cpp $OUT/sonic.o \
	-Wl,-z,max-page-size=16384 -Wl,--gc-sections -llog -o $OUT/libtvfspeed.so
$BIN/llvm-strip -o app/src/main/jniLibs/$ABI/libtvfspeed.so $OUT/libtvfspeed.so
ls -l app/src/main/jniLibs/$ABI/libtvfspeed.so

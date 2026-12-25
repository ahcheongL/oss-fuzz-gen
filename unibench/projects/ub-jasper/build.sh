#!/bin/bash -eu
# The static library, as unibench's recipe configures it (cmake, no shared library,
# build type None so our flags stay). The -Wno flags are unibench's too: the 2017
# sources predate clang's errors on implicit declarations. DWARF 4: the introspector
# build links with ld.gold, which fails on clang's DWARF 5 here (as ub-jhead).
cd $SRC/jasper
CFLAGS="$CFLAGS -fdebug-default-version=4 -Wno-unknown-warning-option -Wno-implicit-function-declaration -Wno-implicit-int -Wno-int-conversion -Wno-incompatible-pointer-types -Wno-error -fcommon"
cmake -S . -B fuzzbuild -DCMAKE_C_COMPILER="$CC" -DCMAKE_C_FLAGS="$CFLAGS" \
  -DJAS_ENABLE_SHARED=OFF -DJAS_ENABLE_DOC=OFF \
  -DALLOW_IN_SOURCE_BUILD=ON -DCMAKE_BUILD_TYPE=None
cmake --build fuzzbuild -j$(nproc) --target libjasper
$CC $CFLAGS -Ifuzzbuild/src/libjasper/include -Isrc/libjasper/include \
  -c jasper_fuzzer.c -o jasper_fuzzer.o
$CXX $CXXFLAGS jasper_fuzzer.o -o $OUT/jasper_fuzzer \
  fuzzbuild/src/libjasper/libjasper.a $LIB_FUZZING_ENGINE -ljpeg -lm

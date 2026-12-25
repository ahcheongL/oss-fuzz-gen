#!/bin/bash -eu
# The static library, as unibench's recipe configures it (upstream defaults, no
# shared library, no python). The -Wno flags are unibench's too.
cd $SRC/libxml2
CFLAGS="$CFLAGS -Wno-unknown-warning-option -Wno-implicit-function-declaration -Wno-implicit-int -Wno-int-conversion -Wno-incompatible-pointer-types -Wno-error -fcommon"
NOCONFIGURE=1 sh autogen.sh
./configure --disable-shared --without-python CC="$CC" CFLAGS="$CFLAGS"
make -j$(nproc) libxml2.la
$CC $CFLAGS -Iinclude -c xmllint_fuzzer.c -o xmllint_fuzzer.o
$CXX $CXXFLAGS xmllint_fuzzer.o -o $OUT/xmllint_fuzzer \
  .libs/libxml2.a $LIB_FUZZING_ENGINE -lz -llzma -lm

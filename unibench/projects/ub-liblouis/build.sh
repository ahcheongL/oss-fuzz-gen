#!/bin/bash -eu
# The static library only, as unibench's recipe configures it. The tables go
# under $OUT (the same /out path when the fuzzer runs), so the compiled-in
# table directory resolves `include`s as the installed lou_checktable does;
# without them, liblouis 3.3.0 can loop on a missing included table.
cd $SRC/liblouis
./autogen.sh
./configure --prefix="$OUT/liblouis" --disable-shared --enable-static
make -j$(nproc) -C gnulib
make -j$(nproc) -C liblouis
make -C tables install
$CC $CFLAGS -Iliblouis -c lou_table_fuzzer.c -o lou_table_fuzzer.o
$CXX $CXXFLAGS lou_table_fuzzer.o -o $OUT/lou_table_fuzzer \
  liblouis/.libs/liblouis.a gnulib/.libs/libgnu.a $LIB_FUZZING_ENGINE

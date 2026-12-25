#!/bin/bash -eu
# In-tree configure and build of libnasm.a, as unibench's recipe (configure over the
# release's configured tree). asm/nasm.c (main) is not in the library: the fuzz target
# includes it, with main renamed. DWARF 4: the introspector build links with ld.gold,
# which fails on clang's DWARF 5 (as ub-jhead, ub-jasper).
cd $SRC/nasm
CFLAGS="$CFLAGS -fdebug-default-version=4"
./configure CC="$CC" CFLAGS="$CFLAGS"
make -j$(nproc) libnasm.a
INC="-DHAVE_CONFIG_H -I. -Iinclude -Ix86 -Iasm -Idisasm -Ioutput"
$CC $CFLAGS $INC -c nasm_fuzzer.c -o nasm_fuzzer.o
$CXX $CXXFLAGS nasm_fuzzer.o -o $OUT/nasm_fuzzer libnasm.a $LIB_FUZZING_ENGINE -lm

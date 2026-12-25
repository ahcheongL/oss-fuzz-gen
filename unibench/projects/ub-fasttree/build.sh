#!/bin/bash -eu
# unibench's recipe (one file, -DNO_SSE -DUSE_DOUBLE), with FastTree.c's main renamed; the
# fuzz target runs it as `FastTree -nt -gtr <input>`. DWARF 4: the introspector build links
# with ld.gold, which fails on clang's DWARF 5 (as ub-jhead, ub-jasper).
cd $SRC/fasttree
CFLAGS="$CFLAGS -fdebug-default-version=4 -DNO_SSE -DUSE_DOUBLE"
# main renamed at compile time: the introspector build's objects are LLVM bitcode (-flto),
# which objcopy cannot edit.
$CC $CFLAGS -Dmain=fasttree_main -c FastTree.c -o FastTree.o
$CC $CFLAGS -c fasttree_fuzzer.c -o fasttree_fuzzer.o
$CXX $CXXFLAGS fasttree_fuzzer.o FastTree.o -o $OUT/fasttree_fuzzer $LIB_FUZZING_ENGINE -lm

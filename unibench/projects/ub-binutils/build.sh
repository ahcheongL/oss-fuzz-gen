#!/bin/bash -eu
# unibench's configure (DAFL's options, out of tree), then only what the fuzz target links:
# libiberty, zlib and intl, plus the configured binutils/ (config.h) and bfd's generated
# headers. The full all-binutils (bfd for every target) took over 18 min per build when
# OSS-Fuzz-gen ran ten builds at once on one 32-core host (L3h-1119); readelf uses no bfd
# code. The target compiles readelf's own sources (readelf.c is included by the target,
# with main renamed). DWARF 4: the introspector build links with ld.gold, which fails on
# clang's DWARF 5 (as ub-jhead, ub-jasper).
cd $SRC/binutils
CFLAGS="$CFLAGS -fdebug-default-version=4 -Wno-error -fcommon"
B=$SRC/binutils/fuzzbuild
mkdir -p $B && cd $B
$SRC/binutils/configure --disable-shared --disable-gdb --disable-libdecnumber \
  --disable-readline --disable-sim --disable-ld --disable-werror --enable-targets=all \
  CC="$CC" CXX="$CXX" CFLAGS="$CFLAGS" CXXFLAGS="$CXXFLAGS"
ASAN_OPTIONS=detect_leaks=0 make -j$(nproc) MAKEINFO=true all-libiberty all-zlib all-intl configure-bfd configure-binutils
ASAN_OPTIONS=detect_leaks=0 make -C bfd MAKEINFO=true bfd.h bfdver.h
S=$SRC/binutils
cd $B/binutils
INC="-DHAVE_CONFIG_H -I. -I$S/binutils -I../bfd -I$S/bfd -I$S/include -I../intl -I$S/intl -I$S/zlib \
  -DLOCALEDIR=\"/usr/local/share/locale\""
for f in version unwind-ia64 dwarf elfcomm; do
  $CC $CFLAGS $INC -c $S/binutils/$f.c -o fz_$f.o
done
$CC $CFLAGS $INC -c $S/binutils/readelf_fuzzer.c -o readelf_fuzzer.o
ZLIB=$(ls $B/zlib/libz.a 2>/dev/null || echo -lz)
$CXX $CXXFLAGS readelf_fuzzer.o fz_version.o fz_unwind-ia64.o fz_dwarf.o fz_elfcomm.o \
  -o $OUT/readelf_fuzzer ../libiberty/libiberty.a $ZLIB $LIB_FUZZING_ENGINE
# Drop the sources readelf never uses: Fuzz Introspector's C frontend counts each
# function's callers over all files (quadratic), which on the whole tree (2537 files)
# does not finish in hours. Each OSS-Fuzz-gen build reruns this script on the image's
# pristine sources, so this only shrinks what the analysis scans.
rm -rf $S/gas $S/gold $S/ld $S/gprof $S/elfcpp $S/opcodes $S/cpu $S/sim
find $S/bfd -name '*.c' -delete

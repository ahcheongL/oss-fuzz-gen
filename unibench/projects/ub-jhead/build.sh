#!/bin/bash -eu
# jhead is a program: build its sources (main renamed) into a library the
# fuzzer links against, as unibench's recipe lists them. DWARF 4: the link
# warns about jhead's mktemp and reads the line table for its location, and
# gold (the introspector's LTO link) cannot read DWARF 5.
cd $SRC/jhead
CFLAGS="$CFLAGS -fdebug-default-version=4"
for f in jhead.c jpgfile.c jpgqguess.c paths.c exif.c iptc.c gpsinfo.c makernote.c; do
  $CC $CFLAGS -std=gnu89 -Dmain=jhead_main -c $f -o ${f%.c}.o
done
ar rcs libjhead.a jhead.o jpgfile.o jpgqguess.o paths.o exif.o iptc.o gpsinfo.o makernote.o
$CC $CFLAGS -std=gnu89 -I. -c jhead_fuzzer.c -o jhead_fuzzer.o
$CXX $CXXFLAGS jhead_fuzzer.o -o $OUT/jhead_fuzzer libjhead.a $LIB_FUZZING_ENGINE -lm

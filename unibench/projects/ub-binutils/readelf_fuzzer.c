/* The project's one fuzz target: what `readelf -w <input>` does (binutils/readelf.c,
 * included here with main renamed): -w's option handling, then process_file. */
#define main readelf_main
#include "readelf.c"      /* first: its config.h must precede the system headers */
#undef main

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  static int ready;
  if (!ready) {
    do_dump++;                    /* parse_args, case 'w' without an argument */
    do_debugging = 1;
    dwarf_select_sections_all();
    ready = 1;
  }
  char path[] = "/tmp/readelf_fuzzer.XXXXXX";
  int fd = mkstemp(path);
  if (fd < 0) return 0;
  FILE *f = fdopen(fd, "wb");
  if (!f) {
    close(fd);
    unlink(path);
    return 0;
  }
  fwrite(data, 1, size, f);
  fclose(f);
  process_file(path);
  unlink(path);
  return 0;
}

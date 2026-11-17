/* The project's one fuzz target: compile a translation table, as
 * `lou_checktable` does. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#include "liblouis.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  char path[] = "/tmp/lou_table_fuzzer.XXXXXX";
  int fd = mkstemp(path);
  if (fd < 0) return 0;
  FILE *f = fdopen(fd, "wb");
  fwrite(data, 1, size, f);
  fclose(f);

  lou_checkTable(path);
  lou_free();
  unlink(path);
  return 0;
}

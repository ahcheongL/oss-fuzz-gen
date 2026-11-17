/* The project's one fuzz target: read a JPEG's metadata, as `jhead -v` does
 * before printing it. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#include "jhead.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  char path[] = "/tmp/jhead_fuzzer.XXXXXX";
  int fd = mkstemp(path);
  if (fd < 0) return 0;
  FILE *f = fdopen(fd, "wb");
  fwrite(data, 1, size, f);
  fclose(f);

  ResetJpgfile();
  if (ReadJpegFile(path, READ_METADATA)) {
    DiscardData();
  }
  unlink(path);
  return 0;
}

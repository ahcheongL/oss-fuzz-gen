/* The project's one fuzz target: what `jasper -f <input> -F <out> -T jp2` does
 * (src/appl/jasper.c): detect the input's format, decode it, encode it as JP2. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#include <jasper/jasper.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  static int ready;
  if (!ready) {
    if (jas_init()) abort();
    ready = 1;
  }
  char path[] = "/tmp/jasper_fuzzer.XXXXXX";
  int fd = mkstemp(path);
  if (fd < 0) return 0;
  FILE *f = fdopen(fd, "wb");
  fwrite(data, 1, size, f);
  fclose(f);

  jas_stream_t *in = jas_stream_fopen(path, "rb");
  if (!in) goto done;
  int infmt = jas_image_getfmt(in);
  if (infmt >= 0) {
    jas_image_t *image = jas_image_decode(in, infmt, 0);
    if (image) {
      jas_stream_t *out = jas_stream_memopen(0, 0);
      if (out) {
        jas_image_encode(image, out, jas_image_strtofmt("jp2"), 0);
        jas_stream_flush(out);
        jas_stream_close(out);
      }
      jas_image_destroy(image);
    }
  }
  jas_stream_close(in);
done:
  unlink(path);
  return 0;
}

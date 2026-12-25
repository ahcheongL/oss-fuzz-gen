/* The project's one fuzz target: what `nasm -f obj <input>` does (asm/nasm.c's main,
 * included here with main renamed). main sets up and tears down its subsystems on each
 * call; the file-scope state it expects to start empty is reset first. Two cleanups that
 * main runs only "to avoid confusing people who are trying to debug real memory leaks"
 * (stdscan.c) free their buffers without resetting the pointers, so a second call would
 * use the freed buffers; so does src_free (srcfile.c: the current location keeps
 * pointing into the freed file-name table). They are skipped (leaks are not checked, as
 * unibench runs nasm with detect_leaks=0). The input's path is the same on every call,
 * so the file-name table does not grow. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#define main nasm_main
#define stdscan_cleanup nasm_fuzzer_skip_stdscan_cleanup
#define eval_cleanup nasm_fuzzer_skip_eval_cleanup
#define src_free nasm_fuzzer_skip_src_free
#include "asm/nasm.c"
#undef main
#undef stdscan_cleanup
#undef eval_cleanup
#undef src_free

void nasm_fuzzer_skip_stdscan_cleanup(void) { stdscan_reset(); }
void nasm_fuzzer_skip_eval_cleanup(void) {}
void nasm_fuzzer_skip_src_free(void) {}

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  static char in[64], out[64];
  if (!in[0]) {
    snprintf(in, sizeof in, "/tmp/nasm_fuzzer.%d.asm", (int)getpid());
    snprintf(out, sizeof out, "/tmp/nasm_fuzzer.%d.obj", (int)getpid());
  }
  FILE *f = fopen(in, "wb");
  if (!f) return 0;
  fwrite(data, 1, size, f);
  fclose(f);

  inname = outname = listname = errname = NULL;
  depend_file = depend_target = NULL;
  depend_list = NULL;
  ofmt = &OF_DEFAULT;
  ofmt_alias = NULL;
  dfmt = NULL;
  ofile = NULL;
  using_debug_info = false;
  debug_format = NULL;
  keep_all = false;
  ppopt = 0;

  char *argv[] = {"nasm", "-f", "obj", in, "-o", out, NULL};
  nasm_main(6, argv);
  unlink(in);
  unlink(out);
  return 0;
}

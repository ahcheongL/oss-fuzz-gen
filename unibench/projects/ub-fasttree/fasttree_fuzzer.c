/* The project's one fuzz target: what `FastTree -nt -gtr <input>` does (FastTree.c's main,
 * renamed fasttree_main at build time). The input is written to a file, as the program
 * reads its alignment from a path. */
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>

int fasttree_main(int argc, char **argv);

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  static char in[64];
  if (!in[0]) snprintf(in, sizeof in, "/tmp/fasttree_fuzzer.%d.aln", (int)getpid());
  FILE *f = fopen(in, "wb");
  if (!f) return 0;
  fwrite(data, 1, size, f);
  fclose(f);
  char *argv[] = {"FastTree", "-nt", "-gtr", in, NULL};
  fasttree_main(4, argv);
  unlink(in);
  return 0;
}

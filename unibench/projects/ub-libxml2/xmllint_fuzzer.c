/* The project's one fuzz target: what `xmllint --recover --postvalid <input>`
 * does (xmllint.c, parseAndPrintFile): read the file with xmllint's options
 * (its defaults, XML_PARSE_RECOVER, XML_PARSE_DTDLOAD), save the document (to
 * memory instead of stdout), then validate it. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#include <libxml/parser.h>
#include <libxml/valid.h>
#include <libxml/xmlsave.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  static int ready;
  if (!ready) {
    xmlInitParser();
    xmlLineNumbersDefault(1);
    ready = 1;
  }
  char path[] = "/tmp/xmllint_fuzzer.XXXXXX";
  int fd = mkstemp(path);
  if (fd < 0) return 0;
  FILE *f = fdopen(fd, "wb");
  fwrite(data, 1, size, f);
  fclose(f);

  int options = XML_PARSE_COMPACT | XML_PARSE_BIG_LINES | XML_PARSE_RECOVER |
                XML_PARSE_DTDLOAD;
  xmlDocPtr doc = xmlReadFile(path, NULL, options);
  if (doc) {
    xmlBufferPtr buf = xmlBufferCreate();
    xmlSaveCtxtPtr save = xmlSaveToBuffer(buf, NULL, 0);
    if (save) {
      xmlSaveDoc(save, doc);
      xmlSaveClose(save);
    }
    xmlBufferFree(buf);
    xmlValidCtxtPtr cvp = xmlNewValidCtxt();
    if (cvp) {
      cvp->userData = (void *)stderr;
      cvp->error = (xmlValidityErrorFunc)fprintf;
      cvp->warning = (xmlValidityWarningFunc)fprintf;
      xmlValidateDocument(cvp, doc);
      xmlFreeValidCtxt(cvp);
    }
    xmlFreeDoc(doc);
  }
  unlink(path);
  return 0;
}

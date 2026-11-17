# jhead 3.04, the release unibench builds (benchmark/jhead/jhead/program.json).
FROM gcr.io/oss-fuzz-base/base-builder
RUN curl -fsSL -o /tmp/jhead.tar.gz \
      http://deb.debian.org/debian/pool/main/j/jhead/jhead_3.04.orig.tar.gz && \
    echo "ef89bbcf4f6c25ed88088cf242a47a6aedfff4f08cc7dc205bf3e2c0f10a03c9  /tmp/jhead.tar.gz" | sha256sum -c && \
    mkdir $SRC/jhead && tar xzf /tmp/jhead.tar.gz -C $SRC/jhead --strip-components=1 && \
    rm /tmp/jhead.tar.gz
COPY build.sh $SRC/
COPY jhead_fuzzer.c $SRC/jhead/
WORKDIR $SRC/jhead

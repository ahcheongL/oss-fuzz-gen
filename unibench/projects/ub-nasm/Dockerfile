# NASM 2.16.02, the release unibench builds (benchmark/nasm/nasm/program.json), from the
# release tarball (sha256-checked). The tarball ships a configured tree; unibench builds in it.
FROM gcr.io/oss-fuzz-base/base-builder
# archive/security.ubuntu.com unreachable from the lab network (2026-11-19): the kr mirror.
RUN sed -i -e 's|http://archive.ubuntu.com|http://kr.archive.ubuntu.com|' -e 's|http://security.ubuntu.com|http://kr.archive.ubuntu.com|' /etc/apt/sources.list && \
    apt-get update && apt-get install -y make perl xz-utils
RUN curl -fsSL -o /tmp/nasm.tar.xz \
      https://www.nasm.us/pub/nasm/releasebuilds/2.16.02/nasm-2.16.02.tar.xz && \
    echo "1e1b942ea88f22edae89659e15be26fa027eae0747f51413540f52d4eac4790d  /tmp/nasm.tar.xz" | sha256sum -c && \
    mkdir $SRC/nasm && tar xJf /tmp/nasm.tar.xz -C $SRC/nasm --strip-components=1 && \
    rm /tmp/nasm.tar.xz
COPY build.sh $SRC/
COPY nasm_fuzzer.c $SRC/nasm/
WORKDIR $SRC/nasm

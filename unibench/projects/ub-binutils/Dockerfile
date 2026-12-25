# GNU binutils 2.28, the release unibench builds (benchmark/binutils/readelf/program.json),
# from the GNU release tarball (sha256-checked).
FROM gcr.io/oss-fuzz-base/base-builder
# archive/security.ubuntu.com unreachable from the lab network (2026-11-19): the kr mirror.
RUN sed -i -e 's|http://archive.ubuntu.com|http://kr.archive.ubuntu.com|' -e 's|http://security.ubuntu.com|http://kr.archive.ubuntu.com|' /etc/apt/sources.list && \
    apt-get update && apt-get install -y make bison flex texinfo
RUN curl -fsSL -o /tmp/binutils.tar.gz \
      https://ftpmirror.gnu.org/gnu/binutils/binutils-2.28.tar.gz && \
    echo "cd717966fc761d840d451dbd58d44e1e5b92949d2073d75b73fccb476d772fcf  /tmp/binutils.tar.gz" | sha256sum -c && \
    mkdir $SRC/binutils && tar xzf /tmp/binutils.tar.gz -C $SRC/binutils --strip-components=1 && \
    rm /tmp/binutils.tar.gz
COPY build.sh $SRC/
COPY readelf_fuzzer.c $SRC/binutils/binutils/
WORKDIR $SRC/binutils

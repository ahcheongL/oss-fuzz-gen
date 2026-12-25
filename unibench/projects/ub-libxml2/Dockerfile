# libxml2 2.9.4, the release unibench builds (benchmark/libxml2/xmllint). zlib and lzma
# as on unibench's build host (its Makefile: WITH_ZLIB, WITH_LZMA).
FROM gcr.io/oss-fuzz-base/base-builder
# archive/security.ubuntu.com unreachable from the lab network (2026-11-19): the kr mirror.
RUN sed -i -e 's|http://archive.ubuntu.com|http://kr.archive.ubuntu.com|' -e 's|http://security.ubuntu.com|http://kr.archive.ubuntu.com|' /etc/apt/sources.list && \
    apt-get update && apt-get install -y make autoconf automake libtool pkg-config zlib1g-dev liblzma-dev
RUN git clone --depth 1 --branch v2.9.4 https://github.com/GNOME/libxml2 && \
    test "$(git -C libxml2 rev-parse HEAD)" = bdec2183f34b37ee89ae1d330c6ad2bb4d76605f
COPY build.sh $SRC/
COPY xmllint_fuzzer.c $SRC/libxml2/
WORKDIR $SRC/libxml2

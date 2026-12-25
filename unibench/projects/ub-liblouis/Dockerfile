# liblouis 3.3.0, the release unibench builds (benchmark/liblouis/lou_checktable).
FROM gcr.io/oss-fuzz-base/base-builder
# archive/security.ubuntu.com unreachable from the lab network (2026-11-19): the kr mirror.
RUN sed -i -e 's|http://archive.ubuntu.com|http://kr.archive.ubuntu.com|' -e 's|http://security.ubuntu.com|http://kr.archive.ubuntu.com|' /etc/apt/sources.list && \
    apt-get update && apt-get install -y make autoconf automake libtool pkg-config
RUN git clone --depth 1 --branch v3.3.0 https://github.com/liblouis/liblouis && \
    test "$(git -C liblouis rev-parse HEAD)" = 04852b620593370e06fae63dd53c8b0a10c535e0
COPY build.sh $SRC/
COPY lou_table_fuzzer.c $SRC/liblouis/
WORKDIR $SRC/liblouis

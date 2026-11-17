# liblouis 3.3.0, the release unibench builds (benchmark/liblouis/lou_checktable).
FROM gcr.io/oss-fuzz-base/base-builder
RUN apt-get update && apt-get install -y make autoconf automake libtool pkg-config
RUN git clone --depth 1 --branch v3.3.0 https://github.com/liblouis/liblouis && \
    test "$(git -C liblouis rev-parse HEAD)" = 04852b620593370e06fae63dd53c8b0a10c535e0
COPY build.sh $SRC/
COPY lou_table_fuzzer.c $SRC/liblouis/
WORKDIR $SRC/liblouis

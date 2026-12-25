# jasper 2.0.12, the release unibench builds (benchmark/jasper/jasper). libjpeg as on
# unibench's build host (its CMakeCache: JAS_ENABLE_LIBJPEG, libjpeg found), so the JPG
# codec is in.
FROM gcr.io/oss-fuzz-base/base-builder
# archive/security.ubuntu.com unreachable from the lab network (2026-11-19): the kr mirror.
RUN sed -i -e 's|http://archive.ubuntu.com|http://kr.archive.ubuntu.com|' -e 's|http://security.ubuntu.com|http://kr.archive.ubuntu.com|' /etc/apt/sources.list && \
    apt-get update && apt-get install -y cmake libjpeg-dev
RUN git clone --depth 1 --branch version-2.0.12 https://github.com/jasper-software/jasper && \
    test "$(git -C jasper rev-parse HEAD)" = 7692d6d1a0bfbd9a1d3f905337e3457cec39bced
COPY build.sh $SRC/
COPY jasper_fuzzer.c $SRC/jasper/
WORKDIR $SRC/jasper

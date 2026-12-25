# FastTree at the commit unibench builds (slow/fasttree/FastTree/program.json).
FROM gcr.io/oss-fuzz-base/base-builder
RUN git clone -q https://github.com/morgannprice/fasttree.git $SRC/fasttree && \
    git -C $SRC/fasttree checkout -q a780aa4f6a18791ea76c04afaf37aafe43e51d59
COPY build.sh $SRC/
COPY fasttree_fuzzer.c $SRC/fasttree/
WORKDIR $SRC/fasttree

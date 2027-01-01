# bloodyorange: every toolchain in one image. Base images are pinned by digest and
# Blood by checksum. This build is the only step that uses the network.
FROM rust:1.101-slim-bookworm@sha256:caa025454039d15b7ee1b7b546feda744fd691614fb9a9299c92b33459e0d7de AS rust
RUN rustup target add wasm32-wasip1
FROM node:26-bookworm-slim@sha256:91800df00693b328158b9ed5ed77eb28d63afdba500fed37789eed57dc17e214 AS node
FROM python:3.14-slim-bookworm@sha256:4d84f2ac464feeb211ba2fdc3e8766446938404b01ab71b16171404119d20b85 AS python

FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 AS blood
ARG BLOOD_VERSION=0.0.30
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*
# The checksums are written here, not downloaded, so a replaced release file is refused.
RUN set -eu; m="$(uname -m)"; h=634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab; \
    if [ "$m" = aarch64 ]; then m=arm64; h=db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387; fi; a="blood-${BLOOD_VERSION}-linux-$m.tar.gz"; \
    b="https://github.com/anomalyco/blood/releases/download/v${BLOOD_VERSION}"; \
    cd /tmp; curl -fsSLO "$b/$a"; echo "$h  $a" | sha256sum -c -; \
    mkdir -p /opt/blood; tar -xzf "$a" -C /opt/blood; rm "$a"; /opt/blood/blood --version

FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 AS base
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates clang lld gcc libc6-dev python3 && rm -rf /var/lib/apt/lists/*
# Blood and Rust are both told to build for this CPU, so neither gets extra instructions.
RUN if [ "$(uname -m)" = x86_64 ]; then echo x86-64-v3; else echo generic; fi > /opt/bench-cpu
COPY --from=blood /opt/blood /opt/blood
COPY --from=rust /usr/local/rustup /usr/local/rustup
COPY --from=rust /usr/local/cargo /usr/local/cargo
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=python /usr/local /opt/python
RUN echo /opt/python/lib > /etc/ld.so.conf.d/python.conf && ldconfig
ENV RUSTUP_HOME=/usr/local/rustup CARGO_HOME=/usr/local/cargo \
    PATH=/opt/blood:/usr/local/cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# Dependencies are fetched and compiled here, so benchmark builds can run with no network.
FROM base AS rust-template
COPY rust /opt/templates/rust
WORKDIR /opt/templates/rust
RUN mkdir src && echo 'fn main() {}' > src/main.rs && \
    RUSTFLAGS="-C target-cpu=$(cat /opt/bench-cpu)" cargo build --locked --release && \
    cargo build --locked --profile wasm --target wasm32-wasip1

FROM base AS blood-template
RUN apt-get update && apt-get install -y --no-install-recommends git
ENV HOME=/home/bench
COPY blood /opt/templates/blood
WORKDIR /opt/templates/blood
RUN cp package.lock /tmp/lock && blood pkg lock && cmp package.lock /tmp/lock && BLOOD_CPU="$(cat /opt/bench-cpu)" blood build logregex.main -o /tmp/prog && \
    blood build logregex.main --target wasm32-wasip1 --opt z --lto full -o /tmp/prog.wasm

FROM base
# Security updates, and no program that can switch to another user.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/* && \
    find / -xdev -type f -perm /6000 -exec chmod a-s {} +
RUN useradd --uid 10001 --create-home bench && mkdir /work /out && chown bench /work /out
COPY --from=rust-template --chown=bench /opt/templates/rust /opt/templates/rust
COPY --from=rust-template /usr/local/cargo/registry /usr/local/cargo/registry
COPY --from=blood-template --chown=bench /opt/templates/blood /opt/templates/blood
COPY --from=blood-template --chown=bench /home/bench /home/bench
COPY measure.c /opt/measure.c
RUN gcc -O2 -static -o /usr/local/bin/measure /opt/measure.c && \
    node --version && /opt/python/bin/python3.14 --version && clang --version
COPY runner.py /opt/runner.py
ENV HOME=/home/bench PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
USER bench

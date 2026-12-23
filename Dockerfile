# The toolchain the graders call. ./container mounts this checkout read-only at /app,
# so pulling new lessons needs no rebuild.
FROM ubuntu:26.04
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      python3 tzdata gcc libc6-dev bubblewrap util-linux \
      iverilog \
      verilator g++ make perl binutils-riscv64-unknown-elf poppler-utils \
 && rm -rf /var/lib/apt/lists/*
# The server listens on every interface inside the container. ./container
# publishes the port on the host's loopback address only.
ENV PYTHONDONTWRITEBYTECODE=1 MASTERY_HOME=/profile MASTERY_BIND=0.0.0.0 HOME=/tmp
WORKDIR /app
CMD ["./mastery", "serve"]

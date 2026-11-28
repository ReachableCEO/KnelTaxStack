FROM mcr.microsoft.com/devcontainers/base:ubuntu-22.04
# OTS build image: compiles the vendored OpenTaxSolver C source.
# Mount: TaxSoftware at /src (read-only), ots/build at /out (writable).
# The source tree is copied to /work first because make writes objects in-tree.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
 && rm -rf /var/lib/apt/lists/*
CMD ["/bin/bash", "-c", "set -e; mkdir -p /work && cp -r /src/OpenTaxSolver2024_22.07_mswin /work/ && cd /work/OpenTaxSolver2024_22.07_mswin/src && make -j$(nproc) && mkdir -p /out && cp -v ../bin/taxsolve_US_1040_2024 ../bin/taxsolve_US_1040_Sched_C_2024 ../bin/taxsolve_US_1040_Sched_SE_2024 /out/"]

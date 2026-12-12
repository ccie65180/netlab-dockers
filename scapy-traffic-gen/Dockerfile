FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-scapy \
    python3-ipython \
    tcpdump \
    tshark \
    iproute2 \
    iputils-ping \
    ethtool \
    net-tools \
    vim-tiny \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/scapy-lab
COPY scripts/ /opt/scapy-lab/scripts/
RUN chmod +x /opt/scapy-lab/scripts/*.py

CMD ["/bin/bash"]

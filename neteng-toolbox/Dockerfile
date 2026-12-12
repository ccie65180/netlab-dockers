FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

# Install core network diagnostics, packet tools, SSH, and Python environment
RUN apt-get update && apt-get install -y \
    iproute2 \
    iputils-ping \
    traceroute \
    mtr-tiny \
    tcpdump \
    tshark \
    iperf3 \
    nmap \
    netcat-openbsd \
    socat \
    dnsutils \
    curl \
    wget \
    snmp \
    openssh-server \
    openssh-client \
    sshpass \
    git \
    vim \
    jq \
    python3 \
    python3-pip \
    python3-venv \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install Python network automation & packet crafting libraries
RUN pip3 install --no-cache-dir --break-system-packages \
    scapy \
    netmiko \
    napalm \
    nornir \
    nornir-netmiko \
    nornir-utils \
    ansible \
    paramiko \
    requests \
    pyyaml

# Configure SSH root login (password: eve) and enable IP forwarding
RUN mkdir -p /run/sshd /etc/ssh/sshd_config.d /root/workspace && \
    echo 'root:eve' | chpasswd && \
    printf "PermitRootLogin yes\nPasswordAuthentication yes\n" > /etc/ssh/sshd_config.d/99-eve-root.conf

# Startup script executed by EVE-NG config_docker.py
RUN printf '#!/bin/bash\nsysctl -w net.ipv4.ip_forward=1 net.ipv6.conf.all.forwarding=1 >/dev/null 2>&1 || true\nmkdir -p /run/sshd && service ssh start\n' > /startup.sh && \
    chmod +x /startup.sh

CMD ["/bin/bash", "-c", "/startup.sh && exec tail -f /dev/null"]

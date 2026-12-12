FROM eveng/eve-ostinato-noble:latest

ENV DEBIAN_FRONTEND=noninteractive

# Install FRR, OpenSSH, and essential network troubleshooting tools
RUN apt-get update && apt-get install -y \
    frr \
    frr-pythontools \
    openssh-server \
    iputils-ping \
    traceroute \
    tcpdump \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Enable all major routing daemons
RUN sed -i 's/bgpd=no/bgpd=yes/' /etc/frr/daemons && \
    sed -i 's/ospfd=no/ospfd=yes/' /etc/frr/daemons && \
    sed -i 's/ospf6d=no/ospf6d=yes/' /etc/frr/daemons && \
    sed -i 's/isisd=no/isisd=yes/' /etc/frr/daemons && \
    sed -i 's/ripd=no/ripd=yes/' /etc/frr/daemons && \
    sed -i 's/ldpd=no/ldpd=yes/' /etc/frr/daemons && \
    sed -i 's/bfdd=no/bfdd=yes/' /etc/frr/daemons

# Initialize blank FRR config files and configure /home/frr for vtysh history
RUN mkdir -p /etc/frr /home/frr && \
    : > /etc/frr/frr.conf && \
    : > /etc/frr/vtysh.conf && \
    chown -R frr:frr /etc/frr /home/frr && \
    chmod 640 /etc/frr/frr.conf /etc/frr/vtysh.conf && \
    chmod 750 /home/frr

# Configure SSH:
# - 'frr' user (password: frr) lands directly in /usr/bin/vtysh
# - 'root' user (password: eve) lands in /bin/bash
RUN mkdir -p /run/sshd /etc/ssh/sshd_config.d && \
    usermod -d /home/frr -s /usr/bin/vtysh -aG frrvty frr && \
    echo 'frr:frr' | chpasswd && \
    echo 'root:eve' | chpasswd && \
    printf "PermitRootLogin yes\nPasswordAuthentication yes\n" > /etc/ssh/sshd_config.d/99-eve-root.conf

# Start IP forwarding, FRR, and SSH automatically on container boot
RUN mkdir -p /etc/my_init.d && \
    printf '#!/bin/sh\nsysctl -w net.ipv4.ip_forward=1 net.ipv6.conf.all.forwarding=1 >/dev/null 2>&1 || true\nservice frr start\nmkdir -p /run/sshd && service ssh start\n' > /etc/my_init.d/01_frr.sh && \
    chmod +x /etc/my_init.d/01_frr.sh && \
    if [ -f /startapp.sh ]; then sed -i '2i service frr start && service ssh start' /startapp.sh; fi

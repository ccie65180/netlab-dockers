FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    python3 \
    iproute2 \
    iputils-ping \
    tcpdump \
    ethtool \
    curl \
    net-tools \
    vim-tiny \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY wan-chaos.py /usr/local/bin/wan-chaos
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /usr/local/bin/wan-chaos /entrypoint.sh

EXPOSE 8080/tcp

CMD ["/entrypoint.sh"]

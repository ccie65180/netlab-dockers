FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    python3 \
    python3-requests \
    isc-dhcp-client \
    iproute2 \
    iputils-ping \
    curl \
    net-tools \
    vim-tiny \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY canvas_sync.py /usr/local/bin/canvas_sync.py
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /usr/local/bin/canvas_sync.py /entrypoint.sh

EXPOSE 8080/tcp

CMD ["/entrypoint.sh"]

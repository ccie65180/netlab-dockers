FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    freeradius \
    freeradius-utils \
    tacacs+ \
    iproute2 \
    iputils-ping \
    tcpdump \
    net-tools \
    vim-tiny \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY configs/tac_plus.conf /etc/tacacs+/tac_plus.conf
COPY configs/radius_clients.conf /etc/freeradius/3.0/clients.conf
COPY configs/radius_users /etc/freeradius/3.0/mods-config/files/authorize
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 49/tcp 1812/udp 1813/udp

CMD ["/entrypoint.sh"]

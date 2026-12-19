---
date: "2026-07-30 15:00"
title: "Networking Essentials: DNS, TLS & Load Balancers"
description: "The networking SREs and platform engineers need to debug production today: how a URL reaches an endpoint, DNS, TLS, load balancers, and SSH tunnels."
---

# Essentials

The API is returning 502s. Is it the load balancer, DNS (the Domain Name System), or the app itself? Essentials covers the networking underneath that question: the specific mechanics you need when something between the client and your service is broken. The five topics below follow a request from the client inward:

<div class="grid cards two-col" markdown>

-   :material-web: **[HTTP](http/from_url_to_endpoint.md)**

    ---

    **[How an API Endpoint Gets Exposed](http/from_url_to_endpoint.md)**: following a URL through DNS, ports, and the listening server to see where your API actually lives.

-   :material-lock: **[TLS](tls/tls_basics.md)**

    ---

    **[TLS Handshake Explained](tls/tls_basics.md)** and **[TLS Termination & mTLS for APIs](tls/https_for_apis.md)**: Transport Layer Security certificates, the chain of trust, and where the encrypted connection actually stops.

-   :material-dns: **[DNS](dns/how_dns_works.md)**

    ---

    **[DNS Explained](dns/how_dns_works.md)**: resolvers, records, and time-to-live (TTL) values. Records don't "propagate" to the world; caches expire on their own schedule.

-   :material-scale-balance: **[Load Balancers](load_balancers/load_balancer_basics.md)**

    ---

    **[Load Balancer Explained](load_balancers/load_balancer_basics.md)**: how traffic gets distributed across servers, health checks, and what a balancer can see at layer 4 versus layer 7.

-   :material-transit-connection-variant: **[Tunneling](tunneling/ssh_tunnels.md)**

    ---

    **[SSH Tunnels Explained](tunneling/ssh_tunnels.md)**: local and remote port forwarding, dynamic SOCKS proxying, and `ProxyJump`: four Secure Shell (SSH) features built on one idea.

</div>

---

Start with **[How an API Endpoint Gets Exposed](http/from_url_to_endpoint.md)**: the request/response path every other article in this tier plugs into.

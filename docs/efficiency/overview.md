---
date: "2026-07-30 15:00"
title: "Networking Efficiency: CORS, API Gateways & ACME"
description: "Design the layer in front of your services: why browsers block cross-origin calls, what a reverse proxy or API gateway does, and how ACME automates TLS."
---

# Efficiency

Essentials gets a production incident diagnosed. Efficiency is for designing the system so the incident doesn't happen: the front door your API sits behind, the browser rule behind most "works in curl, fails in the app" reports, and certificate renewal that runs without anyone remembering it. Three topics cover it:

<div class="grid cards two-col" markdown>

-   :material-web: **[HTTP](http/cors_explained.md)**

    ---

    **[What Is CORS?](http/cors_explained.md)**: why the browser blocks cross-origin reads, how the server grants permission, and what Cross-Origin Resource Sharing doesn't protect against.

-   :material-router-network: **[API Gateways](api_gateways/reverse_proxies_and_gateways.md)**

    ---

    **[Reverse Proxy vs API Gateway](api_gateways/reverse_proxies_and_gateways.md)**: how production APIs handle TLS, routing, authentication, and rate limiting before traffic reaches your code.

-   :material-lock-check: **[TLS](tls/certificate_management.md)**

    ---

    **[ACME Protocol Explained](tls/certificate_management.md)**: how HTTP-01 and DNS-01 challenges prove domain control, and how to renew as certificate lifetimes shrink.

</div>

---

Start with **[Reverse Proxy vs API Gateway](api_gateways/reverse_proxies_and_gateways.md)**: the front door the other two articles plug into.

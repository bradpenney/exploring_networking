---
date: "2026-06-21 12:00"
title: "Reverse Proxy vs API Gateway: What's the Difference"
description: "Production APIs sit behind a front door. Learn how reverse proxies and API gateways handle TLS, routing, auth, and rate limiting before traffic hits you."
---

# Reverse Proxies and API Gateways, Demystified

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a pathway:</span> [How APIs Actually Work](https://bradpenney.io/pathways/how-apis-work){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-web: __How APIs Actually Work__ — step 9 of 11

        ---

        ← [HTTPS for APIs: Where the Connection Gets Secured](https://networking.bradpenney.io/essentials/tls/https_for_apis/) · **you are here** · [CORS Explained: The Front-End/Back-End Border](https://networking.bradpenney.io/efficiency/http/cors_explained/) →

        [Start the pathway →](https://bradpenney.io/pathways/how-apis-work)

    </div>
<!-- PATHWAY_ROADMAP:END -->

[Exposing an endpoint](../../essentials/http/from_url_to_endpoint.md) and [securing it with HTTPS](../../essentials/tls/https_for_apis.md) are the first two pieces. But in production, clients almost never connect to an application directly. A piece of infrastructure stands in front of it: the thing that actually owns the public address, terminates TLS (Transport Layer Security), and decides which requests even reach the code behind it. When someone says "the endpoint is behind the gateway," *this* is what they mean, and without it the picture of how an application programming interface (API) is exposed and secured has a hole in the middle.

This article walks that front door in order: what a reverse proxy does, where an API gateway goes further, what a production configuration looks like, and where authentication and authorization belong.

## The Core Idea: A Front Door for Your Services

A **reverse proxy** is a server that sits between clients and your backend services. Clients talk to *it*; it talks to your services on their behalf and relays the responses back. From the client's perspective, the proxy *is* the API; the real servers are invisible.

<figure markdown>
![A reverse proxy or gateway as the front door. Clients connect only to it, the only public endpoint. It routes by path into a private network with no public address: /orders to the Orders service, /users to the Users service and /billing to the Billing service.](../../images/reverse_proxies_and_gateways/front_door.svg){ width="900" }
<figcaption>Clients see one address; the services behind it stay private.</figcaption>
</figure>

This flips the exposure model from the [direct-binding picture](../../essentials/http/from_url_to_endpoint.md): your services bind to a *private* address, unreachable from the internet, and only the proxy is bound to the public port. The proxy becomes your single, defensible front door, which is exactly why production systems are built this way.

!!! tip "Forward proxy vs reverse proxy"

    A *forward* proxy sits in front of **clients** and hides them from servers (corporate web filters, virtual private networks (VPNs)). A *reverse* proxy sits in front of **servers** and hides them from clients. Same idea, opposite direction, and APIs are about reverse proxies.

## What the Front Door Does For You

Putting a proxy in front lets you handle cross-cutting concerns *once*, at the edge, instead of reimplementing them in every service.

<div class="grid cards" markdown>

-   :material-lock: __TLS Termination__

    ---

    **Why it matters:** one certificate at the edge instead of one per service.

    The proxy [terminates TLS](../../essentials/tls/https_for_apis.md), so backends don't each manage certs. The most common reason a front door exists.

-   :material-sign-direction: __Routing__

    ---

    **Why it matters:** many services behind one address.

    `/orders` goes to the orders service, `/users` to users: path- or host-based rules map one public endpoint onto many private ones.

-   :material-scale-balance: __Load Balancing__

    ---

    **Why it matters:** spread traffic, survive a dead instance.

    The proxy distributes requests across healthy backends and stops sending to ones that fail health checks.

-   :material-shield-account: __Auth & Rate Limiting__

    ---

    **Why it matters:** reject bad traffic before it costs you.

    Validate tokens and limit request rates at the edge so invalid or abusive requests never reach your code.

</div>

## Reverse Proxy vs API Gateway: Where's the Line?

These terms overlap, and people use them loosely. The useful distinction is *how much application-awareness* the front door has.

| | Reverse Proxy | API Gateway |
| :--- | :--- | :--- |
| **Primary job** | Relay and balance traffic | Manage APIs as products |
| **Operates on** | Connections, hosts, paths | Requests, routes, identities, quotas |
| **Typical features** | TLS, routing, load balancing, caching, rate limits per client address or route | All that **plus** token and key authentication, quotas per consumer, request/response transformation, usage analytics |
| **Examples** | Traefik, HAProxy, Envoy, NGINX | Kong, Traefik Hub, AWS API Gateway, Apigee, Envoy + control plane |

The short version: **an API gateway is a reverse proxy that understands your API's consumers**. A plain reverse proxy moves requests to the right backend, and can already rate-limit by client address or route (Traefik's `RateLimit` middleware, HAProxy stick tables). A gateway additionally knows who each *consumer* is (an API key, a token's subject), so it can enforce a quota per customer rather than per IP address. Many tools (Envoy and Traefik especially) can be either, depending on configuration.

Reach for a gateway when you need to centralize *consumer-level policy* (authentication, per-consumer quotas, key management) rather than bake it into every service.

## A Minimal Reverse Proxy Config

Concretely, here's [Traefik](https://traefik.io/) (v3) terminating TLS with an automatically issued certificate, routing two paths to two private backends, and speaking mutual TLS (mTLS) to each of them. Traefik splits its config in two: a small *static* part defines the entrypoints (ports) and the certificate resolver, and a *dynamic* part defines the routing. This is the dynamic half:

```yaml title="Traefik v3 (file provider): a routing, TLS-terminating front door" linenums="1"
http:
  routers:
    orders:
      rule: "Host(`api.example.com`) && PathPrefix(`/orders`)"   # (1)!
      entryPoints: [websecure]                                   # (2)!
      service: orders
      tls:
        certResolver: letsencrypt                                # (3)!
    users:
      rule: "Host(`api.example.com`) && PathPrefix(`/users`)"
      entryPoints: [websecure]
      service: users
      tls:
        certResolver: letsencrypt

  services:
    orders:
      loadBalancer:
        serversTransport: internal-mtls                          # (4)!
        servers:
          - url: "https://orders.internal:8443"                  # (5)!
    users:
      loadBalancer:
        serversTransport: internal-mtls
        servers:
          - url: "https://users.internal:8443"

  serversTransports:
    internal-mtls:
      rootCAs:
        - /etc/traefik/certs/internal-ca.crt                     # (6)!
      certificates:
        - certFile: /etc/traefik/certs/traefik-client.crt
          keyFile: /etc/traefik/certs/traefik-client.key
```

1. Host- and path-based routing: a request for `api.example.com/orders` matches this router.
2. `websecure` is the port-443 entrypoint, declared once in Traefik's static config: the proxy, not the app, binds the public port and speaks TLS.
3. TLS terminates here, at the front door, with a certificate from the `letsencrypt` resolver (an ACME resolver declared in the static config), which Traefik issues and renews on its own. Never leave a router at `tls: {}` with no certificate behind it: Traefik then falls back to a self-signed default certificate, which every client rightly rejects.
4. The backend hop uses a *servers transport*: the TLS settings Traefik uses when it connects onward. Without one, Traefik's default transport applies.
5. Forwarded to a **private** name and port the internet can't reach, over `https`, so the hop behind the edge is encrypted too.
6. `rootCAs` is the internal certificate authority (CA) Traefik verifies each backend against; `certificates` is the client certificate Traefik presents, so each backend can verify Traefik in turn. Together they make the backend hop mTLS, the standard [behind the edge](../../essentials/tls/https_for_apis.md#the-backend-hop-mtls-is-the-standard). In a cluster, a service mesh often provides this instead.

A gateway layers policy on top of this (authentication, quotas, request/response transformation), added as **middlewares** chained onto a router, but the routing skeleton is the same.

!!! danger "Trusting forwarded headers"

    The proxy sets `X-Forwarded-For` and `X-Forwarded-Proto` so the backend can see the *original* client and scheme. Any such header arriving from an untrusted client must be stripped, not appended to; otherwise a caller can forge `X-Forwarded-For` and spoof their source IP, defeating IP allow-lists, rate limits, and audit logs. Traefik removes incoming `X-Forwarded-*` headers unless the sender is listed in the entrypoint's `forwardedHeaders.trustedIPs`; keep that list to your own upstream proxies, and never set `insecure: true`. On the backend, trust these headers only from the proxy's address.

## Where Authentication and Authorization Land

This is the part that ties back to the security model and trips people up. A gateway can **authenticate**: validate a token's signature and reject `401`s before they ever touch your services. That's a genuine win: invalid traffic dies at the edge.

But a gateway generally **cannot authorize** your business rules, because it doesn't know them. The gateway can answer "is this a valid token for user 42?" Only your service knows whether user 42 owns order 88. So the durable pattern is:

- **Authentication** at the gateway (centralized, consistent).
- **Authorization** in the service (it owns the data and the rules).

One useful refinement: *coarse* authorization can live at the edge too. "Is the caller in an allowed group?" is a membership check a proxy can make; it's *business-rule* authorization ("does user 42 own order 88?") that it can't. A sidecar auth proxy like [forevd](https://github.com/firestoned/forevd) sits exactly here: it externalizes authentication (mTLS or OpenID Connect (OIDC)) *and* coarse authorization (Lightweight Directory Access Protocol (LDAP) group or user allow-lists) out of your application code, leaving the fine-grained, data-dependent checks to the service. It's one of several tools (alongside full gateways and service meshes) in this space.

!!! info "Disclosure"
    I contribute to forevd and I recommend it — I have no financial stake in it, so the recommendation isn't a paid placement, just a genuine one.

Assuming the gateway did *both* is a classic way over-permissive APIs ship. The full reasoning lives in the CS-side [authentication vs authorization](https://cs.bradpenney.io/efficiency/web/authentication_vs_authorization/) article; the networking takeaway is simply: **the front door checks identity; the service checks permission.**

## Why This Matters for Platform Work

The front door concentrates configuration, exposure, and error reporting in one place:

- **It's where most production API config actually lives.** Routing, TLS, rate limits, and the public DNS record point at the gateway. When an endpoint misbehaves, the gateway is the first place to look — often before the application.
- **It shrinks your attack surface to one defensible door.** Backends bind privately; only the gateway is exposed. You harden, monitor, and patch one front door instead of a dozen services.
- **It explains a whole family of 5xx errors.** [`502`/`503`/`504`](https://cs.bradpenney.io/efficiency/web/anatomy_of_request_response/) usually originate at the proxy when it can't reach a backend, has none in rotation, or doesn't get a timely response. The app may be the cause, but the *messenger* is the gateway, and reading its logs is how you tell them apart.

## Common Scenarios

Each status code names a different failure between the gateway and the backend:

=== ":material-numeric-5-box: 502 Bad Gateway"

    The client gets `502`, but your app logs show no incoming request. The **proxy** tried the backend and failed: a wrong upstream address, a crashed process, a refused connection, or a TLS handshake to the backend that didn't verify. `502` literally means "I'm a gateway and the server behind me gave me a bad response, or none." (If health checks have pulled *every* backend from rotation, proxies such as Traefik and HAProxy answer `503` instead: there's no server left to try.) Check the proxy's upstream config and the backend's health before the application logic.

=== ":material-timer-alert: 504 Gateway Timeout"

    The backend *is* reachable but too slow: it didn't respond within the proxy's timeout. Either the request is genuinely slow (optimize the backend, or it's calling slow downstream services) or the proxy timeout is set too aggressively. `504` points at latency; `502` points at reachability.

=== ":material-account-cancel: 401 at the edge, app never sees it"

    A request with a bad token returns `401` instantly and your service logs nothing. That's the gateway **authenticating** and rejecting before forwarding, working as intended. For finer-grained decisions, the gateway forwards the verified identity (a signed token, or a header the gateway sets and strips from incoming requests) so the service can still **authorize**, accepting that header only from the gateway.

## Practice Problems

??? question "Practice Problem 1: Reverse or Forward?"

    Your company routes all employee web browsing through a server that filters and logs outbound traffic. Is that a forward proxy or a reverse proxy? How is it different from the thing in front of your API?

    ??? tip "Solution"

        It's a **forward proxy**: it sits in front of the *clients* (employees) and mediates their access to the outside world, representing the clients. The thing in front of your API is a **reverse proxy**: it sits in front of the *servers*, representing them to incoming clients and hiding the real backends. Same mechanism (an intermediary that relays traffic), opposite direction depending on whether it fronts clients or servers.

??? question "Practice Problem 2: 502 vs 504"

    Two incidents: in the first, clients get `502 Bad Gateway`; in the second, `504 Gateway Timeout`. Your application is the suspect in both. What does each code tell you about where to look?

    ??? tip "Solution"

        **`502`** means the proxy tried the backend but got a **bad response or none**: the backend is down, crashed, refused the connection, or returned garbage. Look at whether the backend is *up and reachable from the proxy*. (A `503` from the proxy points one step earlier: health checks left no backend in rotation at all.) **`504`** means the backend was reachable but **didn't respond in time**: a **latency/timeout** problem. Look at backend response times (and any slow downstream calls it makes) or whether the proxy's timeout is too tight. Reachability vs slowness: the code tells you which.

??? question "Practice Problem 3: Who Authorizes?"

    Your platform team enables JSON Web Token (JWT) validation on the API gateway. A developer removes all permission checks from their service, reasoning "the gateway handles auth now." What breaks, and when?

    ??? tip "Solution"

        Nothing breaks *immediately*, which is what makes it dangerous. The gateway handles **authentication** (it confirms the token is valid and identifies the caller), so logged-in users still get through. But it does **not** handle **authorization** of business rules, because it doesn't know which user may access which resource. With the service's permission checks gone, **any authenticated user can now access any other user's data**: broken object-level authorization, first on the [OWASP API Security Top 10](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/). The gateway checks *identity*; the service must still check *permission*.

## Key Takeaways

| Concept | What It Means |
| :--- | :--- |
| **Reverse proxy** | A front door that relays client traffic to private backends |
| **API gateway** | A reverse proxy that also understands and enforces API-level policy |
| **Single public endpoint** | Backends bind privately; only the proxy is exposed |
| **Cross-cutting concerns** | TLS, routing, load balancing, auth, rate limiting: handled once at the edge |
| **Backend hop** | mTLS from the proxy to each backend, via a servers transport or a mesh |
| **Authentication vs authorization** | Gateway authenticates (identity); service authorizes (permission) |
| **5xx attribution** | `502` = backend unreachable or bad response; `503` = none in rotation; `504` = backend too slow |

The front door is the part of "how an API is exposed and secured" that's invisible from the client and central to the design. Once backends hide on a private network while a single proxy owns the public address (terminating TLS, routing paths, balancing load, and authenticating callers), the production picture closes. The endpoint isn't exposed to the world; the *gateway* is, and it decides what gets through.

## What's Next

**[CORS Explained](../http/cors_explained.md)** covers the browser-side rule that decides whether a web page may read what the gateway returns: the reason an API can work perfectly in `curl` and fail in the app.

---

## Further Reading

### Related Networking Articles

- **[From URL to Endpoint](../../essentials/http/from_url_to_endpoint.md)** — the direct-exposure model the gateway replaces.
- **[HTTPS for APIs: Where the Connection Gets Secured](../../essentials/tls/https_for_apis.md)** — TLS termination, which the gateway usually performs.
- **[Load Balancer Basics](../../essentials/load_balancers/load_balancer_basics.md)** — health checks and distribution, a core gateway job.

### Computer Science Fundamentals

- **[Authentication vs Authorization (cs.bradpenney.io)](https://cs.bradpenney.io/efficiency/web/authentication_vs_authorization/)** — why the gateway can authenticate but not authorize.
- **[Anatomy of an HTTP Request and Response (cs.bradpenney.io)](https://cs.bradpenney.io/efficiency/web/anatomy_of_request_response/)** — the `5xx` status codes gateways return.

### External Resources

- [Traefik Proxy documentation](https://doc.traefik.io/traefik/) — the reverse proxy used in this article's example.
- [F5/NGINX: What is a reverse proxy?](https://www.f5.com/glossary/reverse-proxy) — the concept explained by F5, the company behind NGINX.
- [Cloudflare: API gateway](https://www.cloudflare.com/learning/security/api/what-is-an-api-gateway/) — gateway-specific capabilities.
- [Kong Gateway documentation](https://developer.konghq.com/gateway/) — a widely-used open-source API gateway.

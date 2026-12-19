---
date: "2026-07-09 12:00"
title: "ACME Protocol Explained: HTTP-01 vs DNS-01"
description: "Certificate expiry is a solved problem. How ACME proves domain control (HTTP-01 vs DNS-01), when to renew as lifetimes shrink, and the tools that run it."
---

# Automating TLS Certificates: ACME and Let's Encrypt

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [TLS](../../essentials/tls/tls_basics.md){: .pathway-pill } [Put Your Kubernetes App on the Internet](https://bradpenney.io/pathways/cluster-to-internet){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-lock-check: __TLS__ — step 3 of 3

        ---

        ← [HTTPS for APIs: Where the Connection Gets Secured](../../essentials/tls/https_for_apis.md) · **you are here** · *(last step)* →

        [Start the deep dive →](../../essentials/tls/tls_basics.md)

    -   :material-server-network: __Put Your Kubernetes App on the Internet__ — step 10 of 13

        ---

        ← [Kubernetes Ingress: Reading the Front Door You Inherit](https://k8s.bradpenney.io/essentials/ingress/) · **you are here** · [cert-manager: Certificates as Cluster Resources](https://k8s.bradpenney.io/efficiency/networking/cert_manager/) →

        [Start the pathway →](https://bradpenney.io/pathways/cluster-to-internet)

    </div>
<!-- PATHWAY_ROADMAP:END -->

"The site is down. `SSL_ERROR_EXPIRED_CERT`." The incident review finds the same story it usually does: exactly one certificate lifetime since someone last renewed by hand, and that person changed teams months ago.

Certificate expiry is one of the most preventable outages in production, because the problem has been solved *at the protocol level*: **ACME** (Automatic Certificate Management Environment), a protocol that lets machines prove domain control and get certificates issued with no human in the loop, and **Let's Encrypt**, the free certificate authority (CA) built around it. This article follows that machinery in order: the tools that run it, how the proof works, when to renew as certificate lifetimes shrink, and the discipline that keeps you inside the CA's rate limits. Understand the protocol once, and every ACME client, from a systemd timer to a cluster controller, becomes the same story with different packaging.

## Pick Your Level of Automation

The same ACME protocol drives three tiers of tooling; match the tool to what you're running:

<div class="grid cards" markdown>

-   :material-server: **`certbot`: one server**

    ---

    **Why it matters:** the original ACME client, right for a single virtual machine (VM) running a web server.

    A systemd timer (or cron job) renews and reloads. Fine at small scale; humans still own *which machines* run it.

    [:octicons-arrow-right-24: certbot documentation](https://certbot.eff.org/)

-   :material-swap-horizontal: **Traefik's built-in ACME: one proxy**

    ---

    **Why it matters:** the [reverse proxy](../api_gateways/reverse_proxies_and_gateways.md) that terminates TLS can fetch its own certificates.

    Point Traefik at an ACME resolver and every route it serves gets issued and renewed in-process. Great until certificates need to outlive one proxy's storage.

    [:octicons-arrow-right-24: Traefik's ACME resolvers](https://doc.traefik.io/traefik/reference/install-configuration/tls/certificate-resolvers/acme/)

-   :material-kubernetes: **cert-manager: a fleet**

    ---

    **Why it matters:** the Kubernetes-native answer: certificates become declarative cluster resources, reconciled continuously.

    The protocol below is exactly what it runs; the cluster machinery has its own article.

    [:octicons-arrow-right-24: cert-manager on the Kubernetes site](https://k8s.bradpenney.io/efficiency/networking/cert_manager/)

</div>

Whichever tier you run, the interesting part is the same: how does a certificate authority let a *machine* prove it owns a domain?

## ACME: How a Machine Proves You Own a Domain

A CA will only sign a certificate for `example.com` after you *prove control* of `example.com`, and ACME (RFC 8555) is that proof, negotiated entirely between machines. The CA hands your client a **challenge**; your client makes the answer visible somewhere only the domain's real controller could; the CA checks and signs.

Two challenge types do essentially all the work, and choosing between them is the one real decision:

=== ":material-web: HTTP-01: prove it on port 80"

    The CA says: "serve this token at `http://example.com/.well-known/acme-challenge/<token>`." If your client can make that URL answer correctly, it controls the web server the domain points at. (This is the one place plain HTTP is required: the token is public by design and proves nothing secret.)

    - **Requires**: the domain resolves publicly and **port 80 is reachable from the internet**. The CA connects from outside; no exceptions.
    - **Can't do**: wildcard certificates, or anything internal-only. If Let's Encrypt can't reach it, HTTP-01 can't prove it.
    - **Operationally simple**: no DNS provider credentials needed, which is why it's the default when it fits.

=== ":material-dns: DNS-01: prove it in the zone"

    The CA says: "publish this value as a TXT record at `_acme-challenge.example.com`." Only someone who controls the [zone](../../essentials/dns/how_dns_works.md) can do that, so control of DNS *is* the proof.

    - **Requires**: application programming interface (API) credentials for your DNS host, so the client can create records: a real secret to manage and scope carefully (ideally to TXT records under `_acme-challenge`).
    - **Unlocks what HTTP-01 can't**: **wildcards** (`*.example.com`) and certificates for **services the internet can't reach**. The CA only ever looks at the public zone, never at your service, so the service itself needs no public address, only its `_acme-challenge` TXT record does.
    - Remember the [TXT record's role](../../essentials/dns/how_dns_works.md): this is exactly the "machines prove ownership through DNS" case, and a [CAA record](../../essentials/dns/how_dns_works.md) in the same zone limits which CAs may answer it.

<figure markdown>
![The ACME DNS-01 challenge. The ACME client asks Let's Encrypt for a certificate for api.example.com. Let's Encrypt replies: prove it, publish this challenge value. The client creates the TXT record _acme-challenge.api.example.com in your DNS zone; Let's Encrypt queries it, the value matches, and it issues a signed, short-lived certificate. The client stores the keypair and renews at about two-thirds of the certificate's lifetime, then repeats.](../../images/certificate_management/acme_dns01.svg){ width="900" }
<figcaption>Control of the DNS zone is the proof of ownership.</figcaption>
</figure>

### Lifetimes Are Shrinking: Renew by Fraction, Not by Date

The certificates are deliberately short-lived. Short lifetimes make manual renewal untenable, which *forces* automation, and a stolen key stops being useful sooner. The whole industry is moving that way: the CA/Browser Forum, which sets the rules public CAs follow, cut the maximum lifetime of a public TLS certificate to 200 days in March 2026, and it drops to 100 days in March 2027 and to 47 days in March 2029.

Let's Encrypt is ahead of that schedule. Its default certificates last **90 days** today; the [announced plan](https://letsencrypt.org/2025/12/02/from-90-to-45/) moves the default to 64 days in February 2027 and to 45 days in February 2028, and an opt-in profile already issues 45-day certificates.

So hard-coding a renewal date ("renew at day 60") is a bug waiting for the next lifetime change. Renewal is just the same challenge again, and two rules keep it correct at any lifetime:

- **Renew at about two-thirds of the lifetime**, which leaves a third of it as retry room if something breaks quietly: 30 days for a 90-day certificate, 15 for a 45-day one.
- **Ask the CA when to renew.** ACME Renewal Information (ARI) lets the CA tell your client the right renewal window for each certificate, and pull it earlier if a certificate has to be revoked. Let's Encrypt recommends it, and renewals made inside the ARI window are exempt from its rate limits. Current versions of the major clients support it; check yours before relying on it.

Renewal timing is one discipline; the other is not burning through the CA's limits while you get there.

!!! warning "Staging first: production rate limits are real"

    Let's Encrypt's production endpoint enforces [rate limits](https://letsencrypt.org/docs/rate-limits/): 50 new certificates per registered domain every 7 days, 5 for the exact same set of names every 7 days, and 5 failed validations per name per hour. A continuous integration (CI) loop or a misconfigured client retrying against production can lock your domain out of issuance for days. The discipline: **develop and test against the staging endpoint**, whose limits are far higher and whose certificates aren't browser-trusted (fine for testing), and switch to production only when the staging flow completes cleanly.

## Not Everything Is Let's Encrypt: The Private CA

ACME with a public CA assumes the CA can see your domain in public DNS, and every certificate a public CA issues is published in Certificate Transparency logs, so its names become public too. Plenty of certificates front names that should never be public: a private zone such as `internal.example.com`, service-to-service traffic, on-premises tooling. Those get certificates from a **[private CA](../../essentials/tls/tls_basics.md)**: a root you control, distributed to your clients' trust stores, signing certificates with the same chains, short lifetimes, and automation as the public web. The issuance tooling changes (in Kubernetes, [cert-manager's CA issuer](https://k8s.bradpenney.io/efficiency/networking/cert_manager/) implements exactly this); the discipline doesn't. What *never* comes back is the [self-signed certificate](../../essentials/tls/tls_basics.md): automation made real chains cheap enough that certificates with no trust anchor have no remaining excuse.

## Why This Matters for Platform Work

Automated issuance changes three things a platform team plans around:

- **Expiry stops being an event.** The goal isn't an earlier reminder; the date disappears from the calendar. The only certificate dates a platform team should ever discuss are the ones on systems not yet automated.
- **The challenge type is an architecture decision.** HTTP-01 binds you to public port-80 reachability; DNS-01 binds you to DNS-provider credentials. Wildcards and internal services force DNS-01; know which constraint you're accepting before the design review.
- **Rate limits are a production dependency.** The CA is an external service with quotas; treat issuance like any other rate-limited API: staging for tests, production issuance only from long-lived environments.

## Common Scenarios

Three failures account for most ACME tickets, and each one is in a different layer:

=== ":material-dns-outline: DNS-01 keeps failing"

    The client reports TXT-record errors. Four usual causes: the **DNS provider credentials** are wrong or under-scoped (look for `Forbidden` in its logs); **split-horizon DNS**, where your internal resolvers see the record but the public zone the CA queries never got it; a **CAA record** that doesn't list Let's Encrypt; or a **slow secondary**. Good clients check that every authoritative server answers before asking the CA to look, but a lagging secondary can still serve the old zone.

=== ":material-sync-alert: Renewed, but clients still get the old cert"

    The renewal succeeded; `openssl s_client` against the live endpoint still shows the old certificate. The certificate isn't the problem; the **termination point** hasn't picked it up: a web server that needs a reload, or a content delivery network (CDN) or external load balancer in front holding *its own* copy. Verify what's actually served vs. what was issued, then find the layer holding the stale copy.

=== ":material-api: 'too many requests' from the CA"

    You've hit production rate limits, almost always from automation issuing real certificates per test run, or a broken client retrying in a tight loop. Switch tests to the **staging** endpoint, wait out the limit window, and add the guard that prevents recurrence: production issuance only from long-lived environments, never ephemeral ones.

## Practice Problems

??? question "Practice Problem 1: Choose the Challenge"

    Three certificates to automate: (a) `www.example.com`, public site, port 80 open; (b) `*.apps.example.com` for dynamically created environments; (c) `grafana.internal.example.com`, reachable only inside the virtual private cloud (VPC), with its address record served only by internal DNS while the `example.com` zone itself is public. Which challenge type does each need, and what new operational dependency appears the moment you need the second one?

    ??? tip "Solution"

        (a) **HTTP-01**: public, port 80 reachable, single name. The simple case, no DNS credentials needed. (b) **DNS-01, mandatory**: wildcards can only be proven by zone control. (c) **DNS-01 again**: the CA can't reach the service, but it never needs to. It only queries the *public* zone for `_acme-challenge.grafana.internal.example.com`, so the service gets a publicly trusted certificate without a public address. Two costs come with it: the name appears in Certificate Transparency logs (fine for `grafana`, a reason for a private CA if the names themselves are sensitive), and the new dependency, **DNS provider API credentials** held by your ACME client: a real secret that can modify your zone, to be scoped (ideally to TXT records under `_acme-challenge`) and rotated like any other credential.

??? question "Practice Problem 2: Why Renew at Two-Thirds?"

    A 90-day Let's Encrypt certificate gets renewed at roughly day 60, not day 89. A teammate calls that wasteful ("we're throwing away a third of every certificate") and proposes hard-coding renewal at day 85. Defend the design, and say what happens to the teammate's version when the default lifetime drops to 64 days.

    ??? tip "Solution"

        The 30-day gap is the **failure budget**. Renewal is an unattended, network-dependent operation against an external CA: DNS credentials expire, zones get migrated, port 80 gets firewalled by an unrelated change, the CA has an outage, rate limits bite. Renewing at day 60 means a silent failure has **30 days of retries** (and 30 days for monitoring to page a human) before anything user-visible happens. Renewing at day 85 turns any one of those mundane failures into an outage. Nothing is "thrown away": certificates aren't a consumable, and the CA issues them for free; early renewal buys time to notice. The hard-coded date is worse still: once certificates last 64 days, "renew at day 85" means every certificate expires three weeks before renewal is attempted. Renewing by fraction of lifetime (or by the CA's ARI window) stays correct whatever the lifetime becomes.

## Key Takeaways

| Concept | What It Means |
| :--- | :--- |
| **ACME** | Machine-negotiated proof of domain control (RFC 8555): the protocol under all of this |
| **HTTP-01** | Token on port 80; simple, but public-only and no wildcards |
| **DNS-01** | TXT record in the zone; unlocks wildcards and internal services, costs DNS API credentials |
| **Short lifetimes** | 90 days at Let's Encrypt today, heading to 45; public maximum 200 days, 47 by 2029 |
| **When to renew** | At about two-thirds of the lifetime, or when the CA's ARI window says; never a hard-coded day |
| **Staging vs prod** | Test against staging; production rate limits can lock a domain out for days |
| **The tiers** | `certbot` for a server, Traefik for a proxy, cert-manager for a cluster: one protocol underneath |
| **Private CA** | Same automation and chains for names the internet never sees; self-signed stays dead |

Back to the outage that opened this article: nobody forgot anything, because there was never meant to be anyone to remember. A machine proves control, a client renews by fraction of lifetime, and the humans keep the credentials scoped and the tests on staging.

## What's Next

**[cert-manager: Certificates as Cluster Resources](https://k8s.bradpenney.io/efficiency/networking/cert_manager/)** covers the Kubernetes-native client: Issuers, Certificate resources, and one annotation that makes a Gateway's certificates issue and renew themselves.

---

## Further Reading

### Related Networking Articles

- **[TLS Basics: Certificates, Handshakes, and the Chain of Trust](../../essentials/tls/tls_basics.md)** — what these certificates *are*, the chain the automation keeps intact, and revocation and CT.
- **[How DNS Actually Works](../../essentials/dns/how_dns_works.md)** — TXT records and TTLs, the machinery DNS-01 rides on.
- **[Reverse Proxies and API Gateways, Demystified](../api_gateways/reverse_proxies_and_gateways.md)** — the termination point these certificates get mounted at.

### On the Kubernetes Site

- **[cert-manager: Certificates as Cluster Resources (k8s.bradpenney.io)](https://k8s.bradpenney.io/efficiency/networking/cert_manager/)** — this protocol, run by a cluster controller: Issuers, Certificates, and the Gateway integration.

### External Resources

- [RFC 8555: ACME](https://datatracker.ietf.org/doc/html/rfc8555) — the protocol itself; Section 8 covers the challenges.
- [Let's Encrypt: Rate Limits](https://letsencrypt.org/docs/rate-limits/) — the exact limits your staging discipline protects you from.
- [Let's Encrypt: Decreasing Certificate Lifetimes to 45 Days](https://letsencrypt.org/2025/12/02/from-90-to-45/) — the schedule, and why fixed renewal intervals stop working.
- [Let's Encrypt: Staging Environment](https://letsencrypt.org/docs/staging-environment/) — the endpoint to test against, and its limits.

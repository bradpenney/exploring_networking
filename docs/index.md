---
date: "2026-06-21 12:00"
title: Networking for SREs and Platform Engineers
description: "Practical networking for SREs and platform engineers: how APIs get exposed and secured on the wire, plus DNS, TLS, load balancers, and SSH tunnels."
---

# Exploring Networking

**Debug faster. Route correctly. Keep services connected.**

<img src="images/exploring_networking.png" alt="Exploring Networking" class="img-responsive-right" width="300">

A practical guide to the networking that production runs on: the DNS (Domain Name System) lookups, load balancers, certificates, and routes that keep services reachable, and the diagnostics that bring them back when they break.

## The Problem

It's 2am. The API is timing out. Users are getting 502s from the load balancer. You SSH (Secure Shell) in, and the question is where to start: DNS? A firewall rule? Latency? An expired TLS (Transport Layer Security) certificate?

Traditional networking courses start with the OSI (Open Systems Interconnection) model and packet-tracer simulations. **This site starts with the outage in front of you, and teaches the model through it.**

## How It's Organized

Content is structured by **urgency and depth**, in the same three tiers as the rest of the [Exploring](https://bradpenney.io/explorations) sites:

<div class="grid cards" markdown>

-   :material-package-variant: **[Essentials](essentials/overview.md)**

    ---

    The networking you reach for during an incident, and the mental model underneath it: how an endpoint gets exposed, TLS, DNS, load balancers, and SSH tunneling.

-   :material-lightning-bolt: **[Efficiency](efficiency/overview.md)**

    ---

    Design and operate the layer that exposes and secures your services: CORS (Cross-Origin Resource Sharing), reverse proxies and API gateways, and automated TLS certificates with ACME.

-   :material-target: **Mastery** *(in progress)*

    ---

    Advanced architecture, performance, and scale. It will cover service mesh, packet capture and deep troubleshooting, network performance tuning, and multi-region networking.

</div>

## Deep Dives

A Deep Dive follows one topic from its first article to its last without leaving this site:

<div class="grid cards" markdown>

-   :material-map-marker-path: **[Deep Dives](https://bradpenney.io/deep-dives#networking)**

    ---

    An ordered reading series for TLS: the handshake, mutual TLS (mTLS) for APIs, and automated certificate management. The list lives on bradpenney.io, and every step in the series is an article on this site.

</div>

## Who This Is For

This site is for engineers who get paged when an endpoint goes dark, and for those asked to expose and secure a new one. It assumes comfort in a terminal and an interest in *why* the network behaves the way it does, beyond which command to copy. No traditional networking background is required.

## Part of the BradPenney.io Network

This site is one of a family of technical learning sites, each covering its own layer:

- **[linux.bradpenney.io](https://linux.bradpenney.io)** — Linux teaches the network commands; this site teaches when and why to use them.
- **[k8s.bradpenney.io](https://k8s.bradpenney.io)** — Kubernetes teaches Services and Ingress; this site teaches how they actually route traffic.
- **[tools.bradpenney.io](https://tools.bradpenney.io)** — the Dev Tools site teaches `curl` and `dig`; this site teaches what to send and how to read the response.
- **[cs.bradpenney.io](https://cs.bradpenney.io)** — Computer Science covers the ideas underneath: the client-server request lifecycle, HTTP statelessness, and public-key cryptography.

## Getting Started

Start with **[Essentials](essentials/overview.md)**: once you can see how an endpoint is actually exposed, securing and debugging it becomes a question of which layer to look at.

## Subscribe by RSS

New articles publish straight to the [RSS feed](https://networking.bradpenney.io/feed_rss_created.xml), with no algorithm and no email required.

<a href="https://iheartrss.com/"><img src="https://iheartrss.com/iheartrss-dark.svg" alt="I ♥ RSS" width="88" height="31"></a>

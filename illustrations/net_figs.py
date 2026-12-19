#!/usr/bin/env python3
"""Figures for the published Essentials and Efficiency articles.

Hosts, addresses, paths and lifetimes are the articles' own
(api.example.com, 203.0.113.10, 10.0.1.10-12, /orders).

Two facts drawn from how the protocols work:

- The TLS handshake figure keeps the article's conceptual order and notes that
  TLS 1.3 carries the key shares inside the two Hello messages, which is why it
  completes in one round trip.
- CORS blocks the browser from handing the response to JavaScript; a simple
  request has already reached the server by then.

Usage:
    python3 illustrations/net_figs.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit import BLUE, PURPLE, TEAL, YELLOW, arrow, card, code, curve, halo, node  # noqa: E402
from style3d import (AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, box3d, common_defs,  # noqa: E402
                     panel, render_all, shade, svg, text)

IMG = HERE.parent / "docs" / "images"
GREY = "#718096"


def frame(w, h, title):
    return [common_defs(), panel(15, 15, w - 30, h - 30), text(w / 2, 48, title, 16, AMBER_LIGHT, weight="bold")]


def label(x, y, s, col, size=11, anchor="middle", **kw):
    return halo(text(x, y, s, size, col, anchor, **kw))


def seq(title, actors, events, alt, w=900, footer=None, step=46):
    """A sequence diagram. actors: [(name, color)]. events:
    ("msg", i, j, label, color, dashed) | ("note", i, j, label, color) | ("self", i, label, color)."""
    n = len(actors)
    xs = [150 + k * (600 / max(n - 1, 1)) for k in range(n)]
    top = 90
    h = top + 70 + len(events) * step + (50 if footer else 36)
    parts = frame(w, h, title)
    end = top + 50 + len(events) * step
    for (name, col), x in zip(actors, xs):
        parts.append(f'<line x1="{x}" y1="{top + 40}" x2="{x}" y2="{end}" stroke="{col}" stroke-width="2" '
                     f'stroke-dasharray="4 5" stroke-opacity="0.6"/>')
        parts.append(card(x - 95, top, 190, 40, col, 0.2))
        parts.append(text(x, top + 25, name, 13, col, weight="bold"))
    y = top + 70
    for ev in events:
        kind = ev[0]
        if kind == "msg":
            _, i, j, lab, col, dashed = ev
            x1, x2 = xs[i], xs[j]
            s = 1 if x2 > x1 else -1
            parts.append(arrow(x1 + s * 4, y, x2 - s * 8, y, col, dash="6 4" if dashed else "", wdt=2.5))
            parts.append(label((x1 + x2) / 2, y - 8, lab, TEXT, 11, weight="bold"))
        elif kind == "self":
            _, i, lab, col = ev
            x = xs[i]
            d = -1 if x > w / 2 else 1
            parts.append(curve(f"M{x + 4 * d},{y - 12} C{x + 50 * d},{y - 12} {x + 50 * d},{y + 8} {x + 8 * d},{y + 8}",
                               col, wdt=2.5))
            parts.append(label(x + 58 * d, y, lab, TEXT, 11, "start" if d > 0 else "end", weight="bold"))
        else:
            _, i, j, lab, col = ev
            x1, x2 = min(xs[i], xs[j]) - 70, max(xs[i], xs[j]) + 70
            if i == j:
                x1, x2 = max(30, xs[i] - 120), max(30, xs[i] - 120) + 330
            lines = lab.split("\n")
            hh = 14 + 15 * len(lines)
            parts.append(f'<rect x="{x1}" y="{y - hh / 2 - 4}" width="{x2 - x1}" height="{hh}" rx="8" '
                         f'fill="{shade(col, -0.6)}" stroke="{col}" stroke-width="1.5"/>')
            for k, ln in enumerate(lines):
                parts.append(text((x1 + x2) / 2, y - hh / 2 + 14 + k * 15, ln, 11, col, italic=True, weight="bold"))
        y += step
    if footer:
        parts.append(text(w / 2, h - 32, footer, 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts), alt)


# tls/tls_basics.md ----------------------------------------------------------------------------------------------
def handshake():
    return seq("The TLS handshake: hello, prove, agree, then encrypt everything",
               (("Client", BLUE), ("Server", GREEN)),
               (("msg", 0, 1, "ClientHello: TLS versions and ciphers I support", BLUE, False),
                ("msg", 1, 0, "ServerHello: what we'll use + my CERTIFICATE", GREEN, False),
                ("note", 0, 0, "Verify the certificate: trusted issuer?\nhostname match? dates valid?", YELLOW),
                ("msg", 0, 1, "Key exchange: establish a shared secret", BLUE, False),
                ("note", 0, 1, "Both sides derive the same symmetric session keys", PURPLE),
                ("msg", 0, 1, "Finished (encrypted)", BLUE, False),
                ("msg", 1, 0, "Finished (encrypted)", GREEN, False),
                ("note", 0, 1, "Everything from here: fast symmetric encryption", TEAL)),
               "The TLS handshake between a client and a server. The client sends ClientHello with the TLS versions and "
               "ciphers it supports. The server replies with ServerHello, what they will use, and its certificate. "
               "The client verifies the certificate: trusted issuer, hostname match, valid dates. A key exchange "
               "establishes a shared secret, and both sides derive the same symmetric session keys. Each side sends an "
               "encrypted Finished, and everything after that uses fast symmetric encryption. TLS 1.3 sends the key "
               "shares inside the two Hello messages, so it completes in one round trip.",
               footer="Conceptual order. TLS 1.3 carries the key shares inside the two Hellos: one round trip in total.")


def chain_of_trust():
    w, h = 900, 470
    parts = frame(w, h, "The chain of trust: each certificate is signed by the one above it")
    certs = ((110, "Root CA certificate", "already in the client's TRUST STORE", AMBER),
             (230, "Intermediate CA certificate", "sent by the server", BLUE),
             (350, "Leaf certificate", "api.example.com, sent by the server", GREEN))
    for y, t, s, col in certs:
        parts += box3d(200, y + 50, 300, 24, 56, shade(col, -0.45))
        parts.append(text(358, y + 14, t, 13, TEXT, weight="bold"))
        parts.append(text(358, y + 32, s, 11, TEXT, italic=True))
    for y in (166, 286):
        parts.append(arrow(260, y, 260, y + 36, GREY, wdt=2.5))
        parts.append(label(250, y + 22, "signs", MUTED, 11, "end", italic=True))
    parts.append(f'<rect x="170" y="88" width="380" height="86" rx="14" fill="none" stroke="{AMBER}" '
                 f'stroke-width="2" stroke-dasharray="6 5"/>')
    parts.append(curve("M560,380 C680,380 680,140 562,140", YELLOW, wdt=3))
    parts.append(text(690, 240, "The client verifies", 12, YELLOW, "start", weight="bold"))
    parts.append(text(690, 258, "upward: each signature,", 11, MUTED, "start", italic=True))
    parts.append(text(690, 274, "until it reaches a root", 11, MUTED, "start", italic=True))
    parts.append(text(690, 290, "it already trusts.", 11, MUTED, "start", italic=True))
    parts.append(text(w / 2, 445, "A missing intermediate breaks the chain even when every certificate is valid.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "The chain of trust. The root CA certificate, already in the client's trust store, signs the "
               "intermediate CA certificate, which signs the leaf certificate for api.example.com. The server sends "
               "the leaf and the intermediate; the client verifies each signature upward until it reaches a root it "
               "already trusts. A missing intermediate breaks the chain even when every certificate is valid.")


# tunneling/ssh_tunnels.md ---------------------------------------------------------------------------------------
def tunnel():
    w, h = 900, 400
    parts = frame(w, h, "A tunnel: other traffic riding inside an SSH connection you already have")
    parts.append(card(40, 150, 170, 80, BLUE, 0.15))
    parts.append(text(125, 178, "Your machine", 13, BLUE, weight="bold"))
    parts.append(text(125, 198, "DB client, browser,", 10, MUTED, italic=True))
    parts.append(text(125, 212, "a second SSH session", 10, MUTED, italic=True))
    parts.append(card(470, 150, 150, 80, YELLOW, 0.15))
    parts.append(text(545, 176, "SSH server", 13, YELLOW, weight="bold"))
    parts.append(text(545, 218, "reaches both sides", 10, MUTED, italic=True))
    parts.append(f'<rect x="212" y="168" width="256" height="44" rx="22" fill="{YELLOW}" fill-opacity="0.15" '
                 f'stroke="{YELLOW}" stroke-width="2.5"/>')
    parts.append(f'<line x1="214" y1="190" x2="640" y2="190" stroke="{GREEN}" stroke-width="3" stroke-dasharray="10 6"/>')
    parts.append(arrow(600, 190, 676, 190, GREEN, wdt=3))
    parts.append(label(340, 160, "existing SSH connection: encrypted, authenticated", YELLOW, 10, weight="bold"))
    parts.append(card(680, 150, 180, 80, GREEN, 0.15))
    parts.append(text(770, 180, "Destination", 13, GREEN, weight="bold"))
    parts.append(text(770, 200, "unreachable directly", 10, MUTED, italic=True))
    parts.append(f'<line x1="650" y1="110" x2="650" y2="300" stroke="{RED}" stroke-width="3" stroke-dasharray="8 5"/>')
    parts.append(text(650, 100, "firewall", 11, RED, weight="bold"))
    parts.append(curve("M125,232 C125,300 500,310 644,290", RED, dash="6 5", wdt=2))
    parts.append(label(380, 300, "a direct connection is blocked", RED, 11, italic=True))
    parts.append(text(w / 2, 362, "The tunnel adds no new path through the firewall; it reuses the one SSH already has.",
                      12, TEXT))
    return svg(w, h, "\n".join(parts),
               "An SSH tunnel. Traffic from your machine, a database client, a browser or a second SSH session, rides "
               "inside an existing encrypted, authenticated SSH connection to an SSH server that can reach both sides, "
               "and continues from there to a destination you cannot reach directly. A direct connection is blocked "
               "by the firewall; the tunnel reuses the path SSH already has.")


def forwards():
    """-L, -R and -D side by side: where the listening port opens, and which way traffic enters the tunnel."""
    w, h = 900, 640
    parts = frame(w, h, "Three forwarding flags: where the port opens, and which way traffic flows")
    rows = (
        (100, "ssh -L 5432:db-internal:5432 jump-host", "left", "listens 127.0.0.1:5432", "jump-host",
         "db-internal:5432", "jump-host connects onward", ">"),
        (275, "ssh -R 9000:localhost:3000 shared-host", "right", "listens 127.0.0.1:9000", "shared-host",
         "your localhost:3000", "connection comes back to you", "<"),
        (450, "ssh -D 1080 remote-host", "left", "SOCKS on 127.0.0.1:1080", "remote-host",
         "any host the client names", "remote-host connects onward", ">"),
    )
    for y, cmd, listen_side, listen, server, dest, note, way in rows:
        parts.append(code(40, y, cmd, AMBER_LIGHT, 13, "start", weight="bold"))
        top = y + 18
        parts.append(card(40, top, 200, 96, BLUE, 0.13))
        parts.append(text(140, top + 24, "Your laptop", 13, BLUE, weight="bold"))
        parts.append(card(480, top, 170, 96, YELLOW, 0.13))
        parts.append(text(565, top + 24, server, 13, YELLOW, weight="bold"))
        parts.append(f'<rect x="242" y="{top + 40}" width="236" height="34" rx="17" fill="{YELLOW}" '
                     f'fill-opacity="0.13" stroke="{YELLOW}" stroke-width="2"/>')
        parts.append(label(360, top + 34, "SSH connection", YELLOW, 10, weight="bold"))
        lx = 140 if listen_side == "left" else 565
        pw = 172 if listen_side == "left" else 156
        parts.append(f'<rect x="{lx - pw / 2}" y="{top + 58}" width="{pw}" height="26" rx="13" fill="{GREEN}" '
                     f'fill-opacity="0.2" stroke="{GREEN}" stroke-width="2"/>')
        parts.append(code(lx, top + 76, listen, GREEN, 11, weight="bold"))
        if way == ">":
            parts.append(arrow(250, top + 57, 470, top + 57, GREEN, dash="8 5", wdt=2.5))
            if "any host" in dest:
                for dy in (-26, 0, 26):
                    parts.append(arrow(652, top + 48, 712, top + 48 + dy, GREEN, wdt=2))
            else:
                parts.append(arrow(652, top + 48, 712, top + 48, GREEN, wdt=2.5))
            parts.append(card(716, top + 22, 150, 52, GREEN, 0.1))
            parts.append(code(791, top + 53, dest if len(dest) < 20 else "any host", TEXT, 11, weight="bold"))
            if "any host" in dest:
                parts.append(text(791, top + 92, "the client names it", 10, MUTED, italic=True))
        else:
            parts.append(card(716, top + 22, 150, 52, PURPLE, 0.1))
            parts.append(text(791, top + 45, "a process on", 11, PURPLE, weight="bold"))
            parts.append(text(791, top + 62, "shared-host", 11, PURPLE, weight="bold"))
            parts.append(arrow(712, top + 48, 656, top + 48, PURPLE, wdt=2.5))
            parts.append(arrow(470, top + 57, 250, top + 57, GREEN, dash="8 5", wdt=2.5))
            parts.append(code(140, top + 50, dest, TEXT, 11, weight="bold"))
        parts.append(text(360, top + 110, note, 11, MUTED, italic=True))
    parts.append(text(w / 2, 612, "Green marks the listening port. By default each one binds to loopback, "
                      "so only that machine can use it.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "Three SSH forwarding flags side by side. With ssh -L 5432:db-internal:5432 jump-host, the port opens "
               "on your laptop at 127.0.0.1:5432; traffic rides the SSH connection to jump-host, which connects onward "
               "to db-internal:5432. With ssh -R 9000:localhost:3000 shared-host, the port opens on shared-host at "
               "127.0.0.1:9000; a process on shared-host connects to it, and the traffic rides back through the SSH "
               "connection to localhost:3000 on your laptop. With ssh -D 1080 remote-host, a SOCKS proxy opens on "
               "your laptop at 127.0.0.1:1080, and remote-host connects onward to whatever host the client names. "
               "Each listening port binds to loopback by default, so only that machine can use it.")


# http/from_url_to_endpoint.md -----------------------------------------------------------------------------------
def url_journey():
    w, h = 900, 420
    parts = frame(w, h, "One URL, four routing instructions, read in this order")
    segs = (("https://", YELLOW), ("api.example.com", BLUE), (":443", TEAL), ("/orders?status=open", GREEN))
    parts.append(card(120, 80, 660, 56, GREY, 0.08))
    x, pos = 150, {}
    for sg, col in segs:
        wd = len(sg) * 10.8
        parts.append(code(x, 116, sg, col, 18, "start", weight="bold"))
        parts.append(f'<line x1="{x + 2}" y1="124" x2="{x + wd - 2}" y2="124" stroke="{col}" stroke-width="2"/>')
        pos[sg] = x + wd / 2
        x += wd
    steps = (("api.example.com", "1 · DNS", ("resolve the host", "to 203.0.113.10"), BLUE),
             (":443", "2 · TCP", ("connect to that IP", "on port 443"), TEAL),
             ("https://", "3 · TLS", ("handshake, because", "the scheme is https"), YELLOW),
             ("/orders?status=open", "4 · HTTP", ("send the request", "for the path"), GREEN))
    for k, (sg, t, lines, col) in enumerate(steps):
        cx = 135 + k * 210
        parts.append(curve(f"M{pos[sg]},128 C{pos[sg]},200 {cx},180 {cx},246", col, wdt=2, dash="4 4"))
        parts.append(card(cx - 95, 250, 190, 76, col, 0.15))
        parts.append(text(cx, 274, t, 14, col, weight="bold"))
        for j, ln in enumerate(lines):
            parts.append(text(cx, 294 + j * 16, ln, 11, MUTED, italic=True))
        if k < 3:
            parts.append(arrow(cx + 97, 288, cx + 113, 288, GREY, wdt=2))
    parts.append(text(w / 2, 366, "Then the listening process routes the path to a handler, which returns the response.",
                      12, TEXT))
    return svg(w, h, "\n".join(parts),
               "The URL https://api.example.com:443/orders?status=open read as four routing instructions, in the order "
               "they are used. 1, DNS resolves the host api.example.com to 203.0.113.10. 2, TCP connects to that IP on "
               "port 443. 3, TLS runs a handshake, because the scheme is https. 4, HTTP sends the request for the path "
               "/orders?status=open. Then the listening process routes the path to a handler, which returns the "
               "response.")


# tls/https_for_apis.md ------------------------------------------------------------------------------------------
def termination():
    w, h = 900, 380
    parts = frame(w, h, "TLS termination: the client's encryption ends at the proxy, not at your app")
    parts.append(f'<circle cx="345" cy="200" r="80" fill="url(#glow)"/>')
    hops = ((110, "Client", BLUE), (340, "Load balancer / proxy", YELLOW), (580, "Your API server", GREEN),
            (790, "Database", PURPLE))
    for x, t, col in hops:
        parts += box3d(x - 70, 230, 130, 30, 60, shade(col, -0.45))
        parts.append(text(x + 0, 252, t, 12, TEXT, weight="bold"))
    links = ((195, 266, "HTTPS from the client", "public certificate", BLUE),
             (425, 506, "mTLS to the backend", "the 2026 standard", GREEN), (665, 716, "", "", GREY))
    for x1, x2, t, s, col in links:
        parts.append(arrow(x1, 205, x2, 205, col, wdt=3))
        if t:
            parts.append(label((x1 + x2) / 2, 128, t, col, 11, weight="bold"))
            parts.append(label((x1 + x2) / 2, 144, s, MUTED, 10, italic=True))
            parts.append(f'<line x1="{(x1 + x2) / 2}" y1="150" x2="{(x1 + x2) / 2}" y2="198" stroke="{col}" '
                         f'stroke-width="1.5" stroke-dasharray="3 3"/>')
    parts.append(text(340, 300, "TERMINATES TLS here:", 12, YELLOW, weight="bold"))
    parts.append(text(340, 318, "decrypts, inspects, routes", 11, MUTED, italic=True))
    parts.append(text(w / 2, 352, "Without a second TLS leg, everything behind the proxy travels in plaintext.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "TLS termination. The client connects over HTTPS to a load balancer or proxy, which terminates TLS: it "
               "decrypts, inspects and routes. From there, mutual TLS to the backend, the 2026 standard, carries the "
               "request to your API server, which talks to the database. Without a second TLS leg, everything behind "
               "the proxy travels in plaintext.")


def mtls():
    return seq("Mutual TLS: one extra request, and the client proves itself too",
               (("Client (or its sidecar)", BLUE), ("Server (or its sidecar)", GREEN)),
               (("msg", 0, 1, "ClientHello", BLUE, False),
                ("msg", 1, 0, "ServerHello + server certificate", GREEN, False),
                ("msg", 1, 0, "CertificateRequest: send me your cert", RED, False),
                ("note", 0, 1, "this request is the mTLS difference", RED),
                ("msg", 0, 1, "Client certificate + signature (proves it holds the key)", BLUE, False),
                ("self", 1, "verify the client cert chains to a trusted CA", GREEN),
                ("msg", 1, 0, "Finished: handshake complete", GREEN, False),
                ("note", 0, 1, "Encrypted channel, both identities proven", TEAL)),
               "The mutual TLS handshake between a client and a server, or their sidecars. ClientHello; ServerHello "
               "with the server certificate; then the mTLS difference, a CertificateRequest from the server. The "
               "client sends its certificate and a signature proving it holds the private key; the server verifies "
               "that the client certificate chains to a trusted CA; Finished completes the handshake. The result is an "
               "encrypted channel with both identities proven.")


# api_gateways/reverse_proxies_and_gateways.md -------------------------------------------------------------------
def front_door():
    w, h = 900, 420
    parts = frame(w, h, "One public front door, many private services behind it")
    for k, y in enumerate((170, 270)):
        parts.append(f'<circle cx="90" cy="{y}" r="22" fill="url(#eball)"/>')
        parts.append(text(90, y + 40, "Client", 11, TEXT))
        parts.append(curve(f"M114,{y} C200,{y} 200,220 286,220", BLUE, wdt=2.5))
    parts.append(f'<rect x="480" y="80" width="390" height="300" rx="14" fill="{GREEN}" fill-opacity="0.05" '
                 f'stroke="{GREEN}" stroke-opacity="0.6" stroke-dasharray="6 5"/>')
    parts.append(text(675, 102, "Private network: no public address", 12, GREEN, weight="bold"))
    parts.append(f'<circle cx="360" cy="220" r="80" fill="url(#glow)"/>')
    parts += box3d(295, 255, 130, 30, 70, shade(AMBER, -0.45))
    parts.append(text(370, 214, "Reverse proxy /", 12, TEXT, weight="bold"))
    parts.append(text(370, 230, "gateway", 12, TEXT, weight="bold"))
    parts.append(text(360, 300, "the only public endpoint", 11, MUTED, italic=True))
    for k, (path, svc, col) in enumerate((("/orders", "Orders service", PURPLE), ("/users", "Users service", TEAL),
                                          ("/billing", "Billing service", YELLOW))):
        y = 150 + k * 80
        parts.append(curve(f"M455,220 C520,220 520,{y} 616,{y}", col, wdt=2.5))
        parts.append(code(560, y - 10 if k == 0 else y + 22 if k == 2 else y - 8, path, col, 12, weight="bold"))
        parts.append(card(620, y - 26, 220, 52, col, 0.15))
        parts.append(text(730, y + 5, svc, 13, col, weight="bold"))
    return svg(w, h, "\n".join(parts),
               "A reverse proxy or gateway as the front door. Clients connect only to it, the only public endpoint. "
               "It routes by path into a private network with no public address: /orders to the Orders service, "
               "/users to the Users service and /billing to the Billing service.")


# dns/how_dns_works.md -------------------------------------------------------------------------------------------
def resolution():
    w, h = 900, 500
    parts = frame(w, h, "Who answers: the recursive resolver does the legwork, then everyone caches")
    parts.append(card(40, 100, 190, 56, BLUE, 0.15))
    parts.append(text(135, 124, "Your app", 13, BLUE, weight="bold"))
    parts.append(code(135, 143, "api.example.com?", TEXT, 11))
    parts.append(arrow(135, 158, 135, 196, BLUE, wdt=2.5))
    parts.append(card(40, 200, 190, 66, TEAL, 0.15))
    parts.append(text(135, 222, "OS stub resolver", 13, TEAL, weight="bold"))
    parts.append(code(135, 241, "/etc/hosts, then cache", TEXT, 10))
    parts.append(text(135, 257, "a hit stops here", 10, MUTED, italic=True))
    parts.append(arrow(232, 233, 316, 233, TEAL, wdt=2.5))
    parts.append(f'<circle cx="420" cy="245" r="90" fill="url(#glow)"/>')
    parts += box3d(350, 275, 140, 30, 64, shade(AMBER, -0.45))
    parts.append(text(430, 236, "Recursive", 13, TEXT, weight="bold"))
    parts.append(text(430, 252, "resolver", 13, TEXT, weight="bold"))
    parts.append(code(420, 300, "from /etc/resolv.conf", MUTED, 10))
    servers = ((120, "Root server", "who handles com?", "ask the com TLD servers", GREY),
               (245, "com TLD server", "who is authoritative for example.com?", "ask ns1.example.com", PURPLE),
               (370, "Authoritative server", "api.example.com?", "203.0.113.10", GREEN))
    for k, (y, t, q, a, col) in enumerate(servers):
        parts.append(card(650, y - 30, 210, 60, col, 0.15))
        parts.append(text(755, y - 8, t, 13, col, weight="bold"))
        parts.append(text(755, y + 12, a, 10, TEXT, italic=True) if k < 2 else code(755, y + 14, a, AMBER_LIGHT, 12, weight="bold"))
        parts.append(arrow(500, 215 + k * 18, 645, y - 8, col, wdt=2))
        parts.append(arrow(645, y + 8, 502, 225 + k * 18, col, dash="5 4", wdt=1.5))
        parts.append(label(575, (215 + k * 18 + y - 8) / 2 - 6, f"{k + 2}", col, 12, weight="bold"))
    parts.append(text(w / 2, 420, "The answer returns down the chain and is CACHED at every layer for its TTL,", 12, TEXT))
    parts.append(text(w / 2, 440, "so the next lookup usually stops at the stub or the recursive resolver.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "DNS resolution. Your app asks for api.example.com. The OS stub resolver checks /etc/hosts, then its "
               "cache; a hit stops there. Otherwise it asks the recursive resolver from /etc/resolv.conf, which does "
               "the legwork: it asks a root server, which points to the com TLD servers; the com TLD server points to "
               "the authoritative server for example.com; the authoritative server answers api.example.com = "
               "203.0.113.10. The answer returns down the chain and is cached at every layer for its TTL.")


# http/cors_explained.md -----------------------------------------------------------------------------------------
def cors_gate():
    w, h = 900, 440
    parts = frame(w, h, "CORS: the server grants permission, the browser enforces it")
    parts.append(f'<rect x="40" y="90" width="380" height="290" rx="14" fill="{BLUE}" fill-opacity="0.05" '
                 f'stroke="{BLUE}" stroke-width="2"/>')
    parts.append(text(60, 114, "The browser", 13, BLUE, "start", weight="bold"))
    parts.append(card(60, 130, 200, 56, TEAL, 0.15))
    parts.append(text(160, 152, "JS on app.example.com", 12, TEAL, weight="bold"))
    parts.append(text(160, 170, "calls api.example.com", 11, MUTED, italic=True))
    parts.append(arrow(262, 158, 620, 158, BLUE, wdt=2.5))
    parts.append(code(440, 148, "request + Origin: https://app.example.com", TEXT, 11))
    parts.append(card(625, 120, 235, 120, GREEN, 0.12))
    parts.append(text(742, 148, "api.example.com", 13, GREEN, weight="bold"))
    parts.append(text(742, 170, "handles the request,", 11, TEXT))
    parts.append(text(742, 186, "responds, and may add", 11, TEXT))
    parts.append(code(742, 210, "Access-Control-Allow-Origin", AMBER_LIGHT, 11))
    parts.append(arrow(620, 260, 384, 260, GREEN, wdt=2.5))
    parts.append(text(500, 252, "response", 11, MUTED, italic=True))
    parts.append(f'<path d="M340,226 L388,260 L340,294 L292,260 Z" fill="{shade(YELLOW, -0.6)}" stroke="{YELLOW}" '
                 f'stroke-width="2"/>')
    parts.append(text(340, 264, "allowed?", 11, YELLOW, weight="bold"))
    parts.append(arrow(292, 260, 200, 260, GREEN, wdt=2.5))
    parts.append(card(70, 236, 128, 48, GREEN, 0.15))
    parts.append(text(134, 256, "handed to JS", 11, GREEN, weight="bold"))
    parts.append(text(134, 272, "header matches", 10, MUTED, italic=True))
    parts.append(arrow(340, 296, 340, 318, RED, wdt=2.5))
    parts.append(card(230, 320, 180, 48, RED, 0.15))
    parts.append(text(320, 340, "BLOCKED: CORS error", 11, RED, weight="bold"))
    parts.append(text(320, 356, "header missing or wrong", 10, MUTED, italic=True))
    parts.append(text(650, 320, "The request already reached the server.", 12, TEXT, weight="bold"))
    parts.append(text(650, 340, "CORS only decides whether JavaScript", 11, MUTED, italic=True))
    parts.append(text(650, 356, "may read the response.", 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "CORS: the server grants permission and the browser enforces it. JavaScript on app.example.com calls "
               "api.example.com, and the browser adds an Origin header. The server handles the request and responds, "
               "possibly with Access-Control-Allow-Origin. Back in the browser, if the header allows this origin, the "
               "response is handed to the JavaScript; if it is missing or mismatched, the browser blocks it with a CORS "
               "error. The request already reached the server: CORS only decides whether JavaScript may read the "
               "response.")


def preflight():
    return seq("Preflight: the browser asks before a non-simple request",
               (("Browser", BLUE), ("Server", GREEN)),
               (("msg", 0, 1, "OPTIONS /orders  (may I DELETE, with auth?)", YELLOW, True),
                ("msg", 1, 0, "204 + Allow-Methods / Allow-Headers: yes", YELLOW, True),
                ("note", 0, 1, "only now does the real request leave", PURPLE),
                ("msg", 0, 1, "DELETE /orders/88", BLUE, False),
                ("msg", 1, 0, "200 + Allow-Origin", GREEN, False)),
               "A CORS preflight. Before a non-simple request, the browser sends OPTIONS /orders, asking whether it may "
               "DELETE with auth. The server answers 204 with Allow-Methods and Allow-Headers: yes. Only then does the "
               "real request leave: DELETE /orders/88, answered 200 with Allow-Origin.",
               footer="A redirect in answer to the preflight fails it: the browser will not follow a 3xx to an OPTIONS.")


# tls/certificate_management.md ----------------------------------------------------------------------------------
def acme():
    return seq("ACME DNS-01: proving you control the domain, then renewing on a schedule",
               (("ACME client", BLUE), ("Let's Encrypt (CA)", GREEN), ("Your DNS zone", PURPLE)),
               (("msg", 0, 1, "I want a certificate for api.example.com", BLUE, False),
                ("msg", 1, 0, "Prove it: publish this challenge value", GREEN, False),
                ("msg", 0, 2, "TXT _acme-challenge.api.example.com", BLUE, False),
                ("msg", 1, 2, "query the TXT record", GREEN, False),
                ("msg", 2, 1, "value matches", PURPLE, True),
                ("msg", 1, 0, "signed certificate, short-lived", GREEN, False),
                ("note", 0, 0, "store the keypair, renew at about\ntwo-thirds of the lifetime, repeat", YELLOW)),
               "The ACME DNS-01 challenge. The ACME client asks Let's Encrypt for a certificate for api.example.com. "
               "Let's Encrypt replies: prove it, publish this challenge value. The client creates the TXT record "
               "_acme-challenge.api.example.com in your DNS zone; Let's Encrypt queries it, the value matches, and it "
               "issues a signed, short-lived certificate. The client stores the keypair and renews at about "
               "two-thirds of the certificate's lifetime, then repeats.", step=50)


# load_balancers/load_balancer_basics.md -------------------------------------------------------------------------
def fan_out():
    w, h = 900, 420
    parts = frame(w, h, "One public address, many backends, and the dead one drops out")
    for y in (160, 220, 280):
        parts.append(f'<circle cx="80" cy="{y}" r="16" fill="url(#eball)"/>')
        parts.append(curve(f"M98,{y} C170,{y} 170,220 236,220", BLUE, wdt=2))
    parts.append(text(80, 320, "Clients", 12, TEXT, weight="bold"))
    parts.append(f'<circle cx="320" cy="220" r="80" fill="url(#glow)"/>')
    parts += box3d(250, 255, 140, 30, 70, shade(AMBER, -0.45))
    parts.append(text(330, 212, "Load balancer", 13, TEXT, weight="bold"))
    parts.append(text(320, 232, "", 1, TEXT))
    parts.append(code(320, 300, "one public IP", AMBER_LIGHT, 12))
    backends = ((130, "10.0.1.10", "healthy", GREEN, False), (220, "10.0.1.11", "healthy", GREEN, False),
                (310, "10.0.1.12", "health check failing", RED, True))
    for y, ip, st, col, dead in backends:
        parts.append(curve(f"M410,220 C500,220 500,{y} 596,{y}", col, wdt=2.5, dash="6 5" if dead else ""))
        parts.append(card(600, y - 28, 250, 56, col, 0.12 if not dead else 0.06, dash="6 4" if dead else ""))
        parts.append(code(620, y - 4, f"backend {ip}", TEXT if not dead else MUTED, 12, "start", weight="bold"))
        parts.append(text(620, y + 15, st, 11, col, "start", italic=True))
    parts.append(label(500, 336, "removed from rotation", RED, 11, italic=True, weight="bold"))
    parts.append(text(w / 2, 390, "Who's healthy? Who's next? The same two decisions on every request.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "A load balancer owns one public IP that clients connect to. It spreads traffic across backends "
               "10.0.1.10 and 10.0.1.11, both healthy. Backend 10.0.1.12 is failing its health check and is removed "
               "from rotation. Who's healthy and who's next are the same two decisions on every request.")


FIGURES = {
    "tls_basics": {"handshake.svg": handshake, "chain_of_trust.svg": chain_of_trust},
    "ssh_tunnels": {"tunnel.svg": tunnel, "forwards.svg": forwards},
    "from_url_to_endpoint": {"url_journey.svg": url_journey},
    "https_for_apis": {"termination.svg": termination, "mtls.svg": mtls},
    "reverse_proxies_and_gateways": {"front_door.svg": front_door},
    "how_dns_works": {"resolution.svg": resolution},
    "cors_explained": {"permission.svg": cors_gate, "preflight.svg": preflight},
    "certificate_management": {"acme_dns01.svg": acme},
    "load_balancer_basics": {"fan_out.svg": fan_out},
}

if __name__ == "__main__":
    for folder, figs in FIGURES.items():
        render_all(figs, IMG / folder)

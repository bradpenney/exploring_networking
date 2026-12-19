---
date: "2026-08-06 12:00"
title: "SSH Tunnels Explained: Port Forwarding and ProxyJump"
description: "An SSH tunnel is an existing SSH connection carrying other traffic. Local, remote, and dynamic forwarding, plus ProxyJump, explained from that one idea."
---

# SSH Tunnels: One Connection Carrying Another

A database is listening on `localhost` inside a private subnet, and the one approved way in is SSH to a jump host in that subnet. Opening the database to the network would widen its exposure for one engineer's afternoon of debugging. **This is what a tunnel is for:** reaching the database through the access you already hold, without opening anything new.

The word "tunnel" gets used loosely (a VPN tunnel, an SSH tunnel, a `ProxyJump` tunnel), as if each were a different kind of connection. Here, it means one thing. This article starts from the one idea underneath, applies it through four SSH (Secure Shell) flags, then covers where each forwarded port listens and how to use tunnels without creating the exposure they were meant to avoid.

## The One Idea

An SSH connection between your client and a server is already an encrypted, authenticated channel. A **tunnel** reuses that channel to carry other traffic: traffic that didn't ask to be encrypted, or traffic that has no other way to reach its destination. No second, separate connection gets opened for it.

<figure markdown>
![An SSH tunnel. Traffic from your machine, a database client, a browser or a second SSH session, rides inside an existing encrypted, authenticated SSH connection to an SSH server that can reach both sides, and continues from there to a destination you cannot reach directly. A direct connection is blocked by the firewall; the tunnel reuses the path SSH already has.](../../images/ssh_tunnels/tunnel.svg){ width="900" }
<figcaption>The firewall sees only the SSH connection it already allows.</figcaption>
</figure>

Nothing about the *traffic itself* changes. A PostgreSQL client still speaks the PostgreSQL wire protocol; a second SSH session is still SSH. What changes is the path it travels: inside a channel you already have, instead of a new one you'd otherwise need.

## Four Names for the Same Trick

SSH exposes that one idea through four flags, each solving a different shape of "I can't reach this directly." Each card says why you'd reach for it, then shows the command:

<div class="grid cards" markdown>

-   :material-arrow-left: **Local Forwarding (`-L`)**

    ---

    **Why it matters:** A remote service, made to answer on your own machine as if it were local.

    ```bash title="Reach a Remote-Only Database Locally" linenums="1"
    ssh -L 5432:localhost:5432 db-host
    ```

    Point a local client at `localhost:5432`; SSH carries the traffic to `db-host`, which connects to *its own* `localhost:5432`. The destination in the middle is resolved from the server's side, not yours.

-   :material-arrow-right: **Remote Forwarding (`-R`)**

    ---

    **Why it matters:** The reverse: a service running on *your* machine, made reachable from the remote server.

    ```bash title="Expose a Local Dev Server Remotely" linenums="1"
    ssh -R 8080:localhost:3000 remote-host
    ```

    A process on `remote-host` that connects to its own `localhost:8080` reaches your local port 3000.

-   :material-router-network: **Dynamic Forwarding (`-D`)**

    ---

    **Why it matters:** Turns the tunnel into a full SOCKS proxy (the Socket Secure protocol) instead of one fixed port: each connection names its own destination, and the remote side makes it.

    ```bash title="Open a SOCKS Proxy Through a Host" linenums="1"
    ssh -D 1080 remote-host
    ```

    Point a browser or `curl --socks5-hostname` at `localhost:1080`.

-   :material-transit-connection-variant: **ProxyJump (`-J`)**

    ---

    **Why it matters:** The traffic riding inside the tunnel is a *second SSH connection*, relayed through the first to reach a host that isn't directly reachable.

    ```bash title="Chain Through an Intermediary Host" linenums="1"
    ssh -J user@jump-host user@10.0.4.122
    ```

    [SSH Mastery](https://tools.bradpenney.io/efficiency/ssh_mastery/) on the Dev Tools site covers the config-file version (`ProxyJump`) and jump-host setup in full.

</div>

The first three carry *other protocols* through SSH. `ProxyJump` carries *more SSH* through SSH: same mechanism, one layer recursive.

## Where the Forwarded Port Listens

Every forwarding flag opens a listening port somewhere, and which machine holds it is the part people get wrong. The figure puts the three forwarding flags side by side:

<figure markdown>
![Three SSH forwarding flags side by side. With ssh -L 5432:db-internal:5432 jump-host, the port opens on your laptop at 127.0.0.1:5432; traffic rides the SSH connection to jump-host, which connects onward to db-internal:5432. With ssh -R 9000:localhost:3000 shared-host, the port opens on shared-host at 127.0.0.1:9000; a process on shared-host connects to it, and the traffic rides back through the SSH connection to localhost:3000 on your laptop. With ssh -D 1080 remote-host, a SOCKS proxy opens on your laptop at 127.0.0.1:1080, and remote-host connects onward to whatever host the client names.](../../images/ssh_tunnels/forwards.svg){ width="900" }
<figcaption>`-L` and `-D` open the port on your side; `-R` opens it on the server.</figcaption>
</figure>

By default, every one of those ports binds to the loopback address (`127.0.0.1`), so only processes on that same machine can connect. That default is a safety feature:

- **`-L` and `-D`** listen on your laptop's loopback, so nobody else on your network can use your tunnel. Prefixing an address (`-L 0.0.0.0:5432:…`) or adding `-g` opens the port to your whole network; don't, unless that is the point.
- **`-R`** listens on the *server's* loopback unless the server's `sshd_config` sets `GatewayPorts`. So `ssh -R 8080:localhost:3000 remote-host` is reachable by processes on `remote-host`, not by anyone who can reach `remote-host` over the network. Server administrators usually leave `GatewayPorts` off for exactly this reason.
- **Port numbers on your side are yours to choose.** If something already listens on local 5432, forward `-L 15432:localhost:5432` and point the client at `15432`.

## Using Tunnels Safely

A tunnel moves traffic around the network controls your organization put in place, so the first check is policy, not the command line. Tunneling through an approved jump host to a system you're authorized to reach is ordinary engineering; using a tunnel to reach something you aren't authorized to reach is the same security violation by a different route. Before opening one, confirm the access is permitted, and prefer the approved path when one exists.

Then a few habits keep a legitimate tunnel from becoming the exposure:

- **Verify the host key on first connection.** The fingerprint SSH shows the first time is the only thing proving you reached the real jump host; compare it with the one your team publishes rather than typing `yes` on reflex.
- **Use keys with a passphrase, held in `ssh-agent`.** A tunnel is only as trustworthy as the login that carries it.
- **Use `-J`, not agent forwarding (`-A`), to reach hosts behind a jump host.** With `-A`, anyone with root on the jump host can use your agent to log in as you for as long as you're connected. `-J` never exposes the agent or the key on the intermediate host.
- **Treat `-R` as publishing a service.** Whatever you forward is reachable by every process on the remote host (and the wider network if `GatewayPorts` is on), with none of your laptop's firewall in front of it.
- **Close tunnels you aren't using.** For a tunnel with no shell, `-N` skips the remote command, `-f` backgrounds SSH after authentication (so a password prompt still works), and `-o ExitOnForwardFailure=yes` makes SSH exit instead of silently running without the forward.

## Common Scenarios

Each scenario below is one flag applied to a common request:

=== ":material-database: A Database With No Public Access"

    The database only accepts connections from inside its own subnet, and that is the right design. If you're authorized to SSH into a jump host inside that subnet, local forwarding gets you a connection without changing the database's exposure:

    ```bash title="Tunnel to an Internal Database" linenums="1"
    ssh -f -N -o ExitOnForwardFailure=yes \
      -L 5432:db-internal:5432 jump-host
    psql -h localhost -p 5432
    ```

    The client believes it's talking to `localhost`. Every byte is actually crossing the SSH connection to `jump-host` first, which connects onward to `db-internal`. The hop from `jump-host` to `db-internal` is outside the tunnel, so it needs its own TLS (`sslmode=verify-full` for PostgreSQL) if the database supports it.

=== ":material-laptop: Showing Someone a Local Build"

    A teammate needs to see something running on your laptop, and it isn't deployed anywhere yet. Remote forwarding puts a port on a shared host in front of it:

    ```bash title="Expose Your Local Server Through a Shared Host" linenums="1"
    ssh -N -R 9000:localhost:3000 shared-host
    ```

    Anyone logged in to `shared-host` can now `curl localhost:9000` and see your `localhost:3000`, without you deploying anything. Close it (Ctrl+C in that terminal) when the demo ends: until then, every user and process on that host can reach your dev server.

=== ":material-incognito: Routing Traffic From a Specific Location"

    Sometimes outbound traffic has to originate from a specific network: testing what a service looks like from a particular region or office, say. Dynamic forwarding turns one SSH connection into a proxy for anything that supports SOCKS:

    ```bash title="Route curl Through a Remote Vantage Point" linenums="1"
    ssh -f -N -D 1080 remote-host
    curl --socks5-hostname localhost:1080 https://example.com/
    ```

    `--socks5-hostname` sends the *name* through the proxy, so `remote-host` does the DNS lookup too. Plain `--socks5` resolves the name on your laptop first, which defeats the point when the service answers differently by location.

## Why This Matters for Platform Work

All four flags turn the access you already hold into the access a task needs:

- **A tunnel reaches a system without widening its exposure.** When you're authorized to reach a host inside the boundary through SSH, `-L` gives you a working connection without opening the database or the service to the network, which is a smaller change than a firewall exception for one person's debugging session.
- **`-J` chains without leaving key material lying around.** A jump host that never sees your traffic in the clear, and never holds your private key or your agent, is the difference between "we hop through a jump host" and "we hop through a jump host safely." The connection to the final target is still end-to-end from your machine.
- **Dynamic forwarding is a debugging tool, not just an escape hatch.** Routing a single `curl` through `-D` to see what a service looks like from another network's vantage point is often faster than standing up test infrastructure in that location.
- **Every one of these is a normal SSH connection underneath.** Nothing here needs special server-side software, a VPN (virtual private network) client, or admin rights beyond SSH access itself, which is why it works in locked-down environments, and why the policy check above matters.

## Practice Problems

??? question "Practice Problem 1: Picking the Right Flag"

    You need to connect a local graphical database client to a PostgreSQL instance that only listens on `localhost` on a remote server. Which forwarding flag, and why?

    ??? tip "Solution"

        `-L` (local forwarding). The service exists on the *remote* side and you want it to answer locally, which is exactly what `-L` does: `ssh -L 5432:localhost:5432 remote-host` makes `localhost:5432` on your machine reach PostgreSQL on the remote box. The middle `localhost` is resolved on `remote-host`, so it means the remote machine's own loopback.

??? question "Practice Problem 2: What ProxyJump Actually Carries"

    `ssh -J jump-host target` and `ssh -L 5432:db:5432 jump-host` both use the word "tunnel." What's the difference in what's actually flowing through each one?

    ??? tip "Solution"

        In the `-L` case, the tunnel carries PostgreSQL wire-protocol traffic: a foreign protocol wrapped inside SSH. In the `-J` case, the tunnel carries a *second, independent SSH connection* to `target`: SSH inside SSH, encrypted end to end from your machine, so `jump-host` never sees the session. Same mechanism (an existing encrypted channel carrying something else), different cargo.

??? question "Practice Problem 3: The Demo Nobody Can See"

    You run `ssh -R 9000:localhost:3000 shared-host` and tell a teammate to open `http://shared-host:9000` from their laptop. The connection is refused, yet `curl localhost:9000` works when you log in to `shared-host`. What's going on, and what should you do?

    ??? tip "Solution"

        `-R` binds the forwarded port to `shared-host`'s **loopback** unless the server's `sshd_config` sets `GatewayPorts`, so only processes on `shared-host` itself can reach port 9000. Your teammate's laptop is refused because nothing listens on the network-facing address. The safe fix is to keep the default and have the teammate tunnel in too: `ssh -L 9000:localhost:9000 shared-host` from their laptop, then open `localhost:9000`. Turning on `GatewayPorts` publishes your dev server to everyone who can reach `shared-host`, a decision for that host's administrators, not a workaround to reach for.

## Key Takeaways

| Flag | Direction | Listens on (by default) | Carries |
|:-----|:----------|:------------------------|:--------|
| `-L` | Remote service → local port | Your loopback | Any TCP protocol (database, internal API) |
| `-R` | Local service → remote port | The server's loopback (unless `GatewayPorts`) | Any TCP protocol |
| `-D` | Dynamic, via SOCKS | Your loopback | Anything a SOCKS-aware client sends |
| `-J` | Chains to a further host | No port; relays a connection | A second SSH connection |

Four flags, one idea: an SSH connection is a channel, and a channel can carry more than the shell session it was opened for. Once that clicks, `-L`, `-R`, `-D`, and `-J` stop being four things to memorize and become one trick, aimed at whichever direction the problem points, with the database from the opening reached through access you already held.

## What's Next

For the config-file side of this (turning `ProxyJump` and forwards into named, reusable host entries instead of flags you retype), read [SSH Mastery](https://tools.bradpenney.io/efficiency/ssh_mastery/) on the Dev Tools site.

## Further Reading

### Official Documentation

- [`ssh_config` manual](https://man.openbsd.org/ssh_config) — `LocalForward`, `RemoteForward`, `DynamicForward`, `ProxyJump`, and `ExitOnForwardFailure` directives in full.
- [`ssh` manual](https://man.openbsd.org/ssh) — the `-L`, `-R`, `-D`, `-J`, `-N`, and `-f` flag reference.
- [`sshd_config` manual](https://man.openbsd.org/sshd_config) — `GatewayPorts`, `AllowTcpForwarding`, and the server-side controls on forwarding.

### Related Tools & Concepts

- [RFC 1928: SOCKS Protocol Version 5](https://www.rfc-editor.org/rfc/rfc1928) — what a SOCKS proxy actually does with the traffic you send it.

### Deep Dives

- [SSH Mastery](https://tools.bradpenney.io/efficiency/ssh_mastery/) — `~/.ssh/config` aliases, jump hosts, and key-based auth in practice.

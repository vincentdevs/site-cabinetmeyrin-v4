#!/usr/bin/env python3
"""Local preview of the site.

    python3 serve.py            # first free port from 8005
    python3 serve.py 8100       # first free port from 8100

Serves this folder at /site-cabinetmeyrin-v4/ (the path the pages use), on both
localhost addresses (127.0.0.1 and ::1, so "localhost" works in every browser),
skips any port that is already taken, and opens version 5 in the default browser.
Stop it with Ctrl+C.
"""
import errno, http.server, os, socket, sys, threading, webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
PREFIX = "/site-cabinetmeyrin-v4"
NO_IPV6 = {errno.EADDRNOTAVAIL, errno.EAFNOSUPPORT}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def translate_path(self, path):
        if path == PREFIX or path.startswith(PREFIX + "/"):
            path = path[len(PREFIX):] or "/"
        return super().translate_path(path)

    def log_message(self, *args):
        pass


class Server4(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET


class Server6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


def port_is_free(port):
    for family, host in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        s = None
        try:
            s = socket.socket(family, socket.SOCK_STREAM)
            s.bind((host, port))
        except OSError as e:
            if not (family == socket.AF_INET6 and e.errno in NO_IPV6):
                return False
        finally:
            if s is not None:
                s.close()
    return True


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 8005
    port = next((p for p in range(start, start + 100) if port_is_free(p)), None)
    if port is None:
        sys.exit(f"No free port between {start} and {start + 99}.")
    servers = [Server4(("127.0.0.1", port), Handler)]
    try:
        servers.append(Server6(("::1", port), Handler))
    except OSError:
        pass  # no IPv6 on this computer: 127.0.0.1 is enough
    for s in servers[1:]:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://localhost:{port}{PREFIX}/v5/"
    if start != port:
        print(f"Port {start} is taken, using {port} instead.")
    print(f"Version 5:  {url}")
    print(f"Version 4:  http://localhost:{port}{PREFIX}/v4/")
    print("Keep this window open while you look at the site. Ctrl+C to stop.")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        servers[0].serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

import socket, sys, time
def cmd(c, wait=0.3):
    s = socket.create_connection(("127.0.0.1", 10000)); s.settimeout(3)
    time.sleep(0.2); s.recv(65536)
    s.sendall((c + "\n").encode()); time.sleep(wait)
    out = b""
    try:
        while True:
            d = s.recv(65536)
            if not d: break
            out += d
            if out.endswith(b"command> "): break
    except socket.timeout: pass
    s.close()
    return out.decode(errors="replace").replace("command> ", "").strip()
if __name__ == "__main__":
    print(cmd(" ".join(sys.argv[1:]), 1))

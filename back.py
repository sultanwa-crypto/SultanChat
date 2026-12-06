import logging

logger = logging.getLogger(__name__)

try:
    import socket
    import threading
    import time

    running = False

    sock: socket.socket | None = None

    udp_sock: socket.socket | None = None

    tcp_server: socket.socket | None = None
    tcp_connection: socket.socket | None = None

    TCP_PORT = 5001

    my_ip = None

    callbacks = {}  # list of functions
    online_users = {}

    name = ""
    udp_broadcast = ""


    def set_callback(event, new_function):
        if event in callbacks:
            callbacks[event].append(new_function)
        else:
            callbacks[event] = [new_function]


    def trigger_event(event, data):
        if event in callbacks:
            for new_function in callbacks[event]:
                new_function(data)


    def set_name(new_name):
        global name
        name = new_name
        global udp_broadcast
        udp_broadcast = "UDP_BROADCAST | " + name


    def get_peer_name(ip_address):
        deadline = time.monotonic() + 2

        while running and time.monotonic() < deadline:
            for user_info in online_users.values():
                if user_info["ip"] == ip_address:
                    return user_info["name"]

            time.sleep(0.05)

        return "Unknown"


    def get_local_ip():
        ip_probe = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM,
        )

        try:
            ip_probe.connect(("8.8.8.8", 80))
            return ip_probe.getsockname()[0]

        except Exception:
            logging.exception("\nback.py error")
            raise
        finally:
            ip_probe.close()


    def start():
        global sock, running, udp_sock, tcp_server, my_ip

        if running:
            return

        try:
            sock = socket.socket()

            udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            udp_sock.bind(("", 5000))
            udp_sock.settimeout(0.5)

            tcp_server = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )
            tcp_server.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_REUSEADDR,
                1
            )
            tcp_server.bind(("", TCP_PORT))
            tcp_server.listen(1)

            my_ip = get_local_ip()
            running = True
        except Exception:
            for connection in (sock, udp_sock, tcp_server):
                if connection is not None:
                    try:
                        connection.close()
                    except OSError:
                        pass
            sock = None
            udp_sock = None
            tcp_server = None
            raise

        threading.Thread(target=receive_udp, daemon=True).start()

        threading.Thread(target=send_heartbeat, daemon=True).start()

        threading.Thread(target=accept_connection, daemon=True).start()

        trigger_event("start", "started")


    def accept_connection():
        global tcp_connection

        while running:
            try:
                tcp_connection, address = tcp_server.accept()
                tcp_connection.settimeout(None)
                ip = address[0]

                peer_name = get_peer_name(ip)

                trigger_event(
                    "tcp_connected",
                    (peer_name, ip)
                )

                receive_message(peer_name, ip)

            except OSError as error:
                if running:
                    logger.exception("TCP accept error")
                    trigger_event("error", error)


    def receive_message(peer_name, ip):
        if tcp_connection is None:
            return

        if peer_name == "Unknown":
            peer_name = get_peer_name(ip)

        message_buffer = ""

        try:
            while running:
                data = tcp_connection.recv(4096)

                if not data:
                    break

                message_buffer += data.decode("utf-8", errors="replace")

                while "\n" in message_buffer:
                    message, message_buffer = message_buffer.split("\n", 1)
                    message = message.rstrip("\r")

                    if message:
                        trigger_event(
                            "message",
                            (peer_name, ip, message)
                        )

            if message_buffer and running:
                trigger_event(
                    "message",
                    (peer_name, ip, message_buffer)
                )

        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass

        except Exception as error:
            if running:
                logger.exception("back.py TCP error")
                trigger_event("error", error)

        else:
            if running:
                trigger_event("user_offline", peer_name)


    def send_message(message):
        if not running or tcp_connection is None:
            raise ConnectionError("No TCP connection is available.")

        tcp_connection.sendall(
            (message + "\n").encode("utf-8")
        )


    def connect_to_peer(ip_address):
        global tcp_connection

        tcp_connection = socket.create_connection(
            (ip_address, TCP_PORT),
            timeout=4
        )

        tcp_connection.settimeout(None)

        peer_name = get_peer_name(ip_address)

        trigger_event(
            "tcp_connected",
            (peer_name, ip_address)
        )

        threading.Thread(
            target=receive_message,
            args=(peer_name, ip_address),
            daemon=True,
        ).start()

    def end():
        global running, sock, udp_sock, tcp_server, tcp_connection
        running = False

        for connection in (sock, udp_sock, tcp_server, tcp_connection):
            if connection is not None:
                try:
                    connection.close()
                except OSError:
                    pass

        sock = None
        udp_sock = None
        tcp_server = None
        tcp_connection = None

        trigger_event("stop", "\nstopped")


    def receive_udp():
        while running:
            try:
                data, address = udp_sock.recvfrom(1024)

            except socket.timeout:
                pass

            except OSError as error:
                if running:
                    logger.exception("back.py UDP receive error")
                    trigger_event("error", error)
                break

            else:
                try:
                    name_udp = data.decode().split("|")[1].strip()
                    ip = address[0]
                    if ip != my_ip:
                        is_new = (name_udp, ip) not in online_users
                        online_users[name_udp, ip] = {
                            "name": name_udp,
                            "ip": ip,
                            "last_seen": time.time()
                        }

                        if is_new:
                            trigger_event("user", name_udp)
                            if my_ip < ip:
                                try:
                                    connect_to_peer(ip)
                                except Exception as e:
                                    logger.exception("back.py error")
                                    trigger_event("error", e)

                except Exception as error:
                    logger.exception("back.py UDP packet error")
                    trigger_event("error", error)
                try:

                    for user_key, user_info in list(online_users.items()):
                        if time.time() - user_info["last_seen"] > 2:
                            trigger_event("user_offline", user_info["name"])
                            online_users.pop(user_key)

                except Exception as error:
                    logger.exception("back.py user cleanup error")
                    trigger_event("error", error)


    def send_heartbeat():
        try:
            while running:
                udp_sock.sendto(udp_broadcast.encode(), ("255.255.255.255", 5000))
                time.sleep(0.5)
        except OSError as error:
            if running:
                logger.exception("back.py heartbeat error")
                trigger_event("error", error)

except Exception as r:
    logger.exception("back.py error")

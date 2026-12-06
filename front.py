import logging
import pathlib
import tkinter as tk
import traceback

back = None
update_process = None
error_window = None
error_codes = []
error_ui_started = False
error_lock = None

try:
    import subprocess
    import os
    import sys
    import threading

    logging.basicConfig(
        filename="error.log",
        filemode="w",
        level=logging.ERROR,
    )

    import back
    import updater

    error_lock = threading.Lock()

    ans = 0


    def user_offline(username):
        print(username + " disconnected.")


    back.set_callback("user_offline", user_offline)


    def receive_user(username):
        print(username + " is online.")


    back.set_callback("user", receive_user)


    def receive_message(message_data):
        peer_name, ip, received_message = message_data
        print(f"{peer_name} ({ip}): {received_message}")


    def tcp_connected(connection_data):
        peer_name, ip = connection_data
        print(f"TCP connected to {peer_name} ({ip})")


    back.set_callback("message", receive_message)
    back.set_callback("tcp_connected", tcp_connected)


    def start(string):
        print(string)


    back.set_callback("start", start)


    def stop(string):
        print(string)


    back.set_callback("stop", stop)


    def handle_error(exception):
        global error_window, error_ui_started

        traceback_frames = traceback.extract_tb(exception.__traceback__)
        if traceback_frames:
            last_frame = traceback_frames[-1]
        else:
            last_frame = None
        file_name = pathlib.Path(last_frame.filename).stem if last_frame else "unknown"
        exception_name = type(exception).__name__
        if last_frame is None:
            error_code = f"{file_name}-{exception_name}"
        else:
            character = last_frame.colno or 0
            error_code = f"{file_name}-{exception_name}-{last_frame.lineno}-{character}"

        with error_lock:
            error_codes.append(error_code)

        if back.running:
            back.end()

        with error_lock:
            if error_ui_started:
                return
            error_ui_started = True

        threading.Thread(target=show_error_window, daemon=False).start()


    def show_error_window():
        global error_window
        error_window = tk.Tk()
        error_window.title("SultanChat Error")
        error_window.geometry("420x300")

        tk.Label(
            error_window,
            text="SultanChat ran into a problem.\nSorry about that.",
            font=("Segoe UI", 14),
            justify="center",
        ).pack(padx=15, pady=15)

        errors_label = tk.Label(
            error_window,
            font=("Cascadia Mono", 10),
            justify="left",
            anchor="w",
        )
        errors_label.pack(padx=15, pady=5)

        def refresh_errors():
            with error_lock:
                current_errors = list(error_codes)
            errors_label.config(text="Error(s):\n" + "\n".join(current_errors))
            error_window.after(100, refresh_errors)

        def copy_error_codes():
            with error_lock:
                current_errors = list(error_codes)
            error_window.clipboard_clear()
            error_window.clipboard_append("\n".join(current_errors))
            error_window.update()
            copied_label.config(text="Copied!")
            error_window.after(1500, lambda: copied_label.config(text=""))

        tk.Button(
            error_window,
            text="Copy Error",
            command=copy_error_codes,
            font=("Segoe UI", 10),
        ).pack(pady=10)

        copied_label = tk.Label(error_window, text="", font=("Segoe UI", 10))
        copied_label.pack(pady=10)

        refresh_errors()
        error_window.mainloop()


    back.set_callback("error", handle_error)
    updater.set_callback("error", handle_error)

    def check_for_update():
        update_url, version = updater.detect_update()

        if update_url:
            app_dir = os.path.dirname(os.path.abspath(__file__))

            if back.running:
                back.end()

            subprocess.Popen(
                [
                    sys.executable,
                    os.path.join(app_dir, "updater_ui.py"),
                    update_url,
                    version,
                ],
                cwd=app_dir,
            )

            getattr(os, "_exit")(0)


    threading.Thread(target=check_for_update, daemon=True).start()

    print(f"------------Menu System------------ \n"
          "1: Start\n"
          "2: End\n"
          "3: Send Message\n")

    try:
        name = input("name? \n")
        back.set_name(name)

    except KeyboardInterrupt:
        back.end()
        sys.exit()

    while True:

        try:
            ans = int(input("Choice:"))

        except ValueError:
            print("invalid command")
            continue

        except KeyboardInterrupt:
            back.end()
            break

        if ans == 1:

            if not back.running:
                try:
                    back.start()
                except Exception as error:
                    logging.exception("front.py start error")
                    handle_error(error)
            else:
                print("Already running")

        elif ans == 2:

            if back.running:
                back.end()
                break
            else:
                print("Start First")

        elif ans == 3:
            if not back.running:
                print("Start First")
                continue

            while True:
                message = input("Message (/back to return): ")

                if message == "/back":
                    break

                try:
                    back.send_message(message)

                except Exception as e:
                    logging.exception("front.py send error")
                    back.trigger_event("error", e)
                    break

        else:
            print("invalid command")

except KeyboardInterrupt:
    print("SultanChat stopped.")
    if back is not None and back.running:
        back.end()

except Exception as error:
    logging.exception("Unexpected crash")

finally:
    if back is not None and back.running:
        back.end()

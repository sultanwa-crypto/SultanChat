import logging
import pathlib
import tkinter as tk
import traceback

back = None
update_process = None
error_window = None
error_codes = []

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

    ans = 0


    def user_offline(username):
        print(username + " disconnected.")


    back.set_callback("user_offline", user_offline)


    def receive_user(username):
        print(username + " is online.")


    back.set_callback("user", receive_user)


    def start(string):
        print(string)


    back.set_callback("start", start)


    def stop(string):
        print(string)


    back.set_callback("stop", stop)


    def handle_error(exception):
        global error_window

        last_frame = traceback.extract_tb(exception.__traceback__)[-1]
        file_name = pathlib.Path(last_frame.filename).stem
        exception_name = type(exception).__name__
        character = last_frame.colno or 0
        error_code = f"{file_name}-{exception_name}-{last_frame.lineno}-{character}"
        error_codes.append(error_code)

        if back.running:
            back.end()

        if error_window is not None:
            return

        error_window = tk.Tk()
        error_window.title("SultanChat Error")
        error_window.geometry("420x300")

        tk.Label(
            error_window,
            text="SultanChat ran into a problem.\nSorry about that.",
            font=("Segoe UI", 14),
            justify="center",
        ).pack(padx=15, pady=15)

        tk.Label(
            error_window,
            text="Error(s):\n" + "\n".join(error_codes),
            font=("Cascadia Mono", 10),
            justify="left",
            anchor="w",
        ).pack(padx=15, pady=5)

        def copy_error_codes():
            error_window.clipboard_clear()
            error_window.clipboard_append("\n".join(error_codes))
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

    print("------------Menu System------------ \n"
          "1: Start                    "
          "2: End")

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
                back.start()
            else:
                print("Already running")

        elif ans == 2:

            if back.running:
                back.end()
                break
            else:
                print("Start First")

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

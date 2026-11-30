import logging

back = None
ans = 0

try:
    import subprocess
    import os
    import sys

    logging.basicConfig(
        filename="error.log",
        filemode="w",
        level=logging.ERROR,
    )

    import back
    import updater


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

    update_url, version = updater.detect_update()

    if update_url:
        app_dir = os.path.dirname(os.path.abspath(__file__))

        process = subprocess.Popen([
            sys.executable,
            os.path.join(app_dir, "updater_ui.py"),
            update_url,
            version
        ], cwd=app_dir)

        sys.exit()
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


except Exception:
    logging.exception("front.py crash on startup")

finally:
    if back is not None and back.running:
        back.end()

import logging
from typing import Literal

logging.basicConfig(
    filename="error.log",
    filemode="a",
    level=logging.ERROR,
)

logger = logging.getLogger(__name__)

window_font = "Sans"
theme = "xpnative"
bar_type: Literal["determinate", "indeterminate"] = "indeterminate"

font_size = 12
window_size = \
    (400,  # min_x
     200,  # min_y
     400,  # max_x
     200)  # max_y
bar_length = 300
bar_freq = 3

try:
    import updater
    import tkinter as tk
    from tkinter import ttk
    import threading
    import sys
    import queue

    root = tk.Tk()
    updates = queue.Queue()
    status = tk.StringVar(value="Starting Update...")


    def show_window(update_url, update_version):
        font = (window_font, font_size)

        root.title("SultanChat Updater")
        root.geometry("400x200")
        root.minsize(window_size[0], window_size[1])
        root.maxsize(window_size[2], window_size[3])

        label = tk.Label(root, textvariable=status, font=font)
        label.pack()

        style = ttk.Style()
        style.theme_use(theme)

        progress = ttk.Progressbar(
            root,
            length=bar_length,
            mode=bar_type,
            maximum=100
        )
        progress.pack(pady=20)

        progress.start(bar_freq)

        threading.Thread(
            target=updater.download_update,
            args=(update_url, update_version),
            daemon=False
        ).start()


    def update_status(message):
        updates.put(message)


    def process_updates():
        while True:
            try:
                message = updates.get_nowait()
            except queue.Empty:
                break

            status.set(str(message))

            if message == "Update completed!":
                root.after(1500, root.destroy)

        root.after(100, process_updates)


    for event in ("download", "finished", "error"):
        updater.set_callback(event, update_status)

    try:
        zip_url = sys.argv[1]
        version = sys.argv[2]
    except Exception as e:
        logger.exception("updater_ui.py error")
        updater.trigger_event("error", e)
    else:

        show_window(zip_url, version)

        root.after(100, process_updates)
        root.mainloop()

except Exception as r:
    logger.exception("updater_ui.py error on startup")
    updater.trigger_event("error", r)

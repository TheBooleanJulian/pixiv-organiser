"""
gui.py – Desktop applet entry point.

Runs the Flask backend (server/app.py) on a local port in a background
thread and opens it in a native window via pywebview. Falls back to
printing the URL if pywebview / a display isn't available, so it can
still be used from a plain browser.

Run:  python gui.py
"""

import threading

from werkzeug.serving import make_server

from server.app import create_app

HOST = "127.0.0.1"
PORT = 5175


class ServerThread(threading.Thread):
    def __init__(self, app):
        super().__init__(daemon=True)
        self.server = make_server(HOST, PORT, app)

    def run(self):
        self.server.serve_forever()

    def stop(self):
        self.server.shutdown()


def main():
    server_thread = ServerThread(create_app())
    server_thread.start()

    url = f"http://{HOST}:{PORT}/"

    try:
        import webview
    except ImportError:
        print(f"pywebview not installed — open {url} in your browser.")
        server_thread.join()
        return

    window = webview.create_window("pixiv-organiser", url, width=1200, height=800, min_size=(900, 600))
    webview.start()
    server_thread.stop()


if __name__ == "__main__":
    main()

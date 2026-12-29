import json
import queue
import socket
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from collections import Counter

PORT_DEFAULT = 5000
BUFFER_SIZE = 4096

# Approximate English letter frequencies, A through Z.
ENGLISH_FREQ = [
    0.08167, 0.01492, 0.02782, 0.04253, 0.12702, 0.02228,
    0.02015, 0.06094, 0.06966, 0.00153, 0.00772, 0.04025,
    0.02406, 0.06749, 0.07507, 0.01929, 0.00095, 0.05987,
    0.06327, 0.09056, 0.02758, 0.00978, 0.02360, 0.00150,
    0.01974, 0.00074
]


def caesar_encrypt(text, shift):
    """Shift letters forward; preserve case, spaces, punctuation, and digits."""
    result = []
    shift = int(shift) % 26
    for char in text:
        if "A" <= char <= "Z":
            result.append(chr((ord(char) - ord("A") + shift) % 26 + ord("A")))
        elif "a" <= char <= "z":
            result.append(chr((ord(char) - ord("a") + shift) % 26 + ord("a")))
        else:
            result.append(char)
    return "".join(result)


def caesar_decrypt(text, shift):
    """Decrypt by shifting letters backward."""
    return caesar_encrypt(text, -int(shift))


def frequency_analysis(ciphertext):
    """Count letters and rank all possible shifts using English letter frequencies."""
    letters = [c.upper() for c in ciphertext if c.isalpha() and c.isascii()]
    counts = Counter(letters)
    total = len(letters)

    if total == 0:
        return counts, [], None

    ranked = []
    for key in range(26):
        plaintext = caesar_decrypt(ciphertext, key)
        plain_letters = [c.upper() for c in plaintext if c.isalpha() and c.isascii()]
        plain_counts = Counter(plain_letters)
        n = len(plain_letters)

        # Chi-square: smaller scores indicate a closer match to English frequencies.
        chi_square = 0.0
        for index, expected_frequency in enumerate(ENGLISH_FREQ):
            letter = chr(ord("A") + index)
            expected = n * expected_frequency
            observed = plain_counts.get(letter, 0)
            if expected > 0:
                chi_square += (observed - expected) ** 2 / expected

        ranked.append((chi_square, key, plaintext))

    ranked.sort(key=lambda item: item[0])
    return counts, ranked, total


class CaesarChatApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Caesar Cipher Chat with Frequency Analysis")
        self.root.geometry("900x700")
        self.root.minsize(760, 600)

        self.events = queue.Queue()
        self.connection = None
        self.connection_lock = threading.Lock()
        self.server_socket = None
        self.running = True
        self.received_messages = []
        self.sent_messages = []

        self.name_var = tk.StringVar(value="User")
        self.role_var = tk.StringVar(value="Client")
        self.host_var = tk.StringVar(value="")
        self.port_var = tk.StringVar(value=str(PORT_DEFAULT))
        self.key_var = tk.StringVar(value="3")
        self.status_var = tk.StringVar(value="Not connected")

        self._build_gui()
        self.root.after(100, self._process_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    def _build_gui(self):
        outer = ttk.Frame(self.root, padding=12)
        outer.pack(fill="both", expand=True)

        ttk.Label(
            outer, text="Caesar Cipher Chat",
            font=("Segoe UI", 18, "bold")
        ).pack(anchor="w")
        ttk.Label(
            outer,
            text="Encrypted messaging over Wi-Fi • Educational demo",
        ).pack(anchor="w", pady=(0, 10))

        connection_frame = ttk.LabelFrame(outer, text="Connection settings", padding=10)
        connection_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(connection_frame, text="Your name").grid(row=0, column=0, sticky="w")
        ttk.Entry(connection_frame, textvariable=self.name_var, width=15).grid(
            row=0, column=1, padx=(5, 14), sticky="w"
        )
        ttk.Label(connection_frame, text="Role").grid(row=0, column=2, sticky="w")
        role_box = ttk.Combobox(
            connection_frame, textvariable=self.role_var,
            values=("Server", "Client"), state="readonly", width=10
        )
        role_box.grid(row=0, column=3, padx=(5, 14), sticky="w")
        role_box.bind("<<ComboboxSelected>>", self._role_changed)

        ttk.Label(connection_frame, text="Server IP").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(connection_frame, textvariable=self.host_var, width=18).grid(
            row=1, column=1, padx=(5, 14), sticky="w", pady=(8, 0)
        )
        ttk.Label(connection_frame, text="Port").grid(row=1, column=2, sticky="w", pady=(8, 0))
        ttk.Entry(connection_frame, textvariable=self.port_var, width=12).grid(
            row=1, column=3, padx=(5, 14), sticky="w", pady=(8, 0)
        )

        self.connect_button = ttk.Button(
            connection_frame, text="Start Server", command=self.start_connection
        )
        self.connect_button.grid(row=0, column=4, rowspan=2, padx=8, sticky="ns")
        ttk.Label(connection_frame, textvariable=self.status_var).grid(
            row=2, column=0, columnspan=5, sticky="w", pady=(8, 0)
        )
        self._role_changed()

        key_frame = ttk.Frame(outer)
        key_frame.pack(fill="x", pady=(0, 8))
        ttk.Label(key_frame, text="Caesar shift key (0–25):").pack(side="left")
        ttk.Spinbox(key_frame, from_=0, to=25, textvariable=self.key_var, width=5).pack(
            side="left", padx=8
        )
        ttk.Label(
            key_frame,
            text="Both users must agree on the same key. The key is not sent over the network.",
        ).pack(side="left")

        chat_frame = ttk.LabelFrame(outer, text="Chat history (sent messages are shown as ciphertext)", padding=8)
        chat_frame.pack(fill="both", expand=True)
        self.chat_text = tk.Text(chat_frame, wrap="word", height=18, state="disabled")
        scrollbar = ttk.Scrollbar(chat_frame, orient="vertical", command=self.chat_text.yview)
        self.chat_text.configure(yscrollcommand=scrollbar.set)
        self.chat_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        message_frame = ttk.LabelFrame(outer, text="Write a message", padding=8)
        message_frame.pack(fill="x", pady=(10, 0))
        self.message_entry = tk.Text(message_frame, height=3, wrap="word")
        self.message_entry.pack(fill="x", expand=True)
        button_row = ttk.Frame(message_frame)
        button_row.pack(fill="x", pady=(8, 0))
        ttk.Button(button_row, text="Encrypt & Send", command=self.send_message).pack(side="left")
        ttk.Button(button_row, text="Decrypt Selected / Latest", command=self.decrypt_message).pack(
            side="left", padx=8
        )
        ttk.Button(button_row, text="Frequency Analysis", command=self.analyze_message).pack(side="left")
        ttk.Button(button_row, text="Clear Message Box", command=self.clear_message_box).pack(
            side="right"
        )

        self.analysis_var = tk.StringVar(value="Frequency analysis results will appear here.")
        analysis_frame = ttk.LabelFrame(outer, text="Frequency analysis", padding=8)
        analysis_frame.pack(fill="x", pady=(10, 0))
        ttk.Label(
            analysis_frame, textvariable=self.analysis_var, wraplength=830, justify="left"
        ).pack(anchor="w")

    def _role_changed(self, _event=None):
        if self.role_var.get() == "Server":
            self.connect_button.configure(text="Start Server")
        else:
            self.connect_button.configure(text="Connect to Server")

    def _get_key(self):
        try:
            key = int(self.key_var.get())
            if not 0 <= key <= 25:
                raise ValueError
            return key
        except ValueError:
            messagebox.showerror("Invalid key", "Enter an integer shift key from 0 to 25.")
            return None

    def start_connection(self):
        if self.connection is not None:
            messagebox.showinfo("Connection", "You are already connected.")
            return

        try:
            port = int(self.port_var.get())
            if not 1 <= port <= 65535:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid port", "Enter a port between 1 and 65535.")
            return

        self.connect_button.configure(state="disabled")
        if self.role_var.get() == "Server":
            threading.Thread(target=self._server_worker, args=(port,), daemon=True).start()
        else:
            host = self.host_var.get().strip()
            if not host:
                self.connect_button.configure(state="normal")
                messagebox.showerror("Server IP required", "Enter the server computer's local IP address.")
                return
            threading.Thread(target=self._client_worker, args=(host, port), daemon=True).start()

    def _server_worker(self, port):
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("0.0.0.0", port))
            server.listen(1)
            self.server_socket = server
            self.events.put(("status", f"Server listening on port {port}; waiting for a client..."))
            while self.running:
                try:
                    conn, address = server.accept()
                except OSError:
                    break
                with self.connection_lock:
                    if self.connection is not None:
                        conn.close()
                        continue
                    self.connection = conn
                self.events.put(("status", f"Connected to {address[0]}:{address[1]}"))
                self._read_messages(conn)
                with self.connection_lock:
                    if self.connection is conn:
                        self.connection = None
                self.events.put(("status", "Client disconnected. Waiting for another client..."))
        except OSError as exc:
            self.events.put(("error", f"Could not start server: {exc}"))
        finally:
            self.events.put(("connection_button", None))

    def _client_worker(self, host, port):
        try:
            conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            conn.settimeout(8)
            conn.connect((host, port))
            conn.settimeout(None)
            with self.connection_lock:
                self.connection = conn
            self.events.put(("status", f"Connected to server {host}:{port}"))
            self._read_messages(conn)
        except OSError as exc:
            self.events.put(("error", f"Could not connect: {exc}"))
        finally:
            with self.connection_lock:
                conn = self.connection if "conn" in locals() else None
                self.connection = None
            if conn:
                try:
                    conn.close()
                except OSError:
                    pass
            self.events.put(("status", "Disconnected"))
            self.events.put(("connection_button", None))

    def _read_messages(self, conn):
        buffer = b""
        try:
            while self.running:
                chunk = conn.recv(BUFFER_SIZE)
                if not chunk:
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    if not line:
                        continue
                    try:
                        packet = json.loads(line.decode("utf-8"))
                        if packet.get("type") == "message":
                            self.events.put(("message", packet))
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        self.events.put(("status", "Received an invalid data packet."))
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def send_message(self):
        key = self._get_key()
        if key is None:
            return
        plaintext = self.message_entry.get("1.0", "end-1c").strip()
        if not plaintext:
            messagebox.showwarning("Empty message", "Type a message before sending.")
            return

        with self.connection_lock:
            conn = self.connection
        if conn is None:
            messagebox.showerror("Not connected", "Start the server or connect to a server first.")
            return

        ciphertext = caesar_encrypt(plaintext, key)
        packet = {
            "type": "message",
            "sender": self.name_var.get().strip() or "User",
            "ciphertext": ciphertext
        }
        try:
            data = (json.dumps(packet, ensure_ascii=False) + "\n").encode("utf-8")
            conn.sendall(data)
            self._append_chat(f"You → ciphertext: {ciphertext}")
            self.sent_messages.append(ciphertext)
            self.message_entry.delete("1.0", "end")
        except OSError as exc:
            messagebox.showerror("Send failed", f"Could not send message: {exc}")

    def decrypt_message(self):
        key = self._get_key()
        if key is None:
            return
        ciphertext = self._selected_or_latest_ciphertext()
        if ciphertext is None:
            messagebox.showinfo("No message", "Select a received ciphertext in the chat or receive a message first.")
            return
        plaintext = caesar_decrypt(ciphertext, key)
        self._append_chat(f"Decrypted with key {key}: {plaintext}")

    def _selected_or_latest_ciphertext(self):
        try:
            selection = self.chat_text.get("sel.first", "sel.last").strip()
            # Accept selected ciphertext only if the user selected a line containing it.
            for line in reversed(self.received_messages + self.sent_messages):
                if selection and selection in line:
                    return line
        except tk.TclError:
            pass
        if self.received_messages:
            return self.received_messages[-1]
        if self.sent_messages:
            return self.sent_messages[-1]
        return None

    def analyze_message(self):
        ciphertext = self._selected_or_latest_ciphertext()
        if ciphertext is None:
            # If no chat message is available, analyze text currently in the message box.
            ciphertext = self.message_entry.get("1.0", "end-1c").strip()
        if not ciphertext:
            messagebox.showinfo("No text", "Select a ciphertext or type/paste one into the message box.")
            return

        counts, ranked, total = frequency_analysis(ciphertext)
        if total is None:
            self.analysis_var.set("No English letters were found to analyze.")
            return

        common = ", ".join(f"{letter}: {count}" for letter, count in counts.most_common(8))
        best_score, best_key, best_plaintext = ranked[0]
        alternatives = " | ".join(
            f"key {key}: {plaintext[:45]}" for _, key, plaintext in ranked[:3]
        )
        self.analysis_var.set(
            f"Letter counts ({total} letters): {common}\n"
            f"Best estimated key: {best_key}  |  Estimated plaintext: {best_plaintext}\n"
            f"Other candidates: {alternatives}\n"
            "Note: frequency analysis is only an estimate; short messages may produce the wrong key."
        )

    def clear_message_box(self):
        self.message_entry.delete("1.0", "end")

    def _append_chat(self, line):
        self.chat_text.configure(state="normal")
        self.chat_text.insert("end", line + "\n\n")
        self.chat_text.see("end")
        self.chat_text.configure(state="disabled")

    def _process_events(self):
        try:
            while True:
                event, payload = self.events.get_nowait()
                if event == "status":
                    self.status_var.set(payload)
                elif event == "error":
                    self.status_var.set(payload)
                    messagebox.showerror("Connection error", payload)
                elif event == "connection_button":
                    self.connect_button.configure(state="normal")
                elif event == "message":
                    sender = payload.get("sender", "Peer")
                    ciphertext = payload.get("ciphertext", "")
                    self.received_messages.append(ciphertext)
                    self._append_chat(f"{sender} → received ciphertext: {ciphertext}")
        except queue.Empty:
            pass
        if self.running:
            self.root.after(100, self._process_events)

    def close_app(self):
        self.running = False
        with self.connection_lock:
            conn = self.connection
            self.connection = None
        if conn:
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                conn.close()
            except OSError:
                pass
        if self.server_socket:
            try:
                self.server_socket.close()
            except OSError:
                pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = CaesarChatApp(root)
    root.mainloop()

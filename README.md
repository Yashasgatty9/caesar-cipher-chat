# Caesar Cipher Chat

A real-time, two-way desktop messaging application built using Python, Tkinter, and TCP Socket Programming. The application demonstrates classical cryptography through Caesar Cipher encryption and decryption over a local network.

## Features

- Real-time, bidirectional messaging
- Caesar Cipher encryption and decryption
- Configurable shift key (0–25)
- Client-server architecture
- Local network communication over Wi-Fi
- Interactive graphical user interface
- Multithreading for responsive communication
- Input validation and exception handling

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Core application development |
| Tkinter | Graphical user interface |
| Socket Programming | TCP-based network communication |
| Threading | Concurrent operations |
| JSON | Message serialization and transmission |
| Queue | Thread-safe event handling |

## Installation

### Prerequisites

- Python 3.x with Tkinter
- Two devices connected to the same local network or two application instances on a single device

### Clone the Repository

```bash
git clone https://github.com/Yashasgatty9/caesar-cipher-chat.git
```

### Navigate to the Project Directory

```bash
cd caesar-cipher-chat
```

### Run the Application

```bash
python "caesar_cipher_chat(1).py"
```

The application uses Python standard library modules and requires no additional pip packages.

## Usage

### Server Configuration

1. Launch the application.
2. Enter a username.
3. Select the **Server** role.
4. Set the port number to `5000`.
5. Configure the Caesar shift key.
6. Click **Start Server**.

### Client Configuration

1. Connect to the same local network.
2. Launch the application.
3. Enter a username.
4. Select the **Client** role.
5. Enter the server's local IP address.
6. Configure the same port number and shift key.
7. Click **Connect to Server**.

Once connected, both users can exchange messages using **Encrypt & Send** and **Decrypt Selected / Latest**.

For testing on a single computer, launch two application instances and use `127.0.0.1` as the server IP address.

## System Architecture

```mermaid
flowchart TD
    A[Sender] --> B[Caesar Cipher Encryption]
    B --> C[Ciphertext]
    C --> D[TCP Socket Communication]
    D --> E[Receiver]
    E --> F[Caesar Cipher Decryption]
    F --> G[Original Message]
```

## Implementation Details

### Encryption and Decryption

The Caesar Cipher is a substitution technique that shifts each alphabetical character by a predefined number of positions.

| Parameter | Value |
|-----------|-------|
| Original Message | HELLO |
| Shift Key | 3 |
| Encrypted Message | KHOOR |
| Decrypted Message | HELLO |

The implementation preserves character case, spaces, numerical values, and special characters.

### Network Communication

The application establishes a TCP connection between the server and client. Messages are serialized into JSON format before transmission. The shift key is configured independently by both users and is never transmitted over the network.

### Multithreading

Background threads manage network connections and incoming messages, allowing the graphical interface to remain responsive during communication.

## Limitations

- Supports one active client connection at a time.
- Requires network connectivity between devices.
- Chat history is maintained only during the application session.
- Caesar Cipher provides limited security and is intended for educational demonstrations.

## Future Enhancements

- Multi-user communication
- User authentication and authorization
- Persistent message storage
- File-sharing capabilities
- Integration of modern encryption protocols
- Enhanced user interface

## Author

**Yashas Gatty**

GitHub: [Yashasgatty9](https://github.com/Yashasgatty9)

---

Developed to demonstrate the practical integration of classical cryptography, computer networking, and concurrent programming.

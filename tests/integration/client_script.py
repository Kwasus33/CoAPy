import socket

HOST = "127.0.0.1"
PORT = 5683

def run_client() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        print(f"Sending packets to {HOST}:{PORT}...")

        text_message: bytes = b"Hello CoAP Server!"
        sock.sendto(text_message, (HOST, PORT))
        print("-> Sent text message")

        fake_coap_packet: bytes = b'\x40\x01\x12\x34'
        sock.sendto(fake_coap_packet, (HOST, PORT))
        print("-> Sent fake CoAP packet")

if __name__ == "__main__":
    run_client()

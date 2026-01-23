import socket

from src.datagram.codec import CoAPCodec, CoAPMessage, CoAPHeaderInfo, CoAPType
from src.utils.constant import COAP_PORT, LOCALHOST


def test_con_ack():
    print("--- SCENARIUSZ 1: CON -> ACK ---")
    server_address = (LOCALHOST, COAP_PORT)
    codec = CoAPCodec()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.0)

    # Budujemy wiadomość CON (Confirmable)
    msg_id = 0x1111
    token = b'\x01'
    header = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=len(token))
    # GET /sensors/temp
    msg = CoAPMessage(header_info=header, code=1, message_id=msg_id, token=token, options={11: [b"temp"]})

    data = codec.encode(msg)

    try:
        sock.sendto(data, server_address)
        response_data, _ = sock.recvfrom(1024)
        response = codec.decode(response_data)

        print(f"Wysłano: Typ=CON (0), ID={msg_id}")
        print(f"Odebrano: {response}")

        # Weryfikacja: Typ odpowiedzi musi być ACK (2)
        if response.header_info.message_type == CoAPType.ACK:
            print("[SUKCES] Otrzymano potwierdzenie ACK.")
        else:
            print(f"[BŁĄD] Oczekiwano ACK, otrzymano: {response.header_info.message_type}")

    except Exception as e:
        print(f"[BŁĄD] {e}")
    finally:
        sock.close()


if __name__ == "__main__":
    test_con_ack()

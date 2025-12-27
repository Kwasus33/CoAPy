from server.server import CoAPServer

def main():
    print("Hello from coap-protocol-implementation!")
    server = CoAPServer()
    server.start()


if __name__ == "__main__":
    main()

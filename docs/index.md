# CoAPy Server

Welcome to the technical documentation for **CoAPy Server** – a custom Python implementation of the Constrained Application Protocol (CoAP) defined in [RFC 7252](https://datatracker.ietf.org/doc/html/rfc7252).

CoAPy Server is built for modularity and asynchronous performance, providing full control over the binary layer without relying on external protocol libraries.

---

## Quick Start

### A. Using Docker

- add temporary PYTHONPATH of your local project in terminal session
  ```bash
  export PYTHONPATH="{project-local-dir}/coap-protocol-implementation:$PYTHONPATH"
  ```
- Build docker image and run the server in the background:
  ```bash
  make docker-build
  make docker-run
  ```
- Access to server's logs:
  ```bash
  docker logs -f coapy-server_inst
  ```

### B. Local Execution

- Local direct server's launch:
  ```bash
  make run
  ```

### C. Tests

Both unit tests and test clients are handled by `Makefile`.

- Running tests:
  ```bash
  make test
  ```
- Running test clients sequence:

  ```bash
  make run-client
  ```

## System Architecture

The system consists of five main modules working within an asynchronous model:

1. **UDP Server:** Manages asynchronous socket lifecycles while handling system signals. Primary network entry point. Transmits and receves raw datagrams.
2. **Codec:** Dedicated to both encoding and decoding CoAP packets in accordance to the RFC 7252.
3. **Router:** Parses incoming data to map requests to their handlers. Central navigation point, ensuring each CoAP request is directed to their appropriate resource.
4. **Resources:** Modular components that implement server's endpoints. Handles specific logic for REST methods and generates.

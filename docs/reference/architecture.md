This section provides a detailed technical breakdown of the **CoAPy Server** architecture.

## Request-Response Flow

The diagram below illustrates the complete lifecycle of a CoAP message, from the moment raw bytes arrive at the UDP socket to the point where a response is sent back to the client.

![CoAP architecture diagram](../CoAP-architecture-eng.svg)

## Architectural Components

### 1. UDP Server (Main Loop)

The entry point of the system is a non-blocking UDP socket.

- **Mechanism:** It uses `select.select` to monitor incoming traffic. When data is received, it is immediately send to separate worker thread.
- **Justification:** This prevents the server from becoming unresponsive while processing the received data. Thanks Server can now handle new requests while others are still being calculated.

### 2. Codec: Deserializer (Byte to Object)

The Deserializer is responsible for translating raw binary data into a structured `CoAPMessage` object.

- **Mechanism** It parses the fixed 4-byte header using bitwise operations to extract the Version, Type, and Token Length. Then, it goes through the options using **Delta Encoding** logic.
- **Justification:** Manual parsing ensures compliance with RFC 7252, allowing error handling (for example sending a `Reset` message for malformed packets).

### 3. Reliability Layer

The layer between raw message and the application logic.

- **Mechanism:** Before a request reaches the Router, this layer checks if the `Message ID` from that specific client has been already sent in the recent time. If it was, the server avoids repeating the logic and simply resends the cached response.
- **Justification:** This layer guarantees that operations are not executed multiple times for the same request, wasting our resources.

### 4. Router

Internal navigation system.

- **Mechanism** It extracts the `Uri-Path` options from the message and combines them into a single string (`/temp` for example). Then it searches for a matching `Resource` object.
- **Error Handling:** If no match is found, it generates a `4.04 Not Found` response.

### 5. Resources

Resources are the "endpoints" of the server.

- **Mechanism** Each resource (like `TemperatureResource`) implements specific handlers for `GET`, `POST`, `PUT`, and `DELETE`. All handlers receive a `CoAPMessage` and must return a `CoAPMessage` response object, ensuring a consistent interface across the whole application.

### 6. Codec: Serializer (Object to Byte)

The final step before transmission. Its main purpose is to convert the response back into binary.

- **Mechanism** Packs the header, appends the token, calculates the deltas for all options, and attaches the payload marker (`0xFF`) followed by the data.
- **Justification:** This class ensures that all packets are correctly formatted.

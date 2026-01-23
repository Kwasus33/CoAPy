# Tests & Results

This section describes the testing methodology and the final results for the **CoAPy Server**.

## 1. Testing Methodology

The system's reliability and compliance with the CoAP protocol were verified using a multi-level testing strategy:

- **Unit Testing:** Verified core binary logic in the `Codec` and `OptionHandler`.
- **Integration Testing:** Used `aiocoap` clients and manual scripts to test communication (GET, POST, PUT, DELETE).
- **Error Handling:** Tested server resilience by sending invalid UDP packets.
- **Stress Testing:** Tested the performance and server's concurrency handling by putting it under many requests at once.

## 2. Automated Test Results

The primary test suite is managed via `pytest`. All core components passed the verification:
![](../screenshots/tests_passed.png)

### Key Verified Areas:

- **Deduplication:** Correct identification and response to duplicate `CON` messages using the caching layer.
- **Compliance:** Proper handling of Message IDs and Tokens between requests and responses.
- **RFC Delta Encoding:** Extended option lengths parsing (13 and 14-bit extensions).

## 3. Concurrency Test

Building upon the stress-testing methodology mentioned in the first section, we analysed server's behaviour under heavy concurrent load.
The purpose was to observe how the system handles multiple simultaneous datagrams.

The following screenshot captures a fragment of server's logs during the test:

![](../screenshots/stress_test.png)

### Log analysis

- **Concurrency:** As shown at timestamps `11:28:12,130`, the server is performing multiple tasks in the same millisecond. It encodes a response for one client while simultaneously receiving new bytes from others (ports `50013`, `44680`). The operations are interleaving each other which suggests proper distribution across different worker threads.
- **Non-blocking:** The main loop continues to log `DEBUG - Received bytes` even while workers are still "parsing" or "encoding" previous messages.
- **Deduplication:** Even under high load, the server continues to manage the deduplication cache (`Cached response for MSG ID=...`), ensuring that no duplicate resource logic is executed and waste resources.

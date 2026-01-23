# Development Tools

This section lists the tools and technologies used during the development, testing, and containerization of the **CoAPy Server**.

## 1. Programming Language & Environment

- **Python**: The core language of the project. We chose the latest stable version to utilize **Type Hints** concurrency features.
- **uv**: Package manager and environment handler.

## 2. Code Quality & Static Analysis

To maintain a high standard of code and prevent common bugs we used the following tools:

- **Ruff**: Python linter and code formatter. It ensures the codebase follows **PEP8** standards.
- **Mypy**: Static type checker to verify **Type Hints**. This ensures that binary data and message objects are handled correctly across project's layers.

## 3. Automation & Infrastructure

- **Make**: Used for task automation. The `Makefile` simplifies processes like building a Docker image or running various tests using client scripts.
- **Docker**: Used for containerization. This ensures the server runs in an isolated, reproducible environment.

## 4. Testing & Diagnostics

- **Pytest**: The main framework for automated unit and integration testing.
- **aiocoap**: A third-party CoAP library used only within the test scripts to act as a reference client for verifying our server's RFC compliance.

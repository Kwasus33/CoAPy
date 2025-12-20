# Programowanie Sieciowe 25Z

## Projekt: Implementacja serwera CoAP (RFC 7252) -> Nazwa własna: CoAPy Server

### Treść zadania

Celem projektu jest implementacja serwera protokołu CoAP (Constrained Application Protocol) od zera, bez wykorzystania dedykowanych bibliotek protokołowych. Serwer będzie obsługiwał komunikację w modelu REST z wykorzystaniem metod:

* **GET** - pobieranie zasobu,
* **POST** - tworzenie lub przetwarzanie,
* **PUT** - aktualizacja,
* **DELETE** - usuwanie.

Projekt kładzie nacisk na poprawność inżynierską, modułowość oraz zgodność ze standardem RFC 7252.

### Bibliografia

* **RFC 7252**: The Constrained Application Protocol - [https://datatracker.ietf.org/doc/html/rfc7252](https://datatracker.ietf.org/doc/html/rfc7252)
* **Wikipedia**: [https://en.wikipedia.org/wiki/Constrained_Application_Protocol](https://en.wikipedia.org/wiki/Constrained_Application_Protocol)

### Przyjęte założenia

#### Funkcjonalne

* **Transport:** Komunikacja po protokole UDP na porcie 5683.
* **Model wiadomości:** Obsługa typów *Confirmable* (CON) i *Non-confirmable* (NON) oraz odpowiedzi *Acknowledgement* (ACK) / *Reset* (RST).
* **Format binarny:** Ręczne parsowanie i budowanie nagłówka CoAP (Version, Type, Token, Code, Message ID) oraz Opcji.
* **Routing:** Mapowanie ścieżek (`Uri-Path`) na obiekty klas dziedziczących po klasie bazowej `Resource`.
* **Content-Format:** Obsługa `text/plain` oraz `application/json`.

#### Niefunkcjonalne (Jakość kodu i Środowisko)

* **Język i Standardy:** Python 3.12 z pełnym wykorzystaniem **Type Hints** (PEP 484) oraz zasad **Object-Oriented Design** (SOLID).
* **Brak zależności:** Logika protokołu zaimplementowana wyłącznie przy użyciu biblioteki standardowej (`socket`, `struct`, `enum`).
* **Zarządzanie:** Automatyzacja poprzez `make` oraz konteneryzacja `Docker` / `Docker Compose`.
* **Logowanie:** Strukturalne logi na `stdout` (poziomy: INFO, DEBUG, ERROR).
* **Obsługa Sygnałów:** Graceful shutdown przy sygnałach `SIGINT` i `SIGTERM`.

### Podstawowe przypadki użycia

1. **Odczyt temperatury (GET):**
* Klient wysyła `GET /sensors/temp` (CON).
* Serwer parsuje bajty, kieruje do obiektu użytkownika, np. `TemperatureResource`.
* Serwer odsyła `2.05 Content` (ACK) z payloadem `21.5C`.


2. **Zmiana stanu urządzenia (PUT):**
* Klient wysyła `PUT /actuators/led` z payloadem `{"status": "on"}`.
* Serwer zmienia stan wewnętrzny i odsyła `2.04 Changed`.


3. **Obsługa błędu (4.04):**
* Klient pyta o nieistniejący zasób `/unknown`.
* Router nie znajduje dopasowania i zwraca `4.04 Not Found`.


4. **Niezawodność (Retransmisja):**
* Serwer wysyła odpowiedź CON.
* Brak ACK od klienta -> Serwer ponawia wysyłkę po losowym czasie (zgodnie z RFC).



### Analiza możliwych sytuacji błędnych

1. **Zmanipulowany pakiet:**
* *Analiza:* Niezgodność wersji (nie 1) lub za krótki nagłówek.
* *Obsługa:* Ciche odrzucenie lub RST. Logowanie `WARNING`.


2. **Błąd parsowania opcji:**
* *Analiza:* Błędny format Delta Encoding.
* *Obsługa:* Kod `4.00 Bad Request`.


3. **Zajęty port 5683:**
* *Analiza:* Konflikt z innym procesem.
* *Obsługa:* Wyjątek krytyczny przy starcie, czytelny log i `exit(1)`.


4. **Wyjątek w logice zasobu:**
* *Analiza:* Nieprzewidziany błąd w kodzie handlera (np. `ValueError`).
* *Obsługa:* Catch-all w routerze, zwrócenie `5.00 Internal Server Error`.



### Wybrane środowisko

* **OS:** Linux (Ubuntu).
* **Python:** 3.12 (najnowsza stabilna).
* **Zarządzanie:** `uv` (środowisko), `Makefile` (automatyzacja).
* **Konteneryzacja:** Docker + Docker Compose.
* **Integracja i jakość:** Gitlab CI i Linting/Type Checking (`ruff`/`mypy`)
* **Testy:** `pytest` (jednostkowe), `aiocoap` (klient do testów integracyjnych).
* **Narzędzia:** Wireshark, VS Code.

### Architektura rozwiązania

System został podzielony na warstwy zgodnie z paradygmatem obiektowym. Poniższy diagram ilustruje przepływ danych między modułami:

![Diagram architektury serwera CoAP](CoAP-architecture-transparent.svg)

**Opis modułów:**

1. **UDP Server:** Pętla `select`/`asyncio`, obsługa gniazd i sygnałów.
2. **Codec (Serializer/Deserializer):** Klasy odpowiedzialne za konwersję `bytes` <-> `CoAPMessage`. Wykorzystuje moduł `struct`.
3. **Reliability Layer:** Obsługa mechanizmu Potwierdzeń (ACK) i deduplikacji Message ID.
4. **Router:** Drzewiasta struktura mapująca ścieżki URI na instancje klas Zasobów.
5. **Resources:** Klasy dziedziczące po abstrakcyjnej klasie bazowej, implementujące metody `handle_get`, `handle_put` itd.

### Sposób testowania

1. **Jednostkowe:** Testy kodeka (czy bity się zgadzają) i routera (czy ścieżki się mapują).
2. **Integracyjne:** Serwer w kontenerze vs skrypt testowy z biblioteką `aiocoap`.
3. **Manualne:** Weryfikacja logów i pakietów w Wiresharku.

### Podział prac w zespole

* **Kacper Górski:**
* Warstwa transportowa (Socket, UDP Loop).
* Infrastruktura (Docker, Makefile, obsługa sygnałów).


* **Michał Pędziwiatr:**
* Warstwa kodeka (Parsowanie bitowe nagłówków i opcji).
* Model danych `CoAPMessage` i testy jednostkowe kodeka.


* **Jakub Kwaśniak:**
* Warstwa aplikacji (Router, Klasy Zasobów).
* Logika metod REST i testy integracyjne.



### Plan pracy i harmonogram

Projekt realizowany jest w sprincie 5-tygodniowym (z uwzględnieniem przerwy świątecznej), celującym w terminy zaliczeń.

**Etap 1: Inicjalizacja (do 20.12)**

* Repozytorium, dokumentacja wstępna (README), konfiguracja CI/Lintingu (`ruff`/`mypy`).

**Etap 2: Wersja Alpha (21.12 – 10.01)**
*Celem jest demonstracja działającej komunikacji.*

* **Tydzień 1 (do 29.12):** Szkielet serwera, pętla UDP, podstawowe klasy modelu danych.
* **Tydzień 2 (do 05.01):** Działający Deserializer (logowanie odebranych pakietów). Prosta odpowiedź statyczna.
* **Tydzień 3 (do 10.01):** Finalizacja "Hello World" w CoAP. Przygotowanie tagu `alpha` i zrzutów ekranu do odbioru częściowego.

**Etap 3: Wersja Finalna (11.01 – 22.01)**
*Celem jest pełna zgodność funkcjonalna.*

* **Tydzień 4 (do 17.01):** Implementacja metod POST/PUT/DELETE, obsługa opcji `Uri-Path`, kody błędów.
* **Tydzień 5 (do 22.01):** Testy integracyjne (`aiocoap`), testy retransmisji, refaktoryzacja kodu, przygotowanie prezentacji.


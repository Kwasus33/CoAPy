# Raport z realizacji etapu Alpha - "CoAPy Server"

## Uruchomienie projektu

Środowisko jest w pełni zautomatyzowane przy użyciu narzędzia `make` oraz `uv`.

### A. Uruchomienie w środowisku Docker
- add temporary PYTHONPATH of your local project in terminal session
    ```bash
    export PYTHONPATH="{project-local-dir}/coap-protocol-implementation:$PYTHONPATH"
    ```
- Budowa obrazu oraz uruchomienie serwera w tle:
    ```bash
    make docker-build
    make docker-run
    ```
- Aby podejrzeć logi działającego w tle serwera:
    ```bash
    docker logs -f coapy-server_inst
    ```

### B. Uruchomienie lokalne
- Bezpośrednie uruchomienie serwera:
    ```bash
    make run
    ```

### C. Testy i weryfikacja
Testy jednostkowe oraz klient testowy również obsługiwane są przez `Makefile`:
- Uruchomienie testów:
    ```bash
    make test
    ```
- Uruchomienie klienta testowego:
    ```bash
    make run-client
    ```

## Wykazanie działania zrealizowanych funkcji

### 1. Komunikacja Klient-Serwer

Poniższy zrzut ekranu prezentuje logi klienta testowego podczas komunikacji z serwerem.

Widzimy na nim następującą sekwencję:

1. Wysłanie żądania `GET` w kierunku serwera.
2. Odebranie odpowiedzi `ACK`, potwierdzającej obustronność komunikacji.
3. Odczytanie payloadu.

![](screenshots/comm_client_side.png)


Po stronie serwera z kolei pojawiły się logi potwierdzające poprawny przebieg przetwarzania odebranego od klienta żądania:

1. Inicjalizacja serwera oraz nasłuchiwanie na porcie `5683`.
2. Odbiór 23 bajtów od klienta.
3. Dekodowanie otrzymanych danych, prawidłowe odczytanie metody `GET` oraz nagłówka `CON` (wymagającego odesłania potwierdzenia).
4. Wygenerowanie odpowiedzi typu `ACK` oraz jej wysłanie w kierunku klienta.

![](screenshots/comm_server_side.png)

Poza metodą GET serwer obsługuje także pozostałe metody wchodzące w skład CRUD. Poniższe logi prezentują bardziej rozbudowany scenariusz testowy integracji:
1. `POST`: Utworzenie zasobu temperatury - 30 °C.
2. `GET`: Odczyt wartości.
3. `PUT`: Aktualizacja wartości do 25 °C.

![](screenshots/comm_lifecycle.png)


Zaimplementowano także obsługę metody `DELETE`, po otrzymaniu żądania zasób jest usuwany z pamięci:

![](screenshots/comm_delete.png)

### 2. Obsługa błędów

Serwer został przetestowany pod kątem odporności na niepoprawne pakiety. Poniższy zrzut ekranu przedstawia reakcję na błąd przetwarzania w warstwie kodeka.

1. Wystąpienie krytycznego błędu zostaje przechwycone i zanotowane jako `ERROR`.
2. Proces serwera nie kończy działania. Zachowuje ciągłość działania, co widać na przykładzie natychmiastowej i poprawnej obsługi kolejnego pakietu.

![](screenshots/server_error_handling2.png)

### 3. Obsługa sygnałów

Zgodnie z założeniami projektu, serwer poprawnie obsługuje sygnały systemowe `SIGINT` oraz `SIGTERM`.

Poniższy zrzut ekranu prezentuje moment zatrzymania serwera z użyciem `"Ctrl + C"` (sygnał `SIGINT`). Gniazdo sieciowe zostaje bezpiecznie zamknięte, a serwer kończy działanie bez błędów.

![](screenshots/ctrl_c_shutdown.png)

### 4. Testy jednostkowe

Zrealizowano zestaw testów jednostkowych weryfikujących działanie warstwy kodeka.

![](screenshots/unit_tests_results.png)

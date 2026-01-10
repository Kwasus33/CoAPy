# Raport z realizacji etapu Alpha - "CoAPy Server"

## Uruchomienie projektu

Środowisko jest w pełni zautomatyzowane za pomocą `Makefile`

- **Uruchomienie serwera**: `make run`
- **Uruchomienie testowego klienta**: `python3 -m tests.integration.client_script`
- **Testy jednostkowe**: `make test`

## Wykazanie działania zrealizowanych funkcji

### 1. Komunikacja Klient-Serwer

Poniższy zrzut ekranu prezentuje logi klienta testowego podczas komunikacji z serwerem.

Widzimy na nim następującą sekwencję:

1. Wysłanie żądania `CON GET` w kierunku serwera.
2. Odebranie odpowiedzi `ACK`, potwierdzającej obustronność komunikacji.
3. Odczytanie payloadu.

![](screenshots/comm_client_side.png)

Po stronie serwera z kolei pojawiły się logi potwierdzające poprawny przebieg przetwarzania odebranego od klienta żądania:

1. Inicjalizacja serwera oraz nasłuchiwanie na porcie `5683`.
2. Odbiór 23 bajtów od klienta.
3. Dekodowanie otrzymanych danych, prawidłowe odczytanie metody `GET` oraz nagłówku `CON` (wymagającego odesłania potwierdzenia).
4. Wygenerowanie odpowiedzi typu `ACK` oraz jej wysłanie w kierunku klienta.

![](screenshots/comm_server_side.png)

### 2. Obsługa błędów

Serwer został przetestowany pod kątem odporności na niepoprawne pakiety. Poniższy zrzut ekranu przedstawia reakcję na błąd przetwarzania w warstwie kodeka.

1. Wystąpienie krytycznego błędu zostaje przechwycone i zanotowane jako `ERROR`
2. Proces serwera nie kończy działania. Zachowuje ciągłość działania co widać na przykładzie natychmiastowej i poprawnej obsługi kolejnego pakietu.

![](screenshots/server_error_handling2.png)

### 3. Obsługa sygnałów

Zgodnie z założeniami projektu, serwer poprawnie obsługuje sygnały systemowe `SIGINT` oraz `SIGTERM`.

Poniższy zrzut ekranu prezentuje moment zatrzymania serwera z użyciem `"Ctrl + C"` (sygnał `SIGINT`). Gniazdo sieciowe zostaje bezpiecznie zamknięte, a serwer kończy działanie bez błędów.

![](screenshots/ctrl_c_shutdown.png)

### 4. Testy jednostkowe

Zrealizowano zestaw testów jednostkowych weryfikujących działanie warstwy kodeka.

![](screenshots/unit_tests_results.png)

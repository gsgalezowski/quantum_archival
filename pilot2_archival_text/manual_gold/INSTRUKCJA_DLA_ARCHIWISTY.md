# Instrukcja dla archiwisty: ręczne oznaczanie tokenów (gold labels)

## Po co to robimy

W projekcie porównujemy metody uczenia maszynowego (w tym metody "kwantowe")
na tekstach z ksiąg metrykalnych z Kraśnika (Akta stanu cywilnego Parafii
Rzymskokatolickiej w Kraśniku, księga urodzeń, sygn. 35/1850/0/2.1/24,
Archiwum Państwowe w Lublinie). Do tej pory etykiety klas (kto jest osobą,
miejscem, itd.) nadawał automatyczny skrypt na podstawie prostych reguł i
słowników. To wystarcza do wstępnych testów, ale nie wystarczy do publikacji
naukowej — recenzent słusznie mógłby powiedzieć:

> "Wasze etykiety są automatyczne, więc wynik nic nie dowodzi."

Twoja praca jako archiwisty polega na ręcznym sprawdzeniu i poprawieniu 480
pojedynczych słów (tokenów) wyciągniętych z transkrypcji akt. To jedyna część
tego projektu, której nie da się zautomatyzować — wymaga rozumienia języka i
formuły aktu, a nie tylko programowania.

Nie musisz znać się na uczeniu maszynowym, quantum computing ani na kodzie.
Potrzebna jest tylko znajomość języka polskiego i (pomocniczo) formuły aktu
stanu cywilnego z okresu zaborów/Królestwa Polskiego.

## Co dostajesz

Plik: `gold_labels_template.csv`

Otwórz go w Excelu albo LibreOffice Calc (to zwykły plik CSV, nie trzeba nic
instalować).

Ma 480 wierszy i następujące kolumny:

| Kolumna | Co zawiera | Czy edytujesz? |
|---|---|---|
| `id` | numer wiersza | NIE — nie zmieniaj |
| `page` | nazwa pliku strony, z której pochodzi token (np. `87.txt`) | NIE |
| `token` | pojedyncze słowo do oznaczenia | NIE |
| `weak_label` | etykieta zaproponowana automatycznie przez skrypt | NIE — to tylko podpowiedź, często błędna |
| `gold_label` | **Twoja ocena** | **TAK — to jedyna kolumna, którą wypełniasz** |
| `context` | fragment tekstu wokół tokenu, żeby było wiadomo, o co chodzi | NIE, tylko czytaj |
| `notes` | miejsce na Twoją uwagę, jeśli coś jest niejasne | opcjonalnie możesz wpisać uwagę |

Kolumna `weak_label` to zgadywanka programu. Traktuj ją jak podpowiedź
stażysty, który nie zna kontekstu — czasem trafna, czasem nie. Nie przepisuj
jej automatycznie do `gold_label`. Zawsze oceniaj token na podstawie kolumny
`context`.

## Jak wygląda typowy akt (dla orientacji)

Prawie wszystkie strony to akty urodzenia w jednej stałej formule, np.:

```
Działo się w mieście Kraśniku dnia osiemnastego września roku tysiąc
dziewięćset dwudziestego pierwszego o godzinie drugiej po południu
stawił się Michał Kurczak lat trzydzieści trzy liczący rolnik z Rzeczycy
Książej, w przytomności Jana Wójcika, rolnika z Rzeczycy Książęcej, Jana
Pełki rolnika z Piask, i okazał nam dziecię płci męskiej oświadczając że
ono urodziło się w Rzeczycy Książej dnia dwudziestego sierpnia roku
bieżącego o godzinie piątej po południu od jego małżonki Bronisławy z
Pełków lat dwadzieścia trzy liczącej. Dziecięciu temu na Chrzcie Świętym
w dniu dzisiejszym dopełnionym nadane zostało imię Jan, a rodzicami
chrzestnymi byli Jan Wójcik i Józefa [...]. Akt ten stawającemu i
świadkom przeczytany przez nas podpisany został. Proboszcz parafii
Kraśnik.
```

Jeśli rozpoznasz, w którym miejscu formuły znajduje się dany token, ocena
etykiety jest dużo łatwiejsza.

To akta parafii rzymskokatolickiej w Kraśniku (dekanat janowski, diecezja
lubelska, kościół pw. Wniebowzięcia NMP). Zgodnie z opisem zespołu w
Archiwum Państwowym w Lublinie, do parafii należały następujące
miejscowości — to autorytatywna lista nazw, które powinny być oznaczane
jako PLACE:

```
Budzyń, Góry, Karpiówka, Kowalin, Kraśnik, Kwiatkowice, Mikulin,
Owczarnin, Pasieka, Piaski, Podlesie, Pułankowice, Rutki, Rzeczyca
Księża, Szastarka, Słodków, Stróża, Suchynia, Wyżnianka, Wyżnica,
Zarzecze
```

**Uwaga o pisowni:** poprawna nazwa jednej z tych miejscowości to
"Rzeczyca Księża". W transkrypcjach pojawia się ona w różnych, niepoprawnych
formach ("Rzeczyca Książa", "Rzeczyca Książej", "Rzeczyca Książęca") — to
błędy odczytu pisma odręcznego, nie inna miejscowość. Wszystkie te warianty
oznaczaj jako PLACE.

## Sześć dozwolonych etykiet

W kolumnie `gold_label` wolno wpisać **wyłącznie** jedną z tych sześciu
wartości, dokładnie w tej pisowni (wielkimi literami, po angielsku):

```
PERSON
PLACE
MONTH
NUMBER
ROLE
OTHER
```

Nie wpisuj polskich odpowiedników (`OSOBA`, `MIEJSCE`), nie wpisuj dwóch
etykiet naraz, nie zostawiaj pustych pól.

### PERSON — osoba

Imię, nazwisko lub forma odmienionego nazwiska/imienia, jeśli odnosi się do
konkretnej osoby występującej w akcie: zgłaszający (ojciec), świadkowie,
matka, dziecko, rodzice chrzestni.

Przykłady z prawdziwych akt:

```
Michał
Kurczak
Wójcika
Pełki
Bronisławy
Jan
Wanatowicz
```

**Ważna pułapka:** forma "z Pełków", "z Tarczyńskich", "z Saganów" przy
imieniu matki to **nazwisko panieńskie** ("z domu Pełek/Tarczyński/Sagan"),
gramatycznie wygląda jak liczba mnoga, ale to wciąż PERSON, nie PLACE.
Przykład: *"od jego małżonki Weroniki **z Tarczyńskich**"* → "Tarczyńskich"
= PERSON.

### PLACE — miejscowość, parafia, nazwa administracyjna miejsca

Przykłady:

```
Kraśniku
Kraśnika
Kraśnik
Rzeczycy
Piask
Zarzeczu
Słodkowie
Szastarce
Budzyń
Łęcznej
Karolina
```

Miejscowość zostaje PLACE niezależnie od przypadka gramatycznego (miejscownik,
dopełniacz itd.) i niezależnie od tego, czy w transkrypcji jest literówka
(np. "Rzeczyca Książa" zamiast "Rzeczyca Książęca" — nadal PLACE).

**Pułapka odwrotna do PERSON:** w zwrocie "rolnik z Rzeczycy Książej" —
"rolnik" to ROLE, "Rzeczycy Książej" to PLACE (dwa tokeny, oba PLACE, jeśli
są rozdzielone w pliku).

### MONTH — nazwa miesiąca

Miesiące występują prawie zawsze w dopełniaczu, przy dacie:

```
września
sierpnia
grudnia
marca
lipca
maja
kwietnia
października
listopada
```

### NUMBER — liczba zapisana słownie

Liczebniki główne i porządkowe, zapisane słowami, w tym każdy człon liczby
złożonej jako osobny token:

```
osiemnastego
tysiąc
dziewięćset
dwudziestego
pierwszego
trzydzieści
trzy
dwadzieścia
sześć
```

Przykład: fraza "roku tysiąc dziewięćset dwudziestego pierwszego" to cztery
oddzielne tokeny (`tysiąc`, `dziewięćset`, `dwudziestego`, `pierwszego`) —
**wszystkie cztery to NUMBER**. Samo słowo "roku" to OTHER (patrz niżej).

Słowo "bieżącego" w zwrocie "roku bieżącego" (czyli "tego samego roku") to
**OTHER**, nie NUMBER — to przymiotnik, nie liczba.

### ROLE — rola społeczna, zawód, funkcja w akcie

```
rolnik
wyrobnik
szewc
strycharz
mistrz
proboszcz
świadek
świadkom
chrzestnymi
```

Uwaga: samo słowo "stawił się" (czasownik "zgłosił się") to zwykle OTHER, bo
opisuje czynność, a nie funkcję/rolę — ROLE to raczej rzeczowniki określające
zawód lub funkcję (rolnik, świadek, proboszcz), a nie czasowniki. Jeśli nie
jesteś pewien/pewna przy konkretnym słowie, zapisz wątpliwość w kolumnie
`notes` i wybierz etykietę, która wydaje się najbliższa.

### OTHER — wszystko inne

Formuły, spójniki, czasowniki, rzeczowniki nieopisujące osoby/miejsca/roli:

```
się
dnia
roku
dziecię
urodziło
płci
przytomności
podpisany
akt
parafii
```

## Trudne przypadki i jak je rozstrzygać

1. **Ten sam token na różnych stronach.** To samo słowo (np. "Kraśnik") może
   występować wielokrotnie w różnych aktach. Oceniaj każdy wiersz osobno na
   podstawie jego własnej kolumny `context` — zwykle znaczenie jest takie
   samo, ale nie zakładaj tego automatycznie.

2. **Nazwisko w formie przymiotnikowej/dopełniaczowej.** Nazwiska polskie
   odmieniają się (Kowalski/Kowalskiego/Kowalskiej). Wszystkie formy to
   nadal PERSON.

3. **Nazwa miejscowości w formie przymiotnikowej.** Np. "Rzeczyca Książęca" —
   "Książęca"/"Książej" to część nazwy miejscowości, więc PLACE, nie OTHER.

4. **Fragmenty nieczytelne lub błędnie rozpoznane przez OCR/HTR** (w
   transkrypcji mogą pojawić się dziwne ciągi znaków albo znak zapytania
   `?`). Jeśli token jest kompletnie nieczytelny i nie da się go
   zinterpretować nawet z kontekstu — wybierz OTHER i napisz w `notes`:
   `nieczytelne / błąd transkrypcji`.

5. **Słowo pasuje do dwóch kategorii naraz.** Wybierz tę, która pasuje do
   głównej funkcji słowa w tym konkretnym zdaniu, i krótko zanotuj wątpliwość
   w `notes`. Nie zostawiaj pola pustego z powodu niepewności.

6. **`weak_label` wygląda dobrze.** Możesz się z nim zgodzić — to nie problem.
   Ważne, żeby to była Twoja świadoma ocena, a nie automatyczne przepisanie.

## Czego NIE robić

- Nie zmieniaj kolumn `id`, `page`, `token`, `weak_label`, `context`.
- Nie wpisuj etykiet po polsku ani własnych kategorii.
- Nie zostawiaj pustych komórek w `gold_label`.
- Nie nadpisuj `gold_labels_template.csv` — zapisz nowy plik (patrz niżej).

## Co zrobić na koniec

1. Zapisz uzupełniony plik pod nazwą:

   ```text
   gold_labels.csv
   ```

   w tym samym folderze (`pilot2_archival_text/manual_gold/`).

2. Daj znać, że plik jest gotowy — wtedy zostanie automatycznie sprawdzony
   skryptem `check_gold_labels.py` (weryfikuje, czy każda etykieta jest z
   dozwolonej listy sześciu wartości i czy nic nie zostało puste). Jeśli
   będą błędy, skrypt wskaże dokładnie który wiersz trzeba poprawić.

## Ile to zajmie czasu

480 pojedynczych słów, każde z kontekstem gotowym do przeczytania. Przy
tempie ok. 15-20 sekund na token to około 2-3 godziny pracy, spokojnie
podzielone na kilka sesji.

## Najważniejsza zasada na koniec

Nie oceniasz, czy "quantum jest lepsze". Oceniasz wyłącznie, czy dane słowo w
tym konkretnym zdaniu jest osobą, miejscem, miesiącem, liczbą, rolą społeczną
czy niczym z powyższych. To jest jedyne pytanie, na które odpowiadasz.

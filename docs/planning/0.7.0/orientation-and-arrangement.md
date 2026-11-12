# Orientacja i rozmieszczanie modeli

## Cel

Udostępnić natywne ustawianie modeli przed walidacją, wyceną, cięciem i podglądem. Automatyczna orientacja ma wykorzystywać rzeczywiste możliwości wybranego slicera, bez uruchamiania jego aplikacji lub CLI.

## Wymagania

- Udostępnić typowane operacje: automatyczna orientacja, obrót wokół osi X/Y/Z, skalowanie, przesunięcie, osadzenie na stole i rozmieszczanie. Pozwolić zastosować je do wskazanych obiektów lub instancji z zachowaniem ich identyfikatorów, kolorów i przypisań materiałów.
- Zapewnić jawną, przewidywalną kolejność operacji. Obsłużyć przypadek: automatyczna orientacja jak w OrcaSlicer → obrót o 45° wokół Z → wyśrodkowanie na stole → generowanie podpór i wycena. Wynikowe transformacje i wymiary muszą być dostępne bez eksportu G-code.
- Uwzględniać obrys i wysokość stołu, odstępy, istniejące rozmieszczenie oraz wiele płyt zgodnie ze specyfikacjami poszczególnych slicerów. Zgłaszać brak miejsca; nie skalować ani nie obracać dodatkowo obiektu bez wybranej opcji.
- Zachować rozróżnienie automatycznej orientacji modelu i obrotu używanego przy rozmieszczaniu na stole. Umożliwić wyłączenie każdej z tych operacji. Wskazywać, jaki backend i ustawienia zastosowano; nie obiecywać globalnie optymalnej orientacji.
- Udostępnić wynik dla dalszej walidacji, podglądu, wyceny, cięcia lub zapisu projektu bez modyfikowania oryginalnego pliku. Zachować istniejące abstrakcje, ustawienia i przepływ walidatora; brak obsługi w konkretnym backendzie zgłaszać jawnie.
- Nie wymagać GUI, CLI, podprocesu ani eksportu G-code. Zachować jednostki, dokładność i zgodność transformacji między backendami.

## Kryteria odbioru

- Rzeczywiste modele jedno- i wieloczęściowe, w tym projekt 3MF z instancjami, po zadanej sekwencji mają oczekiwane pozycje, wymiary i przypisania. Kolejność nieprzemiennych transformacji jest testowana.
- Automatyczną orientację i rozmieszczanie Orca porównać z odpowiadającą wersją upstream i tymi samymi ustawieniami; dokumentować dopuszczalne różnice. Przypadek orientacja → Z 45° → wyśrodkowanie działa bez zewnętrznego OrcaSlicer.
- Testować brak miejsca, obszary niedostępne, wybraną płytę, zachowanie bez automatycznych zmian i nieobsługiwaną operację. Walidacja, wycena, podgląd i cięcie muszą użyć tego samego wyniku transformacji.

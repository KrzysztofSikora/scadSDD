# Ograniczenia — Rozeta dzielona do rur — parametryczna (MakerWorld)

## Druk

* Połówka drukowana tyłem na stole, bez podpór. Hak sprężysty leży na stole
  i ugina się w płaszczyźnie warstw — najmocniejszy kierunek w FDM.
* Okno zatrzasku jest otwarte od tyłu (niewidoczne po montażu), sklepienie
  45° — bez mostków.
* Materiał: PLA/PETG. Limit odkształcenia haka `max_snap_strain` dotyczy
  wielokrotnego montażu; bardzo kruchy filament (np. niektóre PLA-silk)
  może pęknąć przy mniejszym odkształceniu.
* Modelu nie wolno skalować w slicerze — luzy i Ø rury są zablokowane na
  skalę (`tools/check_print_scale.py pipe-rosette`).

## Montaż

* Połówki przykłada się do rury z dwóch stron i dociska wzdłuż płaszczyzny
  podziału; zęby wskakują za zaczepy. Demontaż: zdjąć rozetę z podłogi,
  odgiąć hak przez otwarte od tyłu okno.
* Szew może się rozsunąć najwyżej o `snap_axial_play`; przesunięcie w pionie
  i na boki ograniczone luzami haka w oknie (`snap_z_clearance`,
  `snap_clearance`).

## Znane ograniczenia walidacji

* Odkształcenie haka jest liczone wzorem belki wspornikowej (ε = 1,5·t·δ/L²)
  na wymiarach z konstrukcji, nie symulacją MES.
* Siła trzymania zatrzasku nie jest mierzona — walidacja sprawdza
  geometrycznie, że ząb zachodzi na zaczep (kolizja przy rozsunięciu).
* Plik OpenSCAD jest drugą implementacją geometrii; zgodność z Build123d
  sprawdzana jest na żądanie dla 6 kombinacji domyślnych i 2 innych
  rozmiarów; pozostałe ustawienia Customizera pilnują reguły `assert()`.

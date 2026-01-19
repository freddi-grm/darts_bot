# Darts Bot (zielbasierte Simulation)

Dieses Projekt simuliert eine zielbasierte Darts-Logik auf einem PDC-konformen Board.
Der Bot wählt pro Dart ein realistisches Ziel (z. B. T20, D16, S19, BULL), wirft mit begrenzter Präzision
und erzeugt dadurch realistische Scores, Doubles und Checkouts.

## Features
- PDC-Boardmodell in 2D (Polarkoordinaten, Segmente, Ringradien in mm)
- Zielauswahl für Scoring und Checkout (inkl. einfacher Block-Logik)
- Wurfsimulation mit 2D-Gauss-Streuung (sigma = Skill/Genauigkeit)
- Checkout-Tabellen auf Basis empirischer Trefferwahrscheinlichkeiten
- Statistikfunktionen (Average, Doppelquote, Verteilungen)
- Optionale Visualisierung eines Legs als PNG

## Modellüberblick
- Boardzentrum bei (0, 0), Auswertung über Radius und Winkel.
- Ringe: Inner Bull, Outer Bull, Triple, Double und Singles (PDC-Radien).
- Segmente: 20 Felder je 18 Grad, Reihenfolge gegen den Uhrzeigersinn:
  6, 13, 4, 18, 1, 20, 5, 12, 9, 14, 11, 8, 16, 7, 19, 3, 17, 2, 15, 10

## Target-Logik und Regeln
- Standardziel für hohe Reststände: T20.
- Ab Rest <= 170 wird über eine Checkout-Tabelle gezielt.
- Bust-Regel: Rest < 0 oder Rest == 1 setzt die Aufnahme zurück.
- Checkout gilt nur über Double oder Bull.

## Voraussetzungen
- Python 3.x (Standardbibliothek genügt für die Simulation)
- Optional: `matplotlib` für `visualize_leg`

## Schnellstart
```bash
python darts_bot.py
```

Das Skript in `darts_bot.py` enthält eine Beispiel-`main()` mit Ausgaben zu
Trefferwahrscheinlichkeiten und wahrscheinlichen Scores bei gegebenem Restscore.

## Nutzung als Modul (Beispiel)
```python
from darts_bot import find_checkout_way, average, visualize_leg

sigma = 18.0  # kleinere Werte = präziser
n = 50000     # Monte-Carlo-Iterationen für Trefferwahrscheinlichkeiten

checkout_table = find_checkout_way(sigma, n)
avg, double_quote = average(sigma, legs=200, checkout_table=checkout_table)
print(avg, double_quote)

# Optional: Visualisierung
visualize_leg(sigma, checkout_table, outfile="leg.png", seed=1)
```

## Wichtige Funktionen
- `find_checkout_way(sigma, n, ...)`: baut eine Checkout-Tabelle über 2..170.
- `play_leg(sigma, checkout_table)`: simuliert ein Leg (501) und liefert Dartanzahl.
- `average(sigma, legs, checkout_table)`: Average und Doppelquote über mehrere Legs.
- `get_probs(sigma, n)`: empirische Trefferwahrscheinlichkeiten für T/D/S/BULL/S25.
- `visualize_leg(...)`: erstellt ein PNG mit getroffenen Punkten und Board.

## Kalibrierung (Skill -> Average)
Die Funktion `find_average(avg, N, tolerance)` sucht eine Standardabweichung `sigma`,
mit der ein gewünschter Average erreicht wird. Das nutzt eine binäre Suche
mit Monte-Carlo-Auswertung.

## Hinweise
- Die Simulation ist stochastisch; Ergebnisse variieren zwischen Runs.
- Für reproduzierbare Visualisierungen `seed` setzen.
- Hohe `n`-Werte verbessern die Schätzung, kosten aber Rechenzeit.


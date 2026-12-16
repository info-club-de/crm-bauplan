# Der Plan in einem anderen CRM

Das Skript funktioniert nur mit Close. Die sechs Teile gehen überall, sie heißen nur anders.

| Im Plan | Close | GoHighLevel | HubSpot | Notion |
|---|---|---|---|---|
| Status pro Lead | Lead Status | Stage in einer Pipeline | Lead Status | Feld vom Typ Status |
| Eigene Felder | Custom Fields | Custom Fields | Properties | Eigenschaften |
| Anrufliste | Smart View | Smart List | Gespeicherte Ansicht | Gefilterte Ansicht |
| Formular vor und nach dem Call | Custom Activity | Formular oder Notiz-Vorlage | Pflichtfelder beim Wechsel der Phase | Vorlage in der Seite |
| Zweite Chance | Workflow | Workflow | Sequenz oder Workflow | geht nur von Hand |

Wenn dein CRM Anrufe nicht mitzählt, leg ein Zahlenfeld "Versuche" und ein Datum "Letzter Versuch" an. Beide füllst du nach jedem Anruf aus. Die Liste für heute filterst du dann so: Versuche unter 10 und letzter Versuch vor heute.

Was in deinem Tarif enthalten ist, steht beim Anbieter. Das ändert sich oft.

## Prompt für Claude

```
Lies README.md und bauplan.json. Ich nutze [dein CRM].
Schreib mir eine Klick-Anleitung, mit der ich Status, Felder, beide Formulare und die Listen dort einrichte.
Wenn mein CRM etwas nicht kann, sag es und schlag den einfachsten Ersatz vor.
```

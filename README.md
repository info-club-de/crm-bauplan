# CRM-Bauplan

Ein CRM für Coaches und Berater, die über Calls verkaufen. Hier steht, welche sechs Teile es braucht, warum, und wie Claude sie dir in Close einbaut. Den Plan kannst du auch von Hand oder in einem anderen CRM nachbauen.

```
 Lead kommt rein
       |
       v
 [1] ein Status       sagt jedem, was als Nächstes passiert
       |
       v
 [2] Speed to Lead    erster Anruf in unter 5 Minuten
       |
       v
 [3] Anrufliste       5 Tage, zwei Versuche pro Tag
       |
       v
 [4] Formular vor dem Call
       |
       v
     Call  ------>  [5] Formular nach dem Call
                          |
            +-------------+--------------+
            v             v              v
         gekauft      Follow-up     nicht erschienen, abgesagt
                                         |
                                         v
                                  [6] zweite Chance
```

## Was am Ende in deinem CRM steht

| Teil | Wird angelegt |
|---|---|
| Status | 9 Status, vom neuen Lead bis gekauft oder raus |
| Felder | 8 Felder am Lead, zum Beispiel Quelle, Call am, Follow-up am |
| Formulare | eins vor dem Call, eins nach dem Call |
| Ansichten | 14 Listen: wer heute dran ist und was liegen geblieben ist |
| Texte | Nachrichten für No-Shows und Absagen, zum Kopieren |

Zwei Sachen baut das Skript nicht: die Uhr für Speed to Lead und den Versand der Nachrichten. Wie das geht, steht in [texte/speed-to-lead.md](texte/speed-to-lead.md) und [texte/zweite-chance.md](texte/zweite-chance.md).

## So baust du es ein

Du brauchst ein Konto bei [Close](https://close.com), am besten ein leeres, und Python 3.10 oder neuer.

**Mit Claude Code.** Lad den Ordner runter, öffne Claude Code darin und schreib:

```
Bau mir das CRM aus diesem Plan. Frag mich vorher, was du über mein Angebot wissen musst.
```

Claude liest [CLAUDE.md](CLAUDE.md), stellt dir ein paar Fragen, passt den Plan an und zeigt dir erst, was es anlegen will.

**Selbst im Terminal:**

```sh
git clone https://github.com/info-club-de/crm-bauplan && cd crm-bauplan
read -rs CLOSE_API_KEY && export CLOSE_API_KEY   # Schlüssel einfügen, Enter

python3 bauen.py           # schaut nach, was fehlt, und ändert nichts
python3 bauen.py --bauen   # legt es an
```

Den Schlüssel findest du in Close unter Settings, Developer, API Keys. Er gehört in kein Dokument und in keinen Chat.

Das Skript legt nur an, was fehlt. Es ändert und löscht nichts, was schon da ist. Wenn es unterwegs abbricht, startest du es nochmal. Arbeitest du mit anderen im selben Konto, sehen sie die 14 Ansichten auch.

**Einmal von Hand:** Close bringt eigene Status mit. Lösch die, die du nicht brauchst, bevor der erste Lead drin ist. Danach hängen Leads daran.

## 1. Ein Status pro Lead

Ein Status beantwortet eine Frage: Was passiert mit diesem Menschen als Nächstes? Wenn zwei Status dieselbe Antwort haben, brauchst du nur einen.

| Status | Was als Nächstes passiert | Wer |
|---|---|---|
| Neu | Sofort anrufen | Setter |
| In Kontakt | Weiter anrufen, bis Tag 5 | Setter |
| Call gebucht | Formular vor dem Call ausfüllen | Setter |
| Call geführt | Heute noch das Ergebnis eintragen | Closer |
| Follow-up | Am eingetragenen Datum melden | Closer |
| Gekauft | Onboarding starten | Team |
| Nicht erschienen | Anrufen, danach zweite Chance | Setter |
| Abgesagt | Neuen Termin anbieten | Setter |
| Raus | Nichts mehr | keiner |

"Nicht erschienen" und "Abgesagt" bleiben getrennt. Wer absagt, hat sich gemeldet und will meistens nur einen anderen Termin. Wer einfach fehlt, braucht einen Anruf. In einem gemeinsamen Status siehst du auch nie, welches der beiden Probleme du hast.

Temperaturen wie "warm" oder "heiß" gehören nicht in den Status. Da trägt jeder etwas anderes ein und morgens weiß trotzdem keiner, wen er anrufen soll.

## 2. Speed to Lead

Speed to Lead ist die Zeit zwischen Anmeldung und erstem Anruf. Wer sich gerade eingetragen hat, sitzt noch am Handy und weiß, warum. Am nächsten Tag musst du das erst wieder erklären.

- Ziel: unter 5 Minuten, solange jemand arbeitet.
- Außerhalb der Zeiten: am nächsten Morgen als Erstes, der neueste Lead zuerst.
- Die Ansicht `01 Neu, sofort anrufen` ist die Startseite vom Setter.
- Die Ansicht `20 Liegen geblieben` zeigt alle, die seit über einer Stunde warten. Sie sollte leer sein.

Schau dir den Median an. Ein einziger Lead vom Wochenende macht den Durchschnitt kaputt.

Die automatische Messung steht in [texte/speed-to-lead.md](texte/speed-to-lead.md).

## 3. Die Anrufliste baut sich selbst

Fünf Tage, zwei Versuche pro Tag, dazwischen mindestens vier Stunden. Close zählt die Anrufe mit, deshalb wandern die Leads von allein durch die Listen.

| Liste | Wer drinsteht |
|---|---|
| 01 Neu, sofort anrufen | noch nie angerufen |
| 02 Tag 1, zweiter Versuch | einmal angerufen, vier Stunden vorbei |
| 03 bis 06, Tag 2 bis 5 | die nächsten zwei Versuche pro Tag |

Ein Lead steht immer nur in einer Liste. Sobald du anrufst, verschwindet er und taucht auf, wenn der nächste Versuch dran ist. Wenn jemand rangeht, setzt du den neuen Status und der Lead ist aus den Listen raus.

Ruf vormittags und am späten Nachmittag an. Zwei Versuche um zehn Uhr erreichen dieselbe Person im selben Meeting.

Nach zehn Versuchen ohne Antwort schreibst du eine letzte Nachricht und setzt den Lead auf "Raus". Wer nicht mehr angerufen werden will, bekommt "Nicht anrufen: Ja" und fällt sofort aus jeder Liste.

Voraussetzung: Du telefonierst aus Close heraus. Anrufe vom privaten Handy kann es nicht zählen.

## 4. Das Formular vor dem Call

Der Setter füllt es aus, während er mit dem Lead spricht. Der Closer liest es zwei Minuten vor dem Call.

| Frage | Wofür der Closer sie braucht |
|---|---|
| Was ist das Ziel? | Damit fängt er den Call an |
| Was hält ihn auf? | Darum geht es im Call |
| Wann will er starten? | Zeigt, ob es eilt |
| Was hat er schon probiert? | Damit er nicht dasselbe nochmal vorschlägt |
| Entscheidet er allein? | Sonst sitzt die zweite Person nicht mit im Call |
| Sein wichtigster Satz | Wortwörtlich, zum Zurückspielen |

Die ersten drei sind Pflicht. Mehr Pflichtfelder führen dazu, dass überall ein Punkt drinsteht.

## 5. Das Formular nach dem Call

Es wird ausgefüllt, bevor der nächste Call anfängt. Am Abend weiß keiner mehr, woran es lag.

Es gibt fünf Ergebnisse: gekauft, Follow-up, raus, nicht erschienen, abgesagt. Dazu kommt immer ein Grund aus einer festen Liste und ein Satz in den Worten des Leads.

Die feste Liste ist der wichtigste Teil. Freitext kannst du nicht zählen. Nach 20 Calls siehst du, ob es am Preis liegt oder daran, dass der Partner nie dabei ist, und weißt, was du am Call oder im Content änderst.

Nach dem Formular setzt der Closer den Status und beim Follow-up das Datum. Die Ansicht `22 Follow-up ohne Datum` zeigt, wo das vergessen wurde.

## 6. Zweite Chance

Wer nicht erscheint oder absagt, hatte schon genug Interesse für eine Buchung. Trotzdem melden sich viele genau einmal und hören dann auf.

| Tag | Kanal | Worum es geht |
|---|---|---|
| 0 | Anruf, 5 Minuten nach Beginn | Ist was dazwischengekommen? |
| 1 | WhatsApp | Zwei neue Zeiten |
| 3 | Mail | Eine Antwort auf sein Problem aus dem Formular |
| 7 | Anruf | Letzter Versuch, danach Ruhe |

Alle Texte stehen in [texte/zweite-chance.md](texte/zweite-chance.md). Sobald jemand antwortet, stoppt alles und ein Mensch übernimmt.

## Der Alltag

Morgens arbeitet der Setter die Listen von oben nach unten ab, beginnend bei 01. Kommt zwischendurch ein neuer Lead rein, geht der vor. Der Closer öffnet `10 Calls heute` und liest die Formulare.

Abends schaut einer auf vier Ansichten: 20, 21, 22 und 23. Was dort steht, hat jemand vergessen.

Am Freitag schreibst du vier Zahlen auf: neue Leads, geführte Calls, Abschlüsse und den Median von Speed to Lead. Dazu der häufigste Grund für ein Nein.

## Anpassen

Alles steht in [bauplan.json](bauplan.json). Ändere dort die Quellen, die Gründe und die Fragen, bevor du baust.

- Die Namen der Status und der Felder "Call am", "Follow-up am" und "Nicht anrufen" bitte lassen. Die Ansichten greifen darauf zu.
- Das Skript ergänzt nichts an Feldern, die es schon gibt. Eine neue Auswahl trägst du danach in Close ein.

Du nutzt GoHighLevel, HubSpot oder Notion? In [texte/andere-crms.md](texte/andere-crms.md) steht, was dort wie heißt.

## Bevor du Leute anrufst und anschreibst

Ruf nur Leute an, die dem zugestimmt haben, und schreib im Anmeldeformular dazu, wofür du die Nummer nimmst. Für Mails und WhatsApp gilt dasselbe. Schließ mit deinem CRM-Anbieter einen Vertrag zur Auftragsverarbeitung. Im Zweifel fragst du einen Anwalt, dieser Plan ersetzt keinen.

## Tests

```sh
python3 -m unittest discover tests
```

Die Tests laufen gegen ein nachgebautes Close und brauchen kein Konto.

Gebaut von [Obiri Mensah](https://instagram.com/obiri.ic), [Info Club](https://info-club.de). Lizenz: MIT.

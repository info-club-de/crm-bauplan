# Speed to Lead automatisch messen

Das Skript legt zwei Felder an: "Erster Anruf am" und "Speed to Lead (Min.)". Gefüllt werden sie von einer kleinen Automation, zum Beispiel in n8n oder Make. Am Anfang reicht auch die Ansicht `20 Liegen geblieben`, dafür brauchst du keine Automation.

## Was passieren soll

1. Close meldet jeden neuen Anruf über einen Webhook (Event `activity.call`, Aktion `created`).
2. Die Automation prüft: Ist es ein ausgehender Anruf? Wenn nicht, aufhören.
3. Sie holt den Lead. Steht bei "Erster Anruf am" schon etwas? Dann aufhören.
4. Sie schreibt die Zeit vom Anruf in "Erster Anruf am".
5. Sie rechnet: Zeit vom Anruf minus Zeit, zu der der Lead angelegt wurde, in Minuten. Das kommt in "Speed to Lead (Min.)".

## Worauf du achten musst

- Beim Schreiben heißt ein eigenes Feld `custom.` plus seine ID, zum Beispiel `custom.cf_abc`. Ohne das Präfix nimmt Close die Anfrage an, schreibt aber nichts.
- Nimm die ID des Feldes und nie den Namen. Sonst geht es kaputt, sobald jemand das Feld umbenennt.
- Prüf die Signatur vom Webhook, damit nicht jeder Fremde Daten in dein CRM schreiben kann.
- Importierte Leads verfälschen die Zahl. Lass sie beim Auswerten weg.

## Prompt für Claude

```
Bau mir in n8n einen Workflow für Speed to Lead. Halte dich an texte/speed-to-lead.md.
Teste mit einem Testlead. Schalte ihn erst an, wenn ich Ja sage.
```

## Auswerten

Nimm den Median pro Woche, getrennt nach Leads, die während der Arbeitszeit kamen, und allen anderen. Wenn die erste Zahl steigt, hat der Setter zu viel zu tun oder schaut nicht auf die Liste.

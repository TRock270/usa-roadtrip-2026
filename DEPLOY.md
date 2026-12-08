# App auf Streamlit Community Cloud stellen

Das Repo ist privat auf GitHub. Den Deploy-Klick machst du selbst, das dauert etwa fünf Minuten.

## 1. Streamlit mit GitHub verbinden

1. Auf https://share.streamlit.io mit deinem GitHub-Konto anmelden.
2. Beim ersten Mal fragt Streamlit nach Zugriff auf GitHub. Für ein privates Repo muss der Zugriff auf private Repos erlaubt sein. Falls das fehlt: Profilbild oben rechts, **Settings**, **Linked accounts**, GitHub neu verbinden und private Repos zulassen.
3. Du brauchst Admin-Rechte auf dem Repo. Als Besitzer hast du die.

## 2. App anlegen

1. **Create app**, dann die Option wählen, eine App aus einem GitHub-Repo zu deployen. Private Repos gehen auch, wenn der Zugriff aus Schritt 1 erlaubt ist.
2. Repository: `usa-roadtrip-2026`, Branch: `main`, Main file path: `streamlit_app.py`.
3. App URL: einen Namen wählen, zum Beispiel `roadtrip-winter`. Der Link sieht dann so aus: `https://roadtrip-winter.streamlit.app`.
4. Unter **Advanced settings** Python 3.12 lassen. Secrets braucht die App keine.
5. **Deploy**. Der erste Start dauert ein bis drei Minuten.

## 3. Wer die App sehen darf

Eine App aus einem privaten Repo ist am Anfang nur für dich sichtbar. Zwei Wege:

- **Mit Einladung**: In der App unten rechts **Manage app**, dann Settings, **Sharing**, die E-Mail-Adressen der anderen eintragen. Die Eingeladenen bekommen eine Mail und müssen sich beim Öffnen anmelden.
- **Ohne Anmeldung**: Unter **Sharing** auf „This app is public and searchable“ stellen. Dann kann jeder mit dem Link die App öffnen, der Code im Repo bleibt trotzdem privat. In der App stehen keine Namen und keine Buchungsnummern, nur Orte und Pläne.

Für eine Gruppe am Handy ist der öffentliche Link meist einfacher.

Pro Konto darf nur eine App aus einem privaten Repo privat geschaltet sein. Öffentlich geschaltete Apps zählen nicht mit.

## 4. Gut zu wissen

- Nach 12 Stunden ohne Aufruf schläft die App ein. Wer sie dann öffnet, sieht einen Knopf zum Aufwecken, danach dauert es kurz. Am Morgen einmal öffnen reicht.
- Jeder Push auf `main` aktualisiert die App von selbst.
- Wo kein Netz ist (Zion, Mojave, Big Sur), hilft die App nicht. Dafür ist `dist/roadtrip-offline.html` gedacht. Die Datei per AirDrop oder Messenger verschicken und in der Dateien-App speichern.

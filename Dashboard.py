"""
Studien-Dashboard für den Bachelor Cyber Security.

Dieser Code implementiert einen Dashboard-Prototypen, der:
- alle Module des Studiengangs als Objekte abbildet,
- den Studienfortschritt (ECTS und Noten) berechnet,
- Daten in einer SQLite-Datenbank persistiert und wieder lädt,
- einen grafischen Überblick über den Studienfortschritt mit Tkinter und Matplotlib darstellt.

Das Skript vereint Datenmodell, Datenbanklogik und GUI in einer Datei (main.py),
entsprechend der in Phase 2 entwickelten Gesamtarchitektur.
"""

# - Datenpakete importieren -

from __future__ import annotations                  # Verhindert Fehler bei gegenseitigen Klassenreferenzen
import random                                       # Für zufälliges Motivationszitat
import time                                         # Für Verzerrungseffekt
import sqlite3                                      # Stellt Verbindung zwischen Python-Programm und SQLite her
from datetime import date                           # Datumsangabe

# - Verbindung zum SQLite Datenbank herstellen -

connection = sqlite3.connect("my_database.db")

cursor = connection.cursor()




# - Tabellen-Struktur in SQLite anlegen -

def init_db(cursor):
    """
        Legt die Tabellenstruktur in der SQLite-Datenbank an, falls sie noch nicht existiert.

        Es werden zwei Tabellen erstellt:
        - modules: Stammdaten zu allen Modulen (Kurs-ID, Name, Semester, ECTS)
        - Pruefungsleistungen: Noten und Prüfungsdaten pro Modul

        Args:
            cursor: SQLite-Cursorobjekt, mit dem SQL-Befehle ausgeführt werden.
        """
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS modules (
            kurs_id VARCHAR(50) PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            semesterzuordnung INT NOT NULL,
            ects INT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pruefungsleistungen (
            id INT AUTO_INCREMENT PRIMARY KEY,
            kurs_id VARCHAR(50) NOT NULL,
            datum DATE NOT NULL,
            note FLOAT,
            CONSTRAINT fk_pruef_modul FOREIGN KEY (kurs_id)
                REFERENCES modules(kurs_id)
                ON DELETE CASCADE,
            CONSTRAINT uc_pruef_modul UNIQUE (kurs_id)
        )
    """)

# Tabellen anlegen
init_db(cursor)
my_db.commit()


# ===================================================================================================================
# Klassen definieren
# ===================================================================================================================


class Student:
    """
        Repräsentiert mich als Student im Studien-Dashboard.

        Attribute:
            name: Vollständiger Name des Studierenden.
            matrikelnummer: Matrikelnummer als eindeutige Kennung.
            module: Liste aller Modul-Objekte, die dem Student zugeordnet sind.
        """
    def __init__(self, name: str, matrikelnummer: str): # self = das aktuelle Objekt, __init__ legt bestimmte parameter an
        """
                Initialisiert einen neuen Student mit Name und Matrikelnummer.

                Args:
                    name: Name des Studierenden.
                    matrikelnummer: Matrikelnummer des Studierenden.
                """
        self.name = name
        self.matrikelnummer = matrikelnummer
        self.module: list[Modul] = []

    def __str__(self):
        """Liefert eine lesbare String-Repräsentation des Studenten."""
        return f"Student: {self.name} (Matr. Nr. {self.matrikelnummer})"


class Modul:
    """
        Repräsentiert ein Studienmodul mit Kurs-ID, Semesterzuordnung und ECTS.

        Attribute:
            name: Lesbarer Name des Moduls.
            kurs_id: Kurs-ID laut Studienplan (z.B. "DLBISIC01").
            semesterzuordnung: Semester, in dem das Modul vorgesehen ist (1–6).
            ects: Anzahl der ECTS-Punkte des Moduls.
            leistung: Optionale Prüfungsleistung (Note und Datum).
            semester: Referenz auf das zugehörige Semester-Objekt.
        """
    def __init__(self, name: str, kurs_id: str, semesterzuordnung: int, ects: int):
        """
                Erstellt ein Modulobjekt.

                Args:
                    name: Name des Moduls.
                    kurs_id: Eindeutige Kurs-ID.
                    semesterzuordnung: Semester, in dem das Modul im Studienplan liegt.
                    ects: ECTS-Punkte des Moduls.

                Raises:
                    ValueError: Wenn ects negativ ist.
                """
        if ects < 0:
            raise ValueError("ECTS dürfen nicht negativ sein.") # Fehler abfangen
        self.name = name
        self.kurs_id = kurs_id
        self.semesterzuordnung = semesterzuordnung
        self.ects = ects
        self.leistung: Pruefungsleistung | None = None  # noch keine Note
        self.semester: Semester | None = None           # wird später zugewiesen

    def leistung_setzen(self, leistung: Pruefungsleistung):
        """
                Verknüpft eine Prüfungsleistung mit diesem Modul.

                Args:
                    leistung: Objekt der Klasse Pruefungsleistung.
                """
        self.leistung = leistung

    def ist_bestanden(self) -> bool:
        """
                Prüft, ob das Modul bestanden ist.

                Returns:
                    True, wenn eine Note vorhanden ist und <= 4.0, sonst False.
                """
        return self.leistung is not None and self.leistung.note is not None and self.leistung.note <= 4.0

    def ist_durchgefallen(self) -> bool:
        """
                Prüft, ob das Modul nicht bestanden ist.

                Returns:
                    True, wenn eine Note vorhanden ist und > 4.0, sonst False.
                """
        return self.leistung is not None and self.leistung.note is not None and self.leistung.note > 4.0

    def anzeigen_status(self) -> str:
        """
                Liefert den Status des Moduls als Text.

                Returns:
                    "bestanden", "nicht bestanden" oder "offen".
                """
        if self.ist_bestanden():
            return "bestanden"
        if self.ist_durchgefallen():
            return "nicht bestanden"
        return "offen"

    def semester_zuweisen(self, semester: Semester):
        """
                Ordnet das Modul einem Semester zu und fügt es der Semesterliste hinzu.

                Args:
                    semester: Semester-Objekt, zu dem das Modul gehören soll.
                """
        self.semester = semester
        semester.modul_hinzufuegen(self)

    def __str__(self):
        """Lesbare Darstellung eines Moduls mit ECTS und Status."""
        return f"{self.kurs_id} – {self.name} ({self.ects} ECTS, {self.anzeigen_status()})"


class Pruefungsleistung:
    """
        Repräsentiert eine Prüfungsleistung zu einem Modul.

        Attribute:
            datum: Datum der Prüfung.
            note: Erreichte Note (1.0–5.0) oder None, falls noch nicht gesetzt.
        """
    def __init__(self, datum: date, note: float | None = None):
        """
                Erstellt eine Prüfungsleistung.

                Args:
                    datum: Prüfungsdatum.
                    note: Prüfungsnote oder None.

                Raises:
                    ValueError: Wenn eine Note außerhalb des Bereichs 1.0–5.0 angegeben wird.
                """
        if note is not None and not (1.0 <= note <= 5.0):
            raise ValueError("Note muss zwischen 1.0 und 5.0 liegen")
        self.note = note
        self.datum = datum

    def __str__(self):
        """Liefert eine lesbare Darstellung mit Datum und Note."""
        n = f"{self.note:.1f}" if self.note is not None else "–"
        return f"Prüfungsleistung am {self.datum.strftime('%d.%m.%Y')} – Note: {n}"


class Studienfortschritt:
    """
        Berechnet Kennzahlen zum Studienfortschritt eines Students.

        Attribute:
            student: Student-Objekt, dessen Module ausgewertet werden.
            studiengang: Name des Studiengangs.
            gesamt_ects: Gesamt-ECTS des Studiengangs.
        """
    def __init__(self, student: Student, studiengang: str, gesamt_ects: int):
        self.student = student
        self.studiengang = studiengang
        self.gesamt_ects = gesamt_ects  # z.B. 180 ECTS

# - Berechnungen -

    def ects_bestanden(self) -> int:
        """
               Berechnet die Summe der bestandenen ECTS.

               Returns:
                   Gesamtzahl der ECTS aller bestandenen Module.
               """
        return sum(m.ects for m in self.student.module if m.ist_bestanden())

    def ects_fortschritt_prozent(self) -> int:
        """
                Berechnet den prozentualen ECTS-Fortschritt.

                Returns:
                    Fortschritt in Prozent (0–100).
                """
        if self.gesamt_ects <= 0:
            return 0
        return round(self.ects_bestanden() / self.gesamt_ects * 100)

    def notendurchschnitt(self) -> float | None:
        """
                Berechnet die Durchschnittsnote über alle bestandenen Module.

                Returns:
                    Durchschnittsnote mit zwei Nachkommastellen oder None,
                    wenn noch keine Noten vorliegen.
                """
        noten = [m.leistung.note for m in self.student.module
                 if m.ist_bestanden() and m.leistung and m.leistung.note is not None]
        return round(sum(noten) / len(noten), 2) if noten else None

# - Zustände -

    def bestandene_module(self) -> list[str]:
        """Gibt eine Liste der Namen aller bestandenen Module zurück."""
        return [m.name for m in self.student.module if m.ist_bestanden()]

    def durchgefallene_module(self) -> list[str]:
        """Gibt eine Liste der Namen aller nicht bestandenen Module zurück."""
        return [m.name for m in self.student.module if m.ist_durchgefallen()]

    def offene_module(self) -> list[str]:
        """Gibt eine Liste der Namen aller noch offenen Module zurück."""
        return [m.name for m in self.student.module
                if not m.ist_bestanden() and not m.ist_durchgefallen()]

# - Counts & Chart-Daten

    def status_counts(self) -> dict[str, int]:
        """
                Zählt, wie viele Module je Status vorhanden sind.

                Returns:
                    Dictionary mit den Schlüsseln "bestanden", "durchgefallen", "offen".
                """
        b = sum(1 for m in self.student.module if m.ist_bestanden())
        d = sum(1 for m in self.student.module if m.ist_durchgefallen())
        o = sum(1 for m in self.student.module
                if not m.ist_bestanden() and not m.ist_durchgefallen())
        return {"bestanden": b, "durchgefallen": d, "offen": o}

# - Ausgabe -

    def __str__(self) -> str:
        """Gibt eine formatierte Übersicht des Studienfortschritts zurück."""
        ects = self.ects_bestanden()
        note = self.notendurchschnitt()
        note_str = f"{note:.2f}" if note is not None else "–"
        counts = self.status_counts()
        return (f"Studienfortschritt von {self.student.name}:\n"
                f"  ➤ ECTS-Fortschritt: {ects} / {self.gesamt_ects} "
                f"({self.ects_fortschritt_prozent()}%)\n"
                f"  ➤ Durchschnittsnote: {note_str}\n"
                f"  ➤ Bestandene Module: {counts['bestanden']}\n"
                f"  ➤ Durchgefallene Module: {counts['durchgefallen']}\n"
                f"  ➤ Offene Module: {counts['offen']}")


class Semester:
    """
        Gruppiert mehrere Module zu einem Studiensemester.

        Attribute:
            nummer: Laufende Nummer des Semesters (z.B. 1–6).
            module: Liste der Module in diesem Semester.
        """
    def __init__(self, nummer: int):
        """
                Erstellt ein Semesterobjekt.

                Args:
                    nummer: Semester-Nummer (1–6).

                Raises:
                    ValueError: Wenn nummer <= 0 ist.
                """
        if nummer <= 0:
            raise ValueError("Semester-Nummer muss größer als 0 sein.")
        self.nummer = nummer
        self.module: list[Modul] = []

    def modul_hinzufuegen(self, modul: "Modul"):
        """
                Fügt ein Modul zur Semesterliste hinzu, falls es noch nicht enthalten ist.

                Args:
                    modul: Modul-Objekt, das hinzugefügt werden soll.
                """
        if modul not in self.module:
            self.module.append(modul)

    def ects_summe(self) -> int:
        """
               Berechnet die Summe der ECTS aller Module dieses Semesters.

               Returns:
                   Summe der ECTS-Punkte.
               """
        return sum(m.ects for m in self.module)

    def __str__(self):
        """Lesbare Darstellung mit Anzahl der Module und ECTS-Summe."""
        return f"Semester {self.nummer}: {len(self.module)} Module, {self.ects_summe()} ECTS"


class MotivationsZitat:
    """
        Verwaltet eine Sammlung an Motivationszitaten und liefert täglich ein Zitat.

        Die Auswahl basiert auf dem Tag des Jahres, sodass das Zitat
        täglich wechselt, aber für einen Tag stabil bleibt.
        """
    def __init__(self):
        self.zitate = [
            "Wege entstehen dadurch, dass man sie geht.",
            "Der einzige Weg, großartige Arbeit zu leisten, ist zu lieben, was man tut.",
            "Es ist nicht von Bedeutung, wie langsam du gehst, solange du nicht stehen bleibst."",
            "Fange nie an, aufzuhören, und höre nie auf, anzufangen.",
            "Ziele sind Träume mit einer Deadline.",
            "Die Zukunft gehört denen, die an die Wahrhaftigkeit ihrer Träume glauben.",
            "Mut steht am Anfang des Handelns, Glück am Ende.",
            "Hindernisse und Schwierigkeiten sind Stufen, auf denen wir in die Höhe steigen.",
            "Machen ist wie wollen, nur krasser.",
            "Stop being lazy. Just do it."
        ]

    def zitat_heute(self) -> str:
        """
                Gibt ein Motivationszitat für den aktuellen Tag zurück.

                Returns:
                    String mit einem Zitat, das vom Tag des Jahres abhängt.
                """
        tag_des_jahres = date.today().timetuple().tm_yday
        index = tag_des_jahres % len(self.zitate)
        return self.zitate[index]

    def __str__(self):
        """Ermöglicht die direkte Ausgabe des aktuellen Tages-Zitats."""
        return self.zitat_heute()



# ===================================================================================================================
# Modul-Daten
# ===================================================================================================================


# - Semester-Objekte anlegen -

sem1 = Semester(1)
sem2 = Semester(2)
sem3 = Semester(3)
sem4 = Semester(4)
sem5 = Semester(5)
sem6 = Semester(6)

# - Module definieren -

modul1  = Modul("Betriebssysteme, Rechnernetze und verteilte Systeme", "DLBIBRVS01", 1, 5)
modul2  = Modul("Einführung in Datenschutz und IT-Sicherheit", "DLBISIC01", 1, 5)
modul3  = Modul("Einführung in die Programmierung mit Python", "DLBDSIPWP01_D", 1, 5)
modul4  = Modul("Wissenschaftliches Arbeiten für IT und Technik", "DLBWIRITT01", 1, 5)
modul5  = Modul("Objektorientierte und funktionale Programmierung mit Python", "DLBDSOOFPP01_D", 1, 5)
modul6  = Modul("Einführung in die Netzwerkforensik", "DLBCSEINF01_D", 2, 5)
modul7  = Modul("Statistik: Wahrscheinlichkeit & deskriptive Statistik", "DLBDSSPDS01_D", 2, 5)
modul8  = Modul("Requirements Engineering", "IREN01", 2, 5)
modul9  = Modul("Agiles Projektmanagement", "DLBDBAPM01", 2, 5)
modul10 = Modul("Mathematik Grundlagen I", "IMT101", 2, 5)
modul11 = Modul("Grundzüge des System-Pentestings", "DLBCSESPB01_D", 3, 5)
modul12 = Modul("Theoretische Informatik & Mathematische Logik", "DLBITIML01", 3, 5)
modul13 = Modul("Social Engineering & Insider Threats", "DLBCSEESE01_D", 3, 5)
modul14 = Modul("Technische & betriebliche IT-Sicherheitskonzeptionen", "DLBCSEEISCO1_D", 3, 5)
modul15 = Modul("Projekt: Social Engineering", "DLBCSEESE02_D", 3, 5)
modul16 = Modul("DevSecOps & Software-Schwachstellen", "DLBCSEDCSW01_D", 4, 5)
modul17 = Modul("Kryptografische Verfahren", "DLBISIC02-01", 4, 5)
modul18 = Modul("Host- und Softwareforensik", "DLBCSEHSF01_D", 4, 5)
modul19 = Modul("Seminar: Aktuelle Themen Computer Science", "DLBCSSCTCS01_D", 4, 5)
modul20 = Modul("SIEM: Einsatz & Konfiguration", "DLBCSEEISC02_D", 4, 5)
modul21 = Modul("Threat Modeling", "DLBCSEET01_D", 5, 5)
modul22 = Modul("Standards der Informationssicherheit", "DLBCSEISS01_D", 5, 5)
modul23 = Modul("Projekt: Threat Modeling", "DLBCSEEFT02_D", 5, 5)
modul24 = Modul("Wahlpflichtmodul A", "UNBEKANNT_A", 5, 5)
modul25 = Modul("Bachelorarbeit", "BBAK01", 6, 10)
modul26 = Modul("Projekt: Allg. Programmierung mit C/C++", "DLBMINPAPCC01", 6, 5)
modul27 = Modul("Wahlpflichtmodul B", "UNBEKANNT_B", 6, 5)
modul28 = Modul("Wahlpflichtbereich C", "UNBEKANNT_C", 6, 5)

# - Module den jeweiligen Semestern im Studienplan zuordnen -

for m in [modul1, modul2, modul3, modul4, modul5]:
    m.semester_zuweisen(sem1)

for m in [modul6, modul7, modul8, modul9, modul10]:
    m.semester_zuweisen(sem2)

for m in [modul11, modul12, modul13, modul14, modul15]:
    m.semester_zuweisen(sem3)

for m in [modul16, modul17, modul18, modul19, modul20]:
    m.semester_zuweisen(sem4)

for m in [modul21, modul22, modul23, modul24]:
    m.semester_zuweisen(sem5)

for m in [modul25, modul26, modul27, modul28]:
    m.semester_zuweisen(sem6)

# Gesamtliste aller Module (wird später für Datenbank genutzt)
module_list = [
    modul1, modul2, modul3, modul4, modul5,
    modul6, modul7, modul8, modul9, modul10,
    modul11, modul12, modul13, modul14, modul15,
    modul16, modul17, modul18, modul19, modul20,
    modul21, modul22, modul23, modul24,
    modul25, modul26, modul27, modul28
]

student1 = Student("Kim Hagenstein", "14149535")
student1.module = module_list

# - Daten in SQLite speichern -

def save_modules_to_db(cursor, module_list):
    """
        Speichert alle Module in die Tabelle 'modules'.

        Bei bereits vorhandenen Kurs-IDs werden die Datensätze aktualisiert.

        Args:
            cursor: SQLite-Cursorobjekt.
            module_list: Liste von Modul-Objekten, die in die Datenbank geschrieben werden sollen.
        """
    for m in module_list:
        cursor.execute("""
            INSERT INTO modules (kurs_id, name, semesterzuordnung, ects)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                name = VALUES(name),
                semesterzuordnung = VALUES(semesterzuordnung),
                ects = VALUES(ects)
        """, (m.kurs_id, m.name, m.semesterzuordnung, m.ects))

    my_db.commit()

save_modules_to_db(cursor, module_list)

# - bisherige Leistungen (bestandene und offene Module) -

modul1.leistung_setzen(Pruefungsleistung(date(2024, 12, 7), note=2.3))
modul2.leistung_setzen(Pruefungsleistung(date(2025, 4, 26), note=1.7))
modul3.leistung_setzen(Pruefungsleistung(date(2025, 8, 24), note=2.3))
modul4.leistung_setzen(Pruefungsleistung(date(2025, 1, 30), note=1.7))
# modul5 offen
modul6.leistung_setzen(Pruefungsleistung(date(2025, 9, 29), note=3.7))
modul7.leistung_setzen(Pruefungsleistung(date(2025, 8, 30), note=2.7))
# modul 8 bis 28 offen

def save_pruefungsleistungen_to_db(cursor, module_list):
    """
        Speichert alle vorhandenen Prüfungsleistungen in der Datenbank.

        Für jedes Modul, das eine Prüfungsleistung besitzt, wird ein Datensatz
        in der Tabelle 'pruefungsleistungen' angelegt oder – falls bereits vorhanden –
        das Prüfungsdatum und die Note aktualisiert.

        Args:
            cursor: SQLite-Cursorobjekt zum Ausführen der SQL-Befehle.
            module_list: Liste aller Modul-Objekte, deren Prüfungsleistungen
                         gespeichert werden sollen.
        """
    for m in module_list:
        if m.leistung is not None:
            # INSERT, bei vorhandener kurs_id werden Datum und Note aktualisiert
            cursor.execute("""
                INSERT INTO pruefungsleistungen (kurs_id, datum, note)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    datum = VALUES(datum),
                    note = VALUES(note)
            """, (m.kurs_id, m.leistung.datum, m.leistung.note))
    # Änderungen dauerhaft in der Datenbank speichern
    my_db.commit()
# Beim Start: Prüfungsleistungen einmal in die Datenbank schreiben/aktualisieren
save_pruefungsleistungen_to_db(cursor, module_list)

# - Beim Start die Noten aus SQLite laden -

def load_pruefungsleistungen_from_db(cursor, module_list):
    """
        Lädt alle vorhandenen Prüfungsleistungen aus der Datenbank
        und verknüpft sie mit den entsprechenden Modul-Objekten.

        Args:
            cursor: SQLite-Cursorobjekt.
            module_list: Liste aller Modul-Objekte, die über kurs_id identifiziert werden.
        """
    # Mapping von kurs_id -> Modul-Objekt
    module_by_kurs = {m.kurs_id: m for m in module_list}

    cursor.execute("SELECT kurs_id, datum, note FROM pruefungsleistungen")
    rows = cursor.fetchall()

    for kurs_id, datum, note in rows:
        modul = module_by_kurs.get(kurs_id)
        if modul is not None:
            modul.leistung_setzen(Pruefungsleistung(datum, note))

# - Immer beim Start aus der DB laden -

load_pruefungsleistungen_from_db(cursor, module_list)

# - Kennzahlen berechnen und Konsolenausgabe für Testzwecke -

fort = Studienfortschritt(student1, studiengang="Bachelor Cyber Security", gesamt_ects=180)
motiv = MotivationsZitat()

# Übersicht zur Kontrolle in der Konsole ausgeben, bevor die GUI gestartet wird
print(student1)
print("Bestandene Module:", fort.bestandene_module())
print("Offene Module:", fort.offene_module())
print("Durchgefallene Module:", fort.durchgefallene_module())
print("ECTS-Fortschritt:", fort.ects_bestanden(), "von", fort.gesamt_ects, f"({fort.ects_fortschritt_prozent()}%)")
print("Durchschnittsnote:", fort.notendurchschnitt())
print("Gesamtfortschritt (Anzeige):", f"{fort.ects_fortschritt_prozent()} %")
print(f"\n{motiv.zitat_heute()}")

# - Datenbankverbindung schließen -

cursor.close()
my_db.close()


# ===================================================================================================================
# Tkinter-Dashboard-GUI
# ===================================================================================================================


# - zusätzliche Datenpakete für meine Benutzeroberfläche -

import tkinter as tk
from tkinter import ttk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# - Farbpalette für Grundfarben -

PALETTE = {
    # Flächen
    "bg_main":   "#8C8C8C",  # sehr helles Grau, Hintergrund
    "bg_panel":  "#636363",  # leicht dunkler für Paneele/Karten
    "bg_elev":   "#8B7D7B",  # erhöhte Flächen (Header/Sidebar)

    # Text
    "fg_text":   "#FFFAFA",  # hellgrau
    "fg_muted":  "#CDC9C9",  # sekundär/abgeschwächt

    # Akzente
    "accent":    "#38bdf8",  # Cyan (modern, „Cyber“-Vibe)
    "accent_alt":"#22d3ee",  # helleres Cyan für aktive Elemente

    # Statusfarben
    "bestanden": "#22c55e", # Grün für den Erfolg
    "offen":     "#9ca3af", # Grau, noch offen, neutral

    # Rahmen
    "line":      "#1f2937" # dezente Trennlinie
}

# === Grid-Flacker-Effekt beim Start ===

def start_grid_flash(root, duration_ms=600, cell_size=40, interval_ms=80):
    """
        Zeigt beim Start des Dashboards einen kurzen „Grid-Flacker-Effekt“.

        Ein transparentes Canvas mit Linien (Gitternetz) legt sich über die
        Oberfläche und wechselt für kurze Zeit die Linienfarbe. Dadurch
        entsteht ein futuristischer Lade-/Scan-Effekt, bevor die GUI sichtbar wird.

        Args:
            root: Hauptfenster der Tkinter-Anwendung.
            duration_ms: Gesamtdauer des Effekts in Millisekunden.
            cell_size: Abstand der Linien im Gitternetz.
            interval_ms: Zeitabstand zwischen den Farbwechseln.
        """

    # Stellt sicher, dass die Fenstermaße vollständig berechnet sind
    root.update_idletasks()

    # Fenstergröße ermitteln (Fallbacks, falls Werte beim Start noch 0 wären)
    width = root.winfo_width() or 1280
    height = root.winfo_height() or 720

    # Canvas über das gesamte Fenster legen (schwarze Fläche mit Grid)
    canvas = tk.Canvas(
        root,
        width=width,
        height=height,
        bg=PALETTE["bg_main"],
        highlightthickness=0,
        bd=0
    )
    # Vorne platzieren
    canvas.place(x=0, y=0, relwidth=1, relheight=1)

    # Grid-Farben
    color1 = "#1f2937"   # dunkles Grau-Blau
    color2 = "#4b5563"   # etwas heller
    color3 = "#22d3ee"   # kurzer Cyan-Blitz

    # Horizontale Linien
    for y in range(0, height, cell_size):
        canvas.create_line(
            0, y, width, y,
            fill=color1,
            width=1,
            tags="grid"
        )

    # Vertikale Linien
    for x in range(0, width, cell_size):
        canvas.create_line(
            x, 0, x, height,
            fill=color1,
            width=1,
            tags="grid"
        )

    start_time = time.time()

    def flash():
        elapsed = (time.time() - start_time) * 1000  # in ms
        if elapsed >= duration_ms:
            canvas.destroy()
            return

        phase = int(elapsed) % (interval_ms * 3)

        # Phase wechselt die Grid-Farbe → Flacker-Effekt
        if phase < interval_ms:
            canvas.itemconfig("grid", fill=color1)
        elif phase < interval_ms * 2:
            canvas.itemconfig("grid", fill=color2)
        else:
            canvas.itemconfig("grid", fill=color3)

        root.after(interval_ms, flash)

    flash()

# === Scanline-Effekt beim Start ===

def start_scanline_effect(root, duration_ms=1500, interval_ms=15):
    root.update_idletasks()

    width = root.winfo_width() or 1280
    height = root.winfo_height() or 720

    line_height = 6  # Höhe der Scan-Linie

    scanline = tk.Frame(
        root,
        bg="#ff6b00",
        height=line_height
    )
    scanline.place(x=0, y=-line_height, width=width)

    start_time = time.time()
    start_y = -line_height
    end_y = height + line_height

    orange1 = "#ff3b1f"   # helles Rot-Orange
    orange2 = "#ff6600"   # intensives Orange
    orange3 = "#ff8c1a"   # warmes Orange

    def move():
        elapsed = (time.time() - start_time) * 1000
        if elapsed >= duration_ms:
            scanline.destroy()
            return

        # Fortschritt von 0..1
        t = elapsed / duration_ms
        y = start_y + t * (end_y - start_y)
        scanline.place_configure(y=int(y))

        # Pulsierender Glow-Effekt
        phase = int(elapsed) % 180
        if phase < 60:
            scanline.configure(bg=orange1)
        elif phase < 120:
            scanline.configure(bg=orange2)
        else:
            scanline.configure(bg=orange3)

        root.after(interval_ms, move)

    move()

# === Flacker-Effekt für den Header-Titel ===

def start_title_glitch(label, duration_ms=2500, interval_ms=80):

    end_time = time.time() + duration_ms / 1000.0

    def glitch():
        if time.time() >= end_time:
            label.config(fg="#94a3b8") # Originalfarbe wiederherstellen
            return

        # Wechselnde Farben
        glitch_colors = [
            "#000000",  # Schwarz
            "#000000",
            "#000000",
            "#8b3626",  # Rot
            "#94a3b8"   # Originalfarbe
        ]

        label.config(fg=random.choice(glitch_colors))

        # Nächster "Frame"
        label.after(interval_ms, glitch)

    glitch()

# ===== Konfiguration Hauptfenster =====

root = tk.Tk()                                       # Erstellt das Hauptfenster meiner Anwendung
root.title("Willkommen auf deinem Dashboard Kim!")
root.geometry("1280x720")                            # Hauptfenstergröße in Pixel / Breite x Höhe
root.configure(bg=PALETTE["bg_main"])                # Hintergrundfarbe des Hauptfensters

# - Header -

def create_header(root):
    """
        Erstellt den oberen Header-Bereich des Dashboards.

        Der Header enthält:
        - einen breiten Titelbereich ("Leistungsmonitor │ Cyber Security"),
        - eine dezente Unterstreichung als optische Trennung zum restlichen Inhalt.

        Args:
            root: Hauptfenster der Tkinter-Anwendung.

        Returns:
            Tuple (frame_header, lbl_title):
                frame_header: Das Frame, in dem der komplette Header liegt.
                lbl_title:    Das Label-Objekt für den Titel (wird für Animationen genutzt).
        """

    # Übergeordneter Header-Frame (horizontale Leiste oben)
    frame_header = tk.Frame(root, bg=PALETTE["bg_elev"], height=80)
    frame_header.pack(fill="x") # fill, füllt den Frame, entweder x-Achse, y-Achse oder both (Breite und Höhe)

    # Titel zentriert
    lbl_title = tk.Label(
        frame_header,
        text="Leistungsmonitor          │           Cyber Security",
        bg=PALETTE["bg_elev"],
        fg="#94a3b8",
        font=("Segoe UI Semibold", 48)
    )
    lbl_title.pack(pady=(18, 12)) # Abstand ober/unter für bessere Optik

    # feine Unterstreichungslinie unter dem Header (optischer Abschnitt)
    underline = tk.Frame(
        root,
        bg="#000000",
        height=1
    )
    underline.pack(fill="x")

    # Zurückgeben, damit andere Funktionen (z. B. der Glitch-Effekt)
    # den Header später ansprechen können
    return frame_header, lbl_title

# Header in das Fenster einfügen
header_frame, header_label = create_header(root) # Header einfügen

# ===== Frames definieren, Layout-Aufteilung =====

# - Linke Seitenansicht (Modulübersicht) -

# - Popup-Fenster für jeweiligen Modulstatus -

def get_modules_by_status(status: str) -> list[Modul]:
    """
        Filtert alle Module des Studenten anhand ihres Status.

        Args:
            status: Einer der drei möglichen Modulzustände:
                    "bestanden", "offen", "nicht bestanden".

        Returns:
            Liste aller Modul-Objekte, deren Status dem gewünschten entspricht.
        """
    return [m for m in student1.module if m.anzeigen_status() == status]

def show_status_popup(status: str):
    """
        Öffnet ein kleines Popup-Fenster, das alle Module eines bestimmten Status anzeigt.

        Das Popup wird genutzt, wenn der Benutzer im linken Dashboard-Bereich
        auf "Bestanden", "Offen" oder "Durchgefallen" klickt.

        Args:
            status: Modulstatus, der angezeigt werden soll.
        """

    # Mapping für lesbare Fenstertitel je nach Status
    titel_map = {
        "bestanden": "Bestandene Module",
        "offen": "Offene Module",
        "nicht bestanden": "Nicht bestandene Module"
    }

    module_liste = get_modules_by_status(status)

    # Neues Fenster oben auf der bestehenden GUI
    win = tk.Toplevel(root)
    win.title(titel_map.get(status, "Module"))
    win.configure(bg=PALETTE["bg_panel"])

    # Überschrift
    lbl_title = tk.Label(
        win,
        text=titel_map.get(status, "Module"),
        bg=PALETTE["bg_panel"],
        fg=PALETTE["fg_text"],
        font=("Segoe UI Semibold", 14)
    )
    lbl_title.pack(padx=16, pady=(12, 6))

    # Trennlinie
    tk.Frame(win, bg=PALETTE["line"], height=2).pack(fill="x", padx=16, pady=(0, 8))

    # Inhalt
    if module_liste:
        for m in module_liste:

            if m.leistung is not None:
                # Datum formatieren
                datum_str = m.leistung.datum.strftime("%d.%m.%Y")
                if m.leistung.note is not None:
                    note_str = f"{m.leistung.note:.1f}"
                    text = f"• {m.name} – Note {note_str} (Prüfung am {datum_str})"
                else:
                    text = f"• {m.name} – Prüfung am {datum_str}, Note noch nicht eingetragen"
            else:
                text = f"• {m.name} – noch keine Prüfungsleistung erfasst"

            tk.Label(
                win,
                text=text,
                bg=PALETTE["bg_panel"],
                fg=PALETTE["fg_muted"],
                font=("Segoe UI", 11),
                anchor="w",
                justify="left",
                wraplength=380
            ).pack(fill="x", padx=20, pady=2)
    else:
        tk.Label(
            win,
            text="Keine Module in diesem Status.",
            bg=PALETTE["bg_panel"],
            fg=PALETTE["fg_muted"],
            font=("Segoe UI", 11)
        ).pack(padx=20, pady=10)

    # Größe
    win.minsize(420, 120)

def create_left_panel(fenster):
    """
        Erstellt den linken Seitenbereich des Dashboards.

        Dieser Bereich zeigt:
        - den Titel „Modulübersicht“,
        - die drei klickbaren Statuslabels („Bestanden“, „Offen“, „Durchgefallen“),
        - ein Kreisdiagramm über die Modulverteilung nach Status.

        Args:
            fenster: Übergeordneter Container.

        Returns:
            frame_left: Das erstellte linke Panel als Tkinter-Frame.
        """

    # Haupt-Frame für die linke Spalte (feste Breite, vertikale Aufteilung)
    frame_left = tk.Frame(
        fenster,
        bg=PALETTE["bg_panel"],
        width=420,
        height=530
    )
    frame_left.pack(side="left", fill="y", expand=False, padx=(0, 16), pady=(0, 0))

    # verhindert, dass Tkinter die Größe automatisch an den Inhalt anpasst
    frame_left.pack_propagate(False)

    # Titel der linken Spalte ("Modulübersicht")
    tk.Label(
        frame_left, text="Modulübersicht",
        bg=PALETTE["bg_panel"], fg="#334155",
        font=("Segoe UI Semibold", 40)
    ).pack(pady=(20, 12))

    # Untercontainer für die drei Status-Labels (Bestanden/offen/durchgefallen)
    status_frame = tk.Frame(frame_left, bg=PALETTE["bg_panel"])
    status_frame.pack(pady=(5, 10))

    # Bestanden (klickbar)
    lbl_bestanden = tk.Label(
        status_frame,
        text="Bestanden",
        bg=PALETTE["bg_panel"],
        fg="#458b74",
        font=("Segoe UI", 14),
        cursor="hand2"  # Hand-Cursor → wirkt interaktiv
    )
    lbl_bestanden.pack(side="left", padx=10)
    lbl_bestanden.bind(
        "<Button-1>",
        lambda event: show_status_popup("bestanden")
    )

    # Offen (klickbar)
    lbl_offen = tk.Label(
        status_frame,
        text="Offen",
        bg=PALETTE["bg_panel"],
        fg=PALETTE["fg_muted"],
        font=("Segoe UI", 14),
        cursor="hand2"
    )
    lbl_offen.pack(side="left", padx=10)
    lbl_offen.bind(
        "<Button-1>",
        lambda event: show_status_popup("offen")
    )

    # Durchgefallen (klickbar)
    lbl_durch = tk.Label(
        status_frame,
        text="Durchgefallen",
        bg=PALETTE["bg_panel"],
        fg="#fca5a5",
        font=("Segoe UI", 14),
        cursor="hand2"
    )
    lbl_durch.pack(side="left", padx=10)
    lbl_durch.bind(
        "<Button-1>",
        lambda event: show_status_popup("nicht bestanden")
    )

    # - Daten aus Studienfortschritt -

    counts = fort.status_counts()

    werte = []
    farben = []

    if counts["bestanden"] > 0:
        werte.append(counts["bestanden"])
        farben.append("#458b74")

    if counts["offen"] > 0:
        werte.append(counts["offen"])
        farben.append("#9ca3af")

    if counts["durchgefallen"] > 0:
        werte.append(counts["durchgefallen"])
        farben.append("#fca5a5")

    # Kreisdiagramm
    fig = Figure(figsize=(3.4, 3.4), dpi=100)       # Grundfläche für das Diagramm, dpi = Pixelauflösung
    ax = fig.add_subplot(111)                       # Achse, auf der das Diagramm gezeichnet wird (1 Zeile, 1 Spalte)

    fig.patch.set_facecolor(PALETTE["bg_panel"])    # Hintergrundfarbe
    ax.set_facecolor(PALETTE["bg_panel"])

    ax.pie(                                         # Kreisdiagramm zeichnen
        werte,
        colors=farben,
        autopct="%1.0f%%",                          # Prozentzahl wird angezeigt, ohne Nachkommastellen
        startangle=90,
        textprops={"color": "#e5e7eb", "fontsize": 10}
    )

    canvas = FigureCanvasTkAgg(fig, master=frame_left)              # Erstellung Zeichenfläche für tkinter
    canvas_widget = canvas.get_tk_widget()                          # Tkinter-kompatibles Objekt
    canvas_widget.pack(fill="both", expand=True, padx=10, pady=10)  # Einfügen in Layout
    canvas.draw()                                                   # Zeichnet das Diagramm sichtbar ein

    return frame_left

# - Rechte Seitenansicht (Überblick Studienfortschritte) -

def create_right_panel(fenster, semester):
    """
        Erzeugt die rechte Dashboard-Seite mit Gesamtfortschritt, Notendurchschnitt
        und einem Donut-Diagramm für das gewählte Semester.

        Args:
            fenster:  Tkinter-Frame, in das der Bereich eingebettet wird.
            semester: Semester-Objekt, dessen ECTS-Fortschritt visualisiert werden soll.

        Returns:
            Das erstellte Frame-Objekt für die rechte Seite.
        """
    frame_right = tk.Frame(
        fenster,
        bg=PALETTE["bg_panel"],
        width=750,
        height=530
    )
    frame_right.pack(side="right", fill="y", expand=False, padx=(0, 0), pady=(0, 0))
    frame_right.pack_propagate(False)

    # Titel
    tk.Label(
        frame_right,
        text="Studienfortschritt",
        bg=PALETTE["bg_elev"],
        fg="#334155",
        font=("Segoe UI Semibold", 40)
    ).pack(pady=(25, 10))

    # Trennlinie unter dem Titel
    tk.Frame(
        frame_right,
        bg=PALETTE["line"],
        height=2
    ).pack(fill="x", padx=20, pady=(0, 20))

    # - Konfiguration Progressbar (Gesamtfortschritt) -

    gesamtfortschritt = fort.ects_fortschritt_prozent() # Daten aus Datenbank

    # Container für alles in einer Zeile
    progress_container = tk.Frame(
        frame_right,
        bg=PALETTE["bg_elev"]
    )
    progress_container.pack(pady=(20, 30), fill="x", padx=40)

    # Style für Progressbar
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(
        "Cyber.Horizontal.TProgressbar",
        troughcolor=PALETTE["bg_panel"],
        background="#38bdf8",              # Leuchtendes Blau
        thickness=22,
        bordercolor=PALETTE["fg_muted"],
        relief="flat"
    )

    # Label links
    lbl_text = tk.Label(
        progress_container,
        text="Gesamtfortschritt",
        bg=PALETTE["bg_elev"],
        fg=PALETTE["fg_muted"],
        font=("Segoe UI Semibold", 18)
    )
    lbl_text.pack(side="left", padx=(0, 15))

    # Balken in der Mitte
    progressbar = ttk.Progressbar(
        progress_container,
        style="Cyber.Horizontal.TProgressbar",
        orient="horizontal",
        mode="determinate",
        length=260
    )
    progressbar.pack(side="left", expand=False, fill="none")

    # Prozent rechts
    lbl_percent = tk.Label(
        progress_container,
        text=f"{gesamtfortschritt} %",
        bg=PALETTE["bg_elev"],
        fg=PALETTE["fg_muted"],
        font=("Segoe UI", 13)
    )
    lbl_percent.pack(side="left", padx=(15, 0))

# - Notendurchschnitt -

    durchschnitt = fort.notendurchschnitt() or 0 # Wert aus Datenbank

    # Container für den gesamten Abschnitt
    note_container = tk.Frame(
        frame_right,
        bg=PALETTE["bg_elev"]
    )
    note_container.pack(pady=(0, 30), anchor="w", padx=40)

    # Titel
    tk.Label(
        note_container,
        text="Notendurchschnitt",
        bg=PALETTE["bg_elev"],
        fg=PALETTE["fg_muted"],
        font=("Segoe UI Semibold", 18)
    ).pack(anchor="w", pady=(0, 5))

    # Platzierung Wert Notendurchschnitt
    lbl_note = tk.Label(
        note_container,
        text=f"{durchschnitt:.1f}",
        bg=PALETTE["bg_elev"],
        fg="#8b5cf6",
        font=("Segoe UI Bold", 22)
    )
    lbl_note.pack(anchor="w", pady=(0, 3), padx=(35, 0))

    # Unterstreichung des Wertes
    line = tk.Frame(
        note_container,
        bg=PALETTE["line"],
        height=3,
        width=120
    )
    line.pack(anchor="w")

    # - Donut-Diagramm für ECTS-Punkte-Fortschritt im aktuellen Semester -

    ects_gesamt_sem = semester.ects_summe()
    ects_bestanden_sem = sum(m.ects for m in semester.module if m.ist_bestanden())
    ects_offen_sem = max(ects_gesamt_sem - ects_bestanden_sem, 0)

    if ects_gesamt_sem > 0:
        donut_container = tk.Frame(
            frame_right,
            bg=PALETTE["bg_elev"]
        )
        donut_container.pack(anchor="w", padx=40, pady=(10, 20))

        # Titel
        tk.Label(
            donut_container,
            text=f"ECTS-Punkte-Fortschritt Semester {semester.nummer}",
            bg=PALETTE["bg_elev"],
            fg=PALETTE["fg_muted"],
            font=("Segoe UI Semibold", 18)
        ).pack(anchor="w", pady=(0, 10))

        # Werte und Farben
        werte_sem = [ects_bestanden_sem, ects_offen_sem]
        farben_sem = ["#ff66cc", "#4b5563"]  # Cyber-Pink + Dunkelgrau

        # Donut-Diagramm erzeugen
        fig2 = Figure(figsize=(4.2, 4.2), dpi=100)
        ax2 = fig2.add_subplot(111)
        fig2.patch.set_facecolor(PALETTE["bg_elev"])
        ax2.set_facecolor(PALETTE["bg_elev"])

        # Donut zeichnen
        wedges, _ = ax2.pie(
            werte_sem,
            colors=farben_sem,
            startangle=90,
            wedgeprops={"width": 0.35}
        )

        # ECTS-Punkte-Stand in der Mitte des Donuts
        ax2.text(
            0, 0,
            f"{ects_bestanden_sem}/{ects_gesamt_sem}\nECTS",
            ha='center',
            va='center',
            fontsize=10,
            color="#708090",
            fontweight='bold'
        )

        # in Tkinter einbetten
        donut_canvas = FigureCanvasTkAgg(fig2, master=donut_container)
        donut_widget = donut_canvas.get_tk_widget()
        donut_widget.pack(anchor="w")
        donut_canvas.draw()

    # - Dynamische Anzeige aktualisieren -

    progressbar["value"] = gesamtfortschritt
    lbl_percent["text"] = f"{gesamtfortschritt} %"
    lbl_note["text"] = f"{durchschnitt:.1f}"

    return frame_right

# - Container unter dem Header konfigurieren -

content = tk.Frame(root, bg=PALETTE["bg_main"])
content.pack(fill="both", expand=True, padx=16, pady=(16, 0))

bottom_bar = tk.Frame(root, bg=PALETTE["bg_main"])
bottom_bar.pack(fill="x", pady=(10, 10))

# - Linke und Rechte Spalte in den Content-Container setzen -

create_left_panel(content)
create_right_panel(content, sem1)

# - Motivationszitat -

zitat_label = tk.Label(
    bottom_bar,
    text=motiv.zitat_heute(),
    bg=PALETTE["bg_main"],
    fg="#94a3b8",
    font=("Book Antiqua", 19, "italic")
)
zitat_label.pack(side="right")

# Flacker-Effekt
start_grid_flash(root, duration_ms=600, cell_size=40, interval_ms=80)

# Scanline von oben nach unten
start_scanline_effect(root, duration_ms=1500, interval_ms=15)

# Titel flackern lassen
start_title_glitch(header_label, duration_ms=2500)

root.mainloop() # mainloop hält das Fenster offen und interaktiv, GUI starten
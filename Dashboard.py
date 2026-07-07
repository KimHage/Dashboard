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

# - zusätzliche Datenpakete für meine Benutzeroberfläche -
import tkinter as tk
from tkinter import ttk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# - Verbindung zum SQLite Datenbank herstellen -

connection = sqlite3.connect("my_database.db")
cursor = connection.cursor()

# - Tabellen-Struktur in SQLite anlegen -

def init_db(cursor):
    """
        Legt die Tabellenstruktur in der SQLite-Datenbank an, falls sie noch nicht existiert.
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
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
connection.commit()


# ===================================================================================================================
# Klassen definieren
# ===================================================================================================================

class Student:
    def __init__(self, name: str, matrikelnummer: str):
        self.name = name
        self.matrikelnummer = matrikelnummer
        self.module: list[Modul] = []

    def __str__(self):
        return f"Student: {self.name} (Matr. Nr. {self.matrikelnummer})"


class Modul:
    def __init__(self, name: str, kurs_id: str, semesterzuordnung: int, ects: int):
        if ects < 0:
            raise ValueError("ECTS dürfen nicht negativ sein.")
        self.name = name
        self.kurs_id = kurs_id
        self.semesterzuordnung = semesterzuordnung
        self.ects = ects
        self.leistung: Pruefungsleistung | None = None
        self.semester: Semester | None = None

    def leistung_setzen(self, leistung: Pruefungsleistung):
        self.leistung = leistung

    def ist_bestanden(self) -> bool:
        return self.leistung is not None and self.leistung.note is not None and self.leistung.note <= 4.0

    def ist_durchgefallen(self) -> bool:
        return self.leistung is not None and self.leistung.note is not None and self.leistung.note > 4.0

    def anzeigen_status(self) -> str:
        if self.ist_bestanden():
            return "bestanden"
        if self.ist_durchgefallen():
            return "nicht bestanden"
        return "offen"

    def semester_zuweisen(self, semester: Semester):
        self.semester = semester
        semester.modul_hinzufuegen(self)

    def __str__(self):
        return f"{self.kurs_id} – {self.name} ({self.ects} ECTS, {self.anzeigen_status()})"


class Pruefungsleistung:
    def __init__(self, datum: date, note: float | None = None):
        if note is not None and not (1.0 <= note <= 5.0):
            raise ValueError("Note muss zwischen 1.0 und 5.0 liegen")
        self.note = note
        self.datum = datum

    def __str__(self):
        n = f"{self.note:.1f}" if self.note is not None else "–"
        return f"Prüfungsleistung am {self.datum.strftime('%d.%m.%Y')} – Note: {n}"


class Studienfortschritt:
    def __init__(self, student: Student, studiengang: str, gesamt_ects: int):
        self.student = student
        self.studiengang = studiengang
        self.gesamt_ects = gesamt_ects

    def ects_bestanden(self) -> int:
        return sum(m.ects for m in self.student.module if m.ist_bestanden())

    def ects_fortschritt_prozent(self) -> int:
        if self.gesamt_ects <= 0:
            return 0
        return round(self.ects_bestanden() / self.gesamt_ects * 100)

    def notendurchschnitt(self) -> float | None:
        noten = [m.leistung.note for m in self.student.module
                 if m.ist_bestanden() and m.leistung and m.leistung.note is not None]
        return round(sum(noten) / len(noten), 2) if noten else None

    def bestandene_module(self) -> list[str]:
        return [m.name for m in self.student.module if m.ist_bestanden()]

    def durchgefallene_module(self) -> list[str]:
        return [m.name for m in self.student.module if m.ist_durchgefallen()]

    def offene_module(self) -> list[str]:
        return [m.name for m in self.student.module
                if not m.ist_bestanden() and not m.ist_durchgefallen()]

    def status_counts(self) -> dict[str, int]:
        b = sum(1 for m in self.student.module if m.ist_bestanden())
        d = sum(1 for m in self.student.module if m.ist_durchgefallen())
        o = sum(1 for m in self.student.module
                if not m.ist_bestanden() and not m.ist_durchgefallen())
        return {"bestanden": b, "durchgefallen": d, "offen": o}

    def __str__(self) -> str:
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
    def __init__(self, nummer: int):
        if nummer <= 0:
            raise ValueError("Semester-Nummer muss größer als 0 sein.")
        self.nummer = nummer
        self.module: list[Modul] = []

    def modul_hinzufuegen(self, modul: "Modul"):
        if modul not in self.module:
            self.module.append(modul)

    def ects_summe(self) -> int:
        return sum(m.ects for m in self.module)

    def __str__(self):
        return f"Semester {self.nummer}: {len(self.module)} Module, {self.ects_summe()} ECTS"


class MotivationsZitat:
    def __init__(self):
        self.zitate = [
            "Wege entstehen dadurch, dass man sie geht.",
            "Der einzige Weg, großartige Arbeit zu leisten, ist zu lieben, was man tut.",
            "Es ist nicht von Bedeutung, wie langsam du gehst, solange du nicht stehen bleibst.",
            "Fange nie an, aufzuhören, und höre nie auf, anzufangen.",
            "Ziele sind Träume mit einer Deadline.",
            "Die Zukunft gehört denen, die an die Wahrhaftigkeit ihrer Träume glauben.",
            "Mut steht am Anfang des Handelns, Glück am Ende.",
            "Hindernisse und Schwierigkeiten sind Stufen, auf denen wir in die Höhe steigen.",
            "Machen ist wie wollen, nur krasser.",
            "Stop being lazy. Just do it."
        ]

    def zitat_heute(self) -> str:
        tag_des_jahres = date.today().timetuple().tm_yday
        index = tag_des_jahres % len(self.zitate)
        return self.zitate[index]

    def __str__(self):
        return self.zitat_heute()



# ===================================================================================================================
# Modul-Daten
# ===================================================================================================================

sem1 = Semester(1)
sem2 = Semester(2)
sem3 = Semester(3)
sem4 = Semester(4)
sem5 = Semester(5)
sem6 = Semester(6)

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

def save_modules_to_db(cursor, module_list):
    for m in module_list:
        cursor.execute("""
            INSERT INTO modules (kurs_id, name, semesterzuordnung, ects)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(kurs_id) DO UPDATE SET
                name = excluded.name,
                semesterzuordnung = excluded.semesterzuordnung,
                ects = excluded.ects
        """, (m.kurs_id, m.name, m.semesterzuordnung, m.ects))
    connection.commit()

save_modules_to_db(cursor, module_list)

modul1.leistung_setzen(Pruefungsleistung(date(2024, 12, 7), note=2.3))
modul2.leistung_setzen(Pruefungsleistung(date(2025, 4, 26), note=1.7))
modul3.leistung_setzen(Pruefungsleistung(date(2025, 8, 24), note=2.3))
modul4.leistung_setzen(Pruefungsleistung(date(2025, 1, 30), note=1.7))
modul6.leistung_setzen(Pruefungsleistung(date(2025, 9, 29), note=3.7))
modul7.leistung_setzen(Pruefungsleistung(date(2025, 8, 30), note=2.7))

def save_pruefungsleistungen_to_db(cursor, module_list):
    for m in module_list:
        if m.leistung is not None:
            cursor.execute("""
                INSERT INTO pruefungsleistungen (kurs_id, datum, note)
                VALUES (?, ?, ?)
                ON CONFLICT(kurs_id) DO UPDATE SET
                    datum = excluded.datum,
                    note = excluded.note
            """, (m.kurs_id, m.leistung.datum, m.leistung.note))
    connection.commit()

save_pruefungsleistungen_to_db(cursor, module_list)

def load_pruefungsleistungen_from_db(cursor, module_list):
    module_by_kurs = {m.kurs_id: m for m in module_list}
    cursor.execute("SELECT kurs_id, datum, note FROM pruefungsleistungen")
    rows = cursor.fetchall()
    
    # Text in date formatieren, da SQLite das Datum als String zurückgibt
    for kurs_id, datum_str, note in rows:
        modul = module_by_kurs.get(kurs_id)
        if modul is not None:
            # Datum parsen (YYYY-MM-DD format von SQLite)
            if isinstance(datum_str, str):
                try:
                    datum = date.fromisoformat(datum_str)
                except ValueError:
                    datum = date.today()
            else:
                datum = datum_str
                
            modul.leistung_setzen(Pruefungsleistung(datum, note))

load_pruefungsleistungen_from_db(cursor, module_list)

fort = Studienfortschritt(student1, studiengang="Bachelor Cyber Security", gesamt_ects=180)
motiv = MotivationsZitat()

print(student1)
print("Bestandene Module:", fort.bestandene_module())
print("Offene Module:", fort.offene_module())
print("Durchgefallene Module:", fort.durchgefallene_module())
print("ECTS-Fortschritt:", fort.ects_bestanden(), "von", fort.gesamt_ects, f"({fort.ects_fortschritt_prozent()}%)")
print("Durchschnittsnote:", fort.notendurchschnitt())
print("Gesamtfortschritt (Anzeige):", f"{fort.ects_fortschritt_prozent()} %")
print(f"\n{motiv.zitat_heute()}")


# ===================================================================================================================
# Tkinter-Dashboard-GUI
# ===================================================================================================================

PALETTE = {
    "bg_main":   "#8C8C8C",
    "bg_panel":  "#636363",
    "bg_elev":   "#8B7D7B",
    "fg_text":   "#FFFAFA",
    "fg_muted":  "#CDC9C9",
    "accent":    "#38bdf8",
    "accent_alt":"#22d3ee",
    "bestanden": "#22c55e",
    "offen":     "#9ca3af",
    "line":      "#1f2937"
}

def start_grid_flash(root, duration_ms=600, cell_size=40, interval_ms=80):
    root.update_idletasks()
    width = root.winfo_width() or 1280
    height = root.winfo_height() or 720
    canvas = tk.Canvas(root, width=width, height=height, bg=PALETTE["bg_main"], highlightthickness=0, bd=0)
    canvas.place(x=0, y=0, relwidth=1, relheight=1)

    color1 = "#1f2937"
    color2 = "#4b5563"
    color3 = "#22d3ee"

    for y in range(0, height, cell_size):
        canvas.create_line(0, y, width, y, fill=color1, width=1, tags="grid")
    for x in range(0, width, cell_size):
        canvas.create_line(x, 0, x, height, fill=color1, width=1, tags="grid")

    start_time = time.time()

    def flash():
        elapsed = (time.time() - start_time) * 1000
        if elapsed >= duration_ms:
            canvas.destroy()
            return
        phase = int(elapsed) % (interval_ms * 3)
        if phase < interval_ms:
            canvas.itemconfig("grid", fill=color1)
        elif phase < interval_ms * 2:
            canvas.itemconfig("grid", fill=color2)
        else:
            canvas.itemconfig("grid", fill=color3)
        root.after(interval_ms, flash)

    flash()

def start_scanline_effect(root, duration_ms=1500, interval_ms=15):
    root.update_idletasks()
    width = root.winfo_width() or 1280
    height = root.winfo_height() or 720
    line_height = 6
    scanline = tk.Frame(root, bg="#ff6b00", height=line_height)
    scanline.place(x=0, y=-line_height, width=width)

    start_time = time.time()
    start_y = -line_height
    end_y = height + line_height

    orange1 = "#ff3b1f"
    orange2 = "#ff6600"
    orange3 = "#ff8c1a"

    def move():
        elapsed = (time.time() - start_time) * 1000
        if elapsed >= duration_ms:
            scanline.destroy()
            return
        t = elapsed / duration_ms
        y = start_y + t * (end_y - start_y)
        scanline.place_configure(y=int(y))
        phase = int(elapsed) % 180
        if phase < 60:
            scanline.configure(bg=orange1)
        elif phase < 120:
            scanline.configure(bg=orange2)
        else:
            scanline.configure(bg=orange3)
        root.after(interval_ms, move)
    move()

def start_title_glitch(label, duration_ms=2500, interval_ms=80):
    end_time = time.time() + duration_ms / 1000.0
    def glitch():
        if time.time() >= end_time:
            label.config(fg="#94a3b8")
            return
        glitch_colors = ["#000000", "#000000", "#000000", "#8b3626", "#94a3b8"]
        label.config(fg=random.choice(glitch_colors))
        label.after(interval_ms, glitch)
    glitch()

root = tk.Tk()
root.title("Willkommen auf deinem Dashboard Kim!")
root.geometry("1280x720")
root.configure(bg=PALETTE["bg_main"])

def create_header(root):
    frame_header = tk.Frame(root, bg=PALETTE["bg_elev"], height=80)
    frame_header.pack(fill="x")
    lbl_title = tk.Label(frame_header, text="Leistungsmonitor          │           Cyber Security",
                         bg=PALETTE["bg_elev"], fg="#94a3b8", font=("Segoe UI Semibold", 48))
    lbl_title.pack(pady=(18, 12))
    underline = tk.Frame(root, bg="#000000", height=1)
    underline.pack(fill="x")
    return frame_header, lbl_title

header_frame, header_label = create_header(root)

def get_modules_by_status(status: str) -> list[Modul]:
    return [m for m in student1.module if m.anzeigen_status() == status]

def show_status_popup(status: str):
    titel_map = {"bestanden": "Bestandene Module", "offen": "Offene Module", "nicht bestanden": "Nicht bestandene Module"}
    module_liste = get_modules_by_status(status)
    win = tk.Toplevel(root)
    win.title(titel_map.get(status, "Module"))
    win.configure(bg=PALETTE["bg_panel"])
    lbl_title = tk.Label(win, text=titel_map.get(status, "Module"), bg=PALETTE["bg_panel"], fg=PALETTE["fg_text"], font=("Segoe UI Semibold", 14))
    lbl_title.pack(padx=16, pady=(12, 6))
    tk.Frame(win, bg=PALETTE["line"], height=2).pack(fill="x", padx=16, pady=(0, 8))

    if module_liste:
        for m in module_liste:
            if m.leistung is not None:
                datum_str = m.leistung.datum.strftime("%d.%m.%Y") if not isinstance(m.leistung.datum, str) else m.leistung.datum
                if m.leistung.note is not None:
                    note_str = f"{m.leistung.note:.1f}"
                    text = f"• {m.name} – Note {note_str} (Prüfung am {datum_str})"
                else:
                    text = f"• {m.name} – Prüfung am {datum_str}, Note noch nicht eingetragen"
            else:
                text = f"• {m.name} – noch keine Prüfungsleistung erfasst"
            tk.Label(win, text=text, bg=PALETTE["bg_panel"], fg=PALETTE["fg_muted"], font=("Segoe UI", 11),
                     anchor="w", justify="left", wraplength=380).pack(fill="x", padx=20, pady=2)
    else:
        tk.Label(win, text="Keine Module in diesem Status.", bg=PALETTE["bg_panel"], fg=PALETTE["fg_muted"], font=("Segoe UI", 11)).pack(padx=20, pady=10)
    win.minsize(420, 120)

def create_left_panel(fenster):
    frame_left = tk.Frame(fenster, bg=PALETTE["bg_panel"], width=420, height=530)
    frame_left.pack(side="left", fill="y", expand=False, padx=(0, 16), pady=(0, 0))
    frame_left.pack_propagate(False)
    tk.Label(frame_left, text="Modulübersicht", bg=PALETTE["bg_panel"], fg="#334155", font=("Segoe UI Semibold", 40)).pack(pady=(20, 12))

    status_frame = tk.Frame(frame_left, bg=PALETTE["bg_panel"])
    status_frame.pack(pady=(5, 10))
    lbl_bestanden = tk.Label(status_frame, text="Bestanden", bg=PALETTE["bg_panel"], fg="#458b74", font=("Segoe UI", 14), cursor="hand2")
    lbl_bestanden.pack(side="left", padx=10)
    lbl_bestanden.bind("<Button-1>", lambda event: show_status_popup("bestanden"))
    
    lbl_offen = tk.Label(status_frame, text="Offen", bg=PALETTE["bg_panel"], fg=PALETTE["fg_muted"], font=("Segoe UI", 14), cursor="hand2")
    lbl_offen.pack(side="left", padx=10)
    lbl_offen.bind("<Button-1>", lambda event: show_status_popup("offen"))
    
    lbl_durch = tk.Label(status_frame, text="Durchgefallen", bg=PALETTE["bg_panel"], fg="#fca5a5", font=("Segoe UI", 14), cursor="hand2")
    lbl_durch.pack(side="left", padx=10)
    lbl_durch.bind("<Button-1>", lambda event: show_status_popup("nicht bestanden"))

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

    fig = Figure(figsize=(3.4, 3.4), dpi=100)
    ax = fig.add_subplot(111)
    fig.patch.set_facecolor(PALETTE["bg_panel"])
    ax.set_facecolor(PALETTE["bg_panel"])
    ax.pie(werte, colors=farben, autopct="%1.0f%%", startangle=90, textprops={"color": "#e5e7eb", "fontsize": 10})

    canvas = FigureCanvasTkAgg(fig, master=frame_left)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.pack(fill="both", expand=True, padx=10, pady=10)
    canvas.draw()
    return frame_left

def create_right_panel(fenster, semester):
    frame_right = tk.Frame(fenster, bg=PALETTE["bg_panel"], width=750, height=530)
    frame_right.pack(side="right", fill="y", expand=False, padx=(0, 0), pady=(0, 0))
    frame_right.pack_propagate(False)

    tk.Label(frame_right, text="Studienfortschritt", bg=PALETTE["bg_elev"], fg="#334155", font=("Segoe UI Semibold", 40)).pack(pady=(25, 10))
    tk.Frame(frame_right, bg=PALETTE["line"], height=2).pack(fill="x", padx=20, pady=(0, 20))

    gesamtfortschritt = fort.ects_fortschritt_prozent()
    progress_container = tk.Frame(frame_right, bg=PALETTE["bg_elev"])
    progress_container.pack(pady=(20, 30), fill="x", padx=40)
    
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Cyber.Horizontal.TProgressbar", troughcolor=PALETTE["bg_panel"], background="#38bdf8", thickness=22, bordercolor=PALETTE["fg_muted"], relief="flat")
    
    tk.Label(progress_container, text="Gesamtfortschritt", bg=PALETTE["bg_elev"], fg=PALETTE["fg_muted"], font=("Segoe UI Semibold", 18)).pack(side="left", padx=(0, 15))
    progressbar = ttk.Progressbar(progress_container, style="Cyber.Horizontal.TProgressbar", orient="horizontal", mode="determinate", length=260)
    progressbar.pack(side="left", expand=False, fill="none")
    lbl_percent = tk.Label(progress_container, text=f"{gesamtfortschritt} %", bg=PALETTE["bg_elev"], fg=PALETTE["fg_muted"], font=("Segoe UI", 13))
    lbl_percent.pack(side="left", padx=(15, 0))

    durchschnitt = fort.notendurchschnitt() or 0
    note_container = tk.Frame(frame_right, bg=PALETTE["bg_elev"])
    note_container.pack(pady=(0, 30), anchor="w", padx=40)
    tk.Label(note_container, text="Notendurchschnitt", bg=PALETTE["bg_elev"], fg=PALETTE["fg_muted"], font=("Segoe UI Semibold", 18)).pack(anchor="w", pady=(0, 5))
    lbl_note = tk.Label(note_container, text=f"{durchschnitt:.1f}", bg=PALETTE["bg_elev"], fg="#8b5cf6", font=("Segoe UI Bold", 22))
    lbl_note.pack(anchor="w", pady=(0, 3), padx=(35, 0))
    tk.Frame(note_container, bg=PALETTE["line"], height=3, width=120).pack(anchor="w")

    ects_gesamt_sem = semester.ects_summe()
    ects_bestanden_sem = sum(m.ects for m in semester.module if m.ist_bestanden())
    ects_offen_sem = max(ects_gesamt_sem - ects_bestanden_sem, 0)

    if ects_gesamt_sem > 0:
        donut_container = tk.Frame(frame_right, bg=PALETTE["bg_elev"])
        donut_container.pack(anchor="w", padx=40, pady=(10, 20))
        tk.Label(donut_container, text=f"ECTS-Punkte-Fortschritt Semester {semester.nummer}", bg=PALETTE["bg_elev"], fg=PALETTE["fg_muted"], font=("Segoe UI Semibold", 18)).pack(anchor="w", pady=(0, 10))
        werte_sem = [ects_bestanden_sem, ects_offen_sem]
        farben_sem = ["#ff66cc", "#4b5563"]
        fig2 = Figure(figsize=(4.2, 4.2), dpi=100)
        ax2 = fig2.add_subplot(111)
        fig2.patch.set_facecolor(PALETTE["bg_elev"])
        ax2.set_facecolor(PALETTE["bg_elev"])
        ax2.pie(werte_sem, colors=farben_sem, startangle=90, wedgeprops={"width": 0.35})
        ax2.text(0, 0, f"{ects_bestanden_sem}/{ects_gesamt_sem}\nECTS", ha='center', va='center', fontsize=10, color="#708090", fontweight='bold')
        donut_canvas = FigureCanvasTkAgg(fig2, master=donut_container)
        donut_widget = donut_canvas.get_tk_widget()
        donut_widget.pack(anchor="w")
        donut_canvas.draw()

    progressbar["value"] = gesamtfortschritt
    lbl_percent["text"] = f"{gesamtfortschritt} %"
    lbl_note["text"] = f"{durchschnitt:.1f}"

    return frame_right

content = tk.Frame(root, bg=PALETTE["bg_main"])
content.pack(fill="both", expand=True, padx=16, pady=(16, 0))
bottom_bar = tk.Frame(root, bg=PALETTE["bg_main"])
bottom_bar.pack(fill="x", pady=(10, 10))

create_left_panel(content)
create_right_panel(content, sem1)

zitat_label = tk.Label(bottom_bar, text=motiv.zitat_heute(), bg=PALETTE["bg_main"], fg="#94a3b8", font=("Book Antiqua", 19, "italic"))
zitat_label.pack(side="right")

start_grid_flash(root, duration_ms=600, cell_size=40, interval_ms=80)
start_scanline_effect(root, duration_ms=1500, interval_ms=15)
start_title_glitch(header_label, duration_ms=2500)

# Nach Ausführung schließen, damit am Ende keine Datenbank gesperrt ist
def on_closing():
    cursor.close()
    connection.close()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_closing)
root.mainloop()

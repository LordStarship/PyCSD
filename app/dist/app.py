import sys, traceback, importlib.util
from pathlib import Path
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QScrollArea, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTextEdit, QFileDialog, QFrame, QDialog, QProgressBar, QMessageBox, QSizePolicy
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QGuiApplication
from collections import namedtuple

TechniqueConfig     = namedtuple("TechniqueConfig", ["technique", "lang_ref"])
SmellInfo           = namedtuple("SmellInfo", ["smell_name", "display_name"])
CardCallbacks       = namedtuple("CardCallbacks", ["on_toggle", "on_tips"])

_DET_METRIC = {
    "LongMethod"        : lambda d: f"MLOC = {d['MLOC']}" if d.get("MLOC") is not None else "",
    "LongParameterList" : lambda d: f"NP = {d.get('NP', '?')} | PAR = {d.get('PAR', '?')}",
    "LargeClass"        : lambda d: f"CLOC = {d['CLOC']}" if d.get("CLOC") is not None else "",
}

# Badge style constants - module-level so SmellCard class body stays lean
_BADGE_CLEAN  = """
                    background-color: #a6e3a1; 
                    color: #1e1e2e; 
                    border-radius: 10px; 
                    font-size: 11px; 
                    font-weight: bold; 
                    padding: 2px 10px;
                    """
_BADGE_SMELLY = """
                    background-color: #f38ba8; 
                    color: #1e1e2e; 
                    border-radius: 10px; 
                    font-size: 11px; 
                    font-weight: bold; 
                    padding: 2px 10px;
                """
_BADGE_EMPTY  = """
                    color: #6c7086; 
                    background: transparent; 
                    border: none; 
                    font-size: 13px;
                """

# Returns directory of running app's files
def _app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent

# =============================
# ===== REFACTORING DATA ======
# =============================

REFACTORING = {
    "LongMethod": {
        "title": "LongMethod",
        "intro_id": (
            "Metode atau fungsi yang memiliki tanggung jawab, parameter, dan data sementara yang terlalu banyak sehingga fungsi atau metode tersebut menjadi terlalu kompleks."
            " Pilih salah satu teknik refactoring untuk menyelesaikan code smell ini."
        ),
        "intro_en": (
            "A method or function that has too many responsibilities, parameters, and temporary data, making it overly complex."
            " Choose one refactoring technique to resolve this code smell."
        ),
        "techniques": [
            {
                "name": "Extract Method",
                "tag_id": "Solusi Utama", "tag_en": "Primary Fix",
                "desc_id": (
                    "Pisahkan blok kode yang memiliki satu tujuan ke dalam method baru dengan nama yang menjelaskan tujuannya. Ini adalah langkah pertama dan paling efektif untuk mengatasi Long Method."
                ),
                "desc_en": (
                    "Move a block of code with a single, clear purpose into its own method whose name explains what it does. This is the first and most effective step for Long Method."
                ),
                "example": """\
# Sebelum || Before
def printOwing(self):
    self.printBanner()

    # print details
    print("name:", self.name)
    print("amount:", self.getOutstanding())

# Sesudah || After
def printOwing(self):
    self.printBanner()
    self.printDetails(self.getOutstanding())

def printDetails(self, outstanding):
    print("name:", self.name)
    print("amount:", outstanding)
                """                
            },
            {
                "name": "Replace Temp With Query",
                "tag_id": "Variabel Lokal", "tag_en": "Local Variables",
                "desc_id": (
                    "Jika variabel lokal sementara menghalangi Extract Method, ganti variabel tersebut dengan pemanggilan method. Ini memungkinkan potongan kode diekstrak dengan lebih bersih."
                ),
                "desc_en": (
                    "If a local temp variable is blocking Extract Method, replace it with a method call. This allows the surrounding code to be extracted cleanly."
                ),
                "example": """\
# Sebelum || Before
def calculateTotal():
    basePrice = quantity * itemPrice
    if basePrice > 1000:
        return basePrice * 0.95
    else:
        return basePrice * 0.98

# Sesudah || After
def calculateTotal():
    if basePrice() > 1000:
        return basePrice() * 0.95
    else:
        return basePrice() * 0.98
        
def basePrice():
    return quantity * itemPrice
                """                
            },
            {
                "name": "Introduce Parameter Object",
                "tag_id": "Parameter Berulang", "tag_en": "Repeating Parameters",
                "desc_id": (
                    "Jika terdapat beberapa parameter yang sering digunakan bersamaan, maka buat sebuah obyek yang mengandung seluruh parameter."
                ),
                "desc_en": (
                    "If there are several parameters that are frequently used together, create an object that contains all of them."
                ),
                "example": """\
# Sebelum || Before
print(length, width, height)
calculateTotals(length, width, height)

# Sesudah || After
print(rectangle)
calculateTotals(rectangle)
                """                
            },
            {
                "name": "Preserve Whole Object",
                "tag_id": "Parameter Kompleks", "tag_en": "Complex Parameters",
                "desc_id": (
                    "Jika terdapat banyak parameter yang berasal dari sumber yang berbeda, maka buat sebuah obyek yang mengandung seluruh parameter."
                ),
                "desc_en": (
                    "If there are many parameters from different sources, create an object that contains all of them."
                ),
                "example": """\
                    # Sebelum || Before
low = daysTempRange.getLow()
high = daysTempRange.getHigh()
withinPlan = plan.withinRange(low, high)

# Sesudah || After
withinPlan = plan.withinRange(daysTempRange)
                """                
            },
            {
                "name": "Replace Method with Method Object",
                "tag_id": "Sangat Kompleks", "tag_en": "Very Complex",
                "desc_id": (
                    "Jika method masih terlalu kompleks setelah mencoba Extract Method — biasanya karena terlalu banyak variabel lokal yang saling bergantung — ubah seluruh method menjadi class tersendiri."
                ),
                "desc_en": (
                    "If the method is still too complex after attempting Extract Method — usually because too many local variables depend on each other — turn the entire method into its own class."
                ),
                "example": """\
# Sebelum || Before
class Order:
    def price(self):
        primaryBasePrice = 0
        secondaryBasePrice = 0
        tertiaryBasePrice = 0
        # ...
                    
# Sesudah || After
class Order:
    def price(self):
        return PriceCalculator(self).compute()
                    
                    
class PriceCalculator:
    def __init__(self, order):
        self._primaryBasePrice = 0
        self._secondaryBasePrice = 0
        self._tertiaryBasePrice = 0

    def compute(self):
        # ...
                """                
            },
            {
                "name": "Decompose Conditional",
                "tag_id": "Dikarenakan Conditional", "tag_en": "Due to Conditional",
                "desc_id": (
                    "Jika sumber panjangnya berasal dari blok if/elif/else yang rumit, ekstrak kondisi dan setiap cabangnya ke method terpisah dengan nama yang menjelaskan maksudnya."
                ),
                "desc_en": (
                    "If the length comes from complex if/elif/else logic, extract the condition and each branch into separate methods whose names explain the intent."
                ),
                "example": """\
# Sebelum || Before
if date.before(SUMMER_START) or date.after(SUMMER_END):
    charge = quantity * winterRate + winterServiceCharge
else:
    charge = quantity * summerRate
                    
# Sesudah || After
if isSummer(date):
    charge = summerCharge(quantity)
else:
    charge = winterCharge(quantity)
                """                
            },       
        ],
    },
    "LongParameterList": {
        "title": "Long Parameter List",
        "intro_id": (
            "Metode atau fungsi yang memiliki argumen atau parameter yang terlalu banyak."
            " Pilih salah satu teknik refactoring untuk menyelesaikan code smell ini."
        ),
        "intro_en": (
            "A method or function that has too many arguments or parameters."
            " Choose one refactoring technique to resolve this code smell."
        ),
        "techniques": [
            {
                "name": "Replace Parameter with Method Call",
                "tag_id": "Hasil Pemanggilan", "tag_en": "Computed Value",
                "desc_id": (
                    "Jika sebuah parameter hanya merupakan hasil dari pemanggilan method lain yang sudah bisa diakses, hapus parameter tersebut dan panggil method-nya langsung dari dalam fungsi."
                ),
                "desc_en": (
                    "If a parameter is just the result of another method call that is already accessible, remove the parameter and call that method directly inside the function."
                ),
                "example": """\
# Sebelum || Before
basePrice = quantity * itemPrice
seasonalDiscount = self.getSeasonalDiscount()
fees = self.getFees()
finalPrice = discountedPrice(basePrice, seasonalDiscount, fees)
                    
# Sesudah || After
basePrice = quantity * itemPrice
finalPrice = discountedPrice(basePrice)
                """
            },
            {
                "name": "Preserve Whole Object",
                "tag_id": "Dari Objek yang Sama", "tag_en": "Same Object",
                "desc_id": (
                    "Jika beberapa parameter semuanya berasal dari objek yang sama, lewatkan objeknya secara langsung daripada mengekstrak nilai-nilainya satu per satu."
                ),
                "desc_en": (
                    "If several parameters all come from the same object, pass the whole object instead of extracting its values one by one."
                ),
                "example": """\
# Sebelum || Before
low = daysTempRange.getLow()
high = daysTempRange.getHigh()
withinPlan = plan.withinRange(low, high)

# Sesudah || After
withinPlan = plan.withinRange(daysTempRange)
                """
            },
            {
                "name": "Introduce Parameter Object",
                "tag_id": "Dari Banyak Sumber", "tag_en": "Multiple Sources",
                "desc_id": (
                    "Jika parameter-parameter tersebut berasal dari banyak sumber berbeda namun selalu muncul bersama, kelompokkan ke dalam satu data class baru."
                ),
                "desc_en": (
                    "If parameters come from multiple sources but always appear together, group them into a dedicated data class."
                ),
                "example": """\
# Sebelum || Before
print(length, width, height)
calculateTotals(length, width, height)

# Sesudah || After
print(rectangle)
calculateTotals(rectangle)
                """
            },
        ],
    },
    "LargeClass": {
        "title": "Large Class",
        "intro_id": (
            "Sebuah class dengan tanggung jawab yang terlalu banyak, metode, variabel, dan baris kode yang menjadikannya large class."
            " Pilih salah satu teknik refactoring untuk menyelesaikan code smell ini."
        ),
        "intro_en": (
            "A Class with too many responsibilities, methods, variables, and lines of code, making it a large class."
            "Choose one refactoring technique to resolve this code smell."
        ),
        "techniques": [
            {
                "name": "Extract Class",
                "tag_id": "Solusi Utama", "tag_en": "Primary Fix",
                "desc_id": (
                    "Jika sebagian dari class dapat berdiri sendiri sebagai komponen yang kohesif, pisahkan ke class baru. Pindahkan field dan method yang relevan, lalu buat referensi ke class baru dari class asal."
                ),
                "desc_en": (
                    "If part of the class can stand alone as a cohesive component, move it into a new class. Transfer the relevant fields and methods, then hold a reference to the new class from the original."
                ),
                "example": """\
# Sebelum || Before
class User:
    def __init__(self, name, email, street, city, zip_code):
        self.name = name
        self.email = email
        self.street = street
        self.city = city
        self.zip_code = zip_code

    def get_full_address(self):
        return f"{self.street}, {self.city}, {self.zip_code}"

    def send_email(self, message):
        print(f"Sending email to {self.email}: {message}")

# Sesudah || After
class Address:
    def __init__(self, street, city, zip_code):
        self.street = street
        self.city = city
        self.zip_code = zip_code

    def full_address(self):
        return f"{self.street}, {self.city}, {self.zip_code}"

class User:
    def __init__(self, name, email, address: Address):
        self.name = name
        self.email = email
        self.address = address

    def send_email(self, message):
        print(f"Sending email to {self.email}: {message}")
                """
            },
            {
                "name": "Extract Subclass",
                "tag_id": "Fitur Jarang Dipakai", "tag_en": "Rarely Used Features",
                "desc_id": (
                    "Jika ada fitur dalam class yang hanya dipakai dalam kasus tertentu atau jarang digunakan, pindahkan ke subclass baru yang mewarisi class aslinya."
                ),
                "desc_en": (
                    "If some features are only used in certain scenarios or rarely used at all, move them into a new subclass that inherits from the original."
                ),
                "example": """\
                    # Sebelum || Before
class Employee:
    def __init__(self, name, role):
        self.name = name
        self.role = role  # "manager" or "developer"

    def calculate_salary(self):
        if self.role == "manager":
            return 10_000
        elif self.role == "developer":
            return 7_000
        else:
            return 5_000

# Sesudah || After
class Employee:
    def __init__(self, name):
        self.name = name

    def calculate_salary(self):
        raise NotImplementedError

class Manager(Employee):
    def calculate_salary(self):
        return 10_000

class Developer(Employee):
    def calculate_salary(self):
        return 7_000
                """
            },
            {
                "name": "Extract Interface",
                "tag_id": "Diakses Pihak Luar", "tag_en": "External Callers",
                "desc_id": (
                    "Jika ada kumpulan method yang diakses oleh pengguna luar class, pisahkan kontrak tersebut ke sebuah abstract class (interface) di Python."
                ),
                "desc_en": (
                    "If a group of methods is used by external callers, separate that contract into an abstract class (Python's equivalent of an interface)."
                ),
                "example": """\
# Sebelum || Before
class EmailService:
    def send(self, message: str):
        print(f"Email sent: {message}")
                    
                    
class NotificationManager:
    def __init__(self):
        self.service = EmailService()
                    
def notify(self, message: str):
    self.service.send(message)
                    
# Sesudah || After
from abc import ABC, abstractmethod
                    
class NotificationService(ABC):
    @abstractmethod
    def send(self, message: str) -> None:
        Pass
                    
class EmailService(NotificationService):
    def send(self, message: str) -> None:
        print(f"Email sent: {message}")
                    
class SMSService(NotificationService):
    def send(self, message: str) -> None:
        print(f"SMS sent: {message}")
                    
class NotificationManager:
    def __init__(self, service: NotificationService):
        self.service = service
                    
    def notify(self, message: str):
        self.service.send(message)
                """
            },
            {
                "name": "Duplicate Observed Data",
                "tag_id": "GUI + Logika Bisnis", "tag_en": "GUI + Business Logic",
                "desc_id": (
                    "Jika class menggabungkan logika bisnis dengan data yang ditampilkan oleh GUI, pisahkan data tersebut ke class domain tersendiri dan sinkronkan dengan lapisan tampilan."
                ),
                "desc_en": (
                    "If a class mixes business logic with GUI display data, separate the domain data into its own class and synchronise it with the view layer."
                ),
                "example": """\
# Sebelum || Before
class Sensor:
    def __init__(self):
        self.temperature = 25

    def read_temperature(self):
        return self.temperature

class Display:
    def __init__(self, sensor: Sensor):
        self.sensor = sensor
        self.temperature = sensor.read_temperature()

    def show(self):
        print(f"Temperature: {self.temperature}")

# Sesudah || After
class Display:
    def update(self, temperature):
        print(f"Temperature: {temperature}")

class Sensor:
    def __init__(self):
        self._temperature = 25
        self._observers = []

    def attach(self, observer):
        self._observers.append(observer)

    def set_temperature(self, value):
        self._temperature = value
        for o in self._observers:
            o.update(value)

    def read_temperature(self):
        return self._temperature

sensor = Sensor()
display = Display()
sensor.attach(display)
sensor.set_temperature(30)
                """
            },
        ],
    },
}

# ======================
# ===== STYLESHEET =====
# ======================

APP_STYLE = ("""
QMainWindow, QWidget {
    background-color: #1e1e2e; 
    color: #cdd6f4;
    font-size: 13px;
    font-family: 'Segoe UI', 'Arial', sans-serif;
}

#titleBar {
    background-color: #181825; 
    border-bottom: 2px solid #313244;
}

#appTitle {
    color: #cba6f7;
    font-size: 18px;
    font-weight: bold;
}

#infoBtn {
    background-color: transparent;
    color: #6c7086;
    border: 1px solid #45475a;
    border-radius: 14px;
    font-size: 13px;
    font-weight: bold;
    min-width: 28px;
    max-width: 28px;
    min-height: 28px;
    max-height: 28px;
}

#infoBtn:hover {
    color: #cba6f7;
    border-color: #cba6f7;
}

#card {
    background-color: #252535;
    border: 1px solid #313244;
    border-radius: 10px;
    padding: 4px;
}

#sectionLabel {
    color: #a6adc8;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1px;
}

#pathLabel {
    background-color: #1e1e2e;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 10px;
    color: #cdd6fa;
    font-size: 12px;
}

#browseBtn {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 14px; font-size: 12px;
}

#browseBtn:hover {
    background-color: #45475a;
    border-color: #cba6f7;
}

#browseBtn:pressed {
    background-color: #585b70;
}

#runBtn {
    background-color: #cba6f7;
    color: #1e1e2e;
    border: none;
    border-radius: 8px;
    padding: 10px 28px;
    font-size: 14px;
    font-weight: bold;
}

#runBtn:hover {
    background-color: #d9b3ff;
}

#runBtn:pressed {
    background-color: #b48ee8;
}

#runBtn:disabled {
    background-color: #45475a;
    color: #6c7086;
}

#clearBtn {
    background-color: transparent;
    color: #f38ba8;
    border: 1px solid #f38ba8;
    border-radius: 8px;
    padding: 10px 18px;
}

#clearBtn:hover {
    background-color: rgba(243, 139, 169, 0.1);
}

QProgressBar {
    background-color: #313244;
    border: none;
    border-radius: 4px;
    height: 6px;
}

QProgressBar::chunk {
    background-color: #cba6f7;
    border-radius: 4px;
}

QStatusBar {
    background-color: #181825;
    color: #6c7086;
    border-top: 1px solid #313244;
    font-size: 11px;
}

#smellCard {
    background-color: #1e1e2e;
    border: 1px solid #313244;
    border-radius: 10px;
}

#smellHeader {
    background-color: #252535;
    border: none;
    border-radius: 8px;
    padding: 12px 16px;
    text-align: left;
    font-size: 14px;
    font-weight: bold;
    color: #cdd6f4;
}

#smellHeader:hover {
    background-color: #2e2e45;
}

#detectionCard {
    background-color: #252535;
    border: 1px solid #313244;
    border-radius: 8px;
    padding: 2px;
}

#detectionName {
    font-size: 13px;
    font-weight: bold;
    color: #cdd6f4;
}

#detectionLine {
    font-size: 12px;
    color: #89b4fa;
    font-family: 'Consolas', monospace;
}

#detectionMetric {
    font-size: 11px;
    color: #fab387;
    font-family: 'Consolas', monospace;
    background-color: #1e1e2e;
    border: 1px solid #313244;
    border-radius: 4px;
    padding: 2px 8px;
}

#detectionConf {
    font-size: 11px;
    color: #6c7086;
}

#cleanLabel {
    color: #a6e3a1;
    font-size: 12px;
    padding: 8px 4px;
}

#tipsBtn {
    background-color: transparent;
    color: #89b4fa;
    border: 1px solid #313244;
    border-radius: 6px;
    padding: 5px 12px;
    font-size: 12px;
}

#tipsBtn:hover {
    background-color: rgba(137, 180, 250, 0.08);
    border-color: #89b4fa;
}

QDialog {
    background-color: #1e1e2e;
}

#dialogTitle {
    color: #cba6f7;
    font-size: 16px;
    font-weight: bold;
}

#langBtn {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 4px 14px;
    font-size: 12px;
}

#langBtn:checked {
    background-color: #cba6f7;
    color: #1e1e2e;
    border-color: #cba6f7;
}

#introText {
    background-color: #252535;
    color: #a6adc8;
    border: none;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 12px;
}

#techniqueBtn {
    background-color: #252535;
    border: 1px solid #313244;
    border-radius: 8px;
    padding: 12px 14px; 
    text-align: left;
    font-size: 13px;
    color: #cdd6f4;
}

#techniqueBtn:hover {
    background-color: #2e2e45;
    border-color: #45475a;
}

#techniqueBtn:checked {
    background-color: #2a2a4a;
    border-color: #cba6f7;
}

#tagPrimary {
    background-color: #cba6f7;
    color: #1e1e2e;
    border-radius: 8px;
    font-size: 10px;
    font-weight: bold;
    padding: 2px 8px;
}

#tagNormal {
    background-color: #313244;
    color: #a6adc8;
    border-radius: 8px;
    font-size: 10px;
    padding: 2px 8px;
}

#techniqueDesc {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: none;
    border-radius: 0px;
    padding: 8px 4px 4px 4px;
    font-size: 12px;
}

#techniqueCode {
    background-color: #11111b;
    color: #a6e3a1;
    border: 1px solid #313244;
    border-radius: 6px;
    padding: 10px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 11px;
}

#citationText {
    color: #6c7086;
    font-size: 10px;
    font-style: italic;
}

QScrollBar:vertical {
    background: #1e1e2e;
    width: 8px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #45475a;
    border-radius: 4px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background: #585b70;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
""")

# ==========================
# ===== SHARED HELPERS =====
# ==========================

def _tag_object_name(tag_text: str) -> str:
    return "tagPrimary" if ("Utama" in tag_text or "Primary" in tag_text) else "tagNormal"

def _make_close_row(dialog) -> QHBoxLayout:
    close_btn = QPushButton("Close")
    close_btn.setObjectName("clearBtn")
    close_btn.setFixedWidth(80)
    close_btn.clicked.connect(dialog.accept)
    row = QHBoxLayout()
    row.addStretch()
    row.addWidget(close_btn)
    return row

def _section_label(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("sectionLabel")
    return lbl

# =================================
# ===== TECHNIQUE BODY WIDGET =====
# =================================

class TechniqueBodyWidget(QWidget):
    def __init__(self, technique: dict, parent=None):
        super().__init__(parent)
        self.setVisible(False)
        
        self._desc = QLabel(technique["desc_id"])
        self._desc.setObjectName("techniqueDesc")
        self._desc.setWordWrap(True)
        
        self._code = QTextEdit()
        self._code.setObjectName("techniqueCode")
        self._code.setReadOnly(True)
        self._code.setPlainText(technique["example"])
        self._code.setFont(QFont("Consolas", 10))
        self._code.setFixedHeight(220)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(8, 6, 8, 8)
        layout.addWidget(self._desc)
        layout.addWidget(self._code)
        
    def set_lang(self, technique: dict, lang: str):
        self._desc.setText(technique[f"desc_{lang}"])
        
# ==========================
# ===== TECHNIQUE ITEM =====
# ==========================

def _build_technique_header(name: str, tag_text: str, on_toggle):
    btn = QPushButton(f"▸ {name}")
    btn.setObjectName("techniqueBtn")
    btn.setCheckable(True)
    btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    btn.clicked.connect(on_toggle)
    
    tag = QLabel(tag_text)
    tag.setObjectName(_tag_object_name(tag_text))
    tag.setFixedHeight(18)
    
    row = QHBoxLayout()
    row.setSpacing(8)
    row.addWidget(btn)
    row.addWidget(tag)
    
    w = QWidget()
    w.setLayout(row)
    return btn, tag, w
    
class TechniqueItem(QFrame):
    def __init__(self, config: TechniqueConfig, parent=None):
        super().__init__(parent)
        self._tech = config.technique
        self._lang = config.lang_ref
        self._open = False
        self._body = TechniqueBodyWidget(config.technique)
        self._btn, self._tag, hdr = _build_technique_header(config.technique["name"], config.technique.get("tag_id", ""), self._toggle)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(hdr)
        layout.addWidget(self._body)
        
    def _toggle(self):
        self._open = not self._open
        self._body.setVisible(self._open)
        self._btn.setChecked(self._open)
        self._btn.setText(f"{'▾' if self._open else '▸'}  {self._tech['name']}")
    
    def refresh_lang(self):
        lang = self._lang[0]
        tag_text = self._tech.get(f"tag_{lang}", "")
        self._tag.setText(tag_text)
        self._tag.setObjectName(_tag_object_name(tag_text))
        self._tag.style().unpolish(self._tag)
        self._tag.style().polish(self._tag)
        self._body.set_lang(self._tech, lang)
        
# ===============================
# ===== TIPS DIALOG CONTENT =====
# ===============================

def _make_lang_row(on_id, on_en):
    btn_id = QPushButton("🇮🇩  Indonesian")
    btn_en = QPushButton("🇬🇧  English")
    for b in (btn_id, btn_en): 
        b.setObjectName("langBtn")
        b.setCheckable(True)
    b.setFixedHeight(28)
    btn_id.setChecked(True)
    btn_id.clicked.connect(on_id)
    btn_en.clicked.connect(on_en)
    
    row = QHBoxLayout()
    row.addWidget(btn_id)
    row.addWidget(btn_en)
    row.addStretch()
    
    return row, btn_id, btn_en

def _make_citation_label() -> QLabel:
    c = QLabel("Refactoring techniques adapted from: Fowler, M., & Beck, K. (2019). Refactoring: Improving the design of existing code (2nd ed.). Addison-Wesley and refactoring.guru.")
    c.setObjectName("citationText")
    c.setWordWrap(True)
    return c

def _make_techniques_scroll(data: dict, lang_ref: list, items: list) -> QScrollArea:
    inner = QWidget()
    il = QVBoxLayout(inner)
    il.setSpacing(6)
    il.setContentsMargins(0, 0, 4, 0)
    for tech in data ["techniques"]:
        item = TechniqueItem(TechniqueConfig(tech, lang_ref))
        items.append(item)
        il.addWidget(item)
    il.addStretch()
    
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setFrameShape(QFrame.NoFrame)
    s.setWidget(inner)
    return s

class TipsDialogContent:
    def __init__(self, data: dict, lang_ref: list):
        self.items: list[TechniqueItem] = []
        self._scroll = _make_techniques_scroll(data, lang_ref, self.items)
        self._citation = _make_citation_label()
    def scroll_widget(self) -> QScrollArea: return self._scroll
    def citation_label(self) -> QLabel: return self._citation
    
# =======================
# ===== TIPS DIALOG =====
# =======================

def _dialog_title(text: str) -> QLabel:
    l = QLabel(text)
    l.setObjectName("dialogTitle")
    return l

def _intro_label(text: str) -> QLabel:
    l = QLabel(text)
    l.setObjectName("introText")
    l.setWordWrap(True)
    return l

class TipsDialog(QDialog):
    def __init__(self, smell_name: str, parent=None):
        super().__init__(parent)
        self._data = REFACTORING[smell_name]
        self._lang_ref = ["id"]
        self._content = TipsDialogContent(self._data, self._lang_ref)
        
        self.setWindowTitle(f"{self._data['title']} - Refactoring Tips")
        self.resize(700, 620)
        self._build()
        
    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(16, 16, 16, 16)
        root.addWidget(_dialog_title(self._data["title"] + " - Refactoring Tips"))
        lang_row, self._btn_id, self._btn_en = _make_lang_row(lambda: self._switch("id"), lambda: self._switch("en"))
        root.addLayout(lang_row)
        self._intro = _intro_label(self._data["intro_id"])
        root.addWidget(self._intro)
        root.addWidget(self._content.scroll_widget(), stretch = 1)
        root.addWidget(self._content.citation_label())
        root.addLayout(_make_close_row(self))
        
    def _switch(self, lang: str):
        self._lang_ref[0] = lang
        self._btn_id.setChecked(lang == "id")
        self._btn_en.setChecked(lang == "en")
        self._intro.setText(self._data[f"intro_{lang}"])
        for item in self._content.items:
            item.refresh_lang()
            
# =======================
# ===== INFO DIALOG =====
# =======================

_INFO_TEXT = """
This tool detects three types of code smells in Python source files using a Random Forest classifier.\n
Inspired by the research of:\nVatanapakorn, N., Soomlek, C., & Seresangtakul, P. (2022). Python Code Smell Detection Using Machine Learning. 2022 26th International Computer Science and Engineering Conference (ICSEC), 128\u2013133. https://doi.org/10.1109/ICSEC56337.2022.10049330\n
Feature selection uses LRFS (Logistic Regression Forward Stepwise) from the paper:
  \u2022 Long Method                \u2192  MLOC (Method Line of Code)
  \u2022 Long Parameter List        \u2192  NP + PAR (Parameter Numbers)
  \u2022 Large Class                \u2192  CLOC (Class Line of Code)\n
Refactoring tips adapted from:\nFowler, M., & Beck, K. (2019). Refactoring: Improving the design of existing code (2nd ed.). Addison-Wesley.
            """

class InfoDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About")
        self.resize(480, 340)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)
        title = QLabel("Python Code Smell Detector")
        title.setObjectName("dialogTitle")
        
        body = QTextEdit()
        body.setObjectName("techniqueDesc")
        body.setReadOnly(True)
        body.setStyleSheet(
            """
                background-color: #252535;
                border: 1px solid #313244;
                border-radius: 8px; 
                padding: 10px;
                font-size:12px;
            """
        )
        body.setPlainText(_INFO_TEXT)
        
        layout.addWidget(title)
        layout.addWidget(body, stretch=1)
        layout.addLayout(_make_close_row(self))
        
# ==================================
# ===== DETECTION ITEM BUILDER =====
# ==================================

def _det_top_row(d: dict) -> QHBoxLayout:
    n = QLabel(d.get("Name", "?"))
    n.setObjectName("detectionName")
    
    l = QLabel(f"line {d.get('lineno', "?")}")
    l.setObjectName("detectionLine")
    
    row = QHBoxLayout()
    row.setSpacing(10)
    row.addWidget(n)
    row.addWidget(l)
    row.addStretch()
    return row

def _det_bottom_row(smell: str, d: dict) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(8)
    
    mt = _DET_METRIC.get(smell, lambda _: "")(d)
    if mt: m = QLabel(mt)
    m.setObjectName("detectionMetric")
    row.addWidget(m)
    row.addStretch()
    
    c = QLabel(f"confidence {d.get('Confidence', 0):.0%}")
    c.setObjectName("detectionConf")
    row.addWidget(c)
    return row

class DetectionItemBuilder:
    def __init__(self, smell_name: str):
        self._smell_name = smell_name
        
    def build(self, d: dict) -> QFrame:
        card = QFrame()
        card.setObjectName("detectionCard")
        
        layout = QVBoxLayout(card)
        layout.setSpacing(4)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.addLayout(_det_top_row(d))
        layout.addLayout(_det_bottom_row(self._smell_name, d))
        return card
    
# ===========================
# ===== SMELL CARD BODY =====
# ===========================

class SmellCardBody(QWidget):
    def __init__(self, builder: DetectionItemBuilder, parent=None):
        super().__init__(parent)
        self._builder = builder
        
        self._items_layout = QVBoxLayout()
        self._items_layout.setSpacing(6)
        
        self._clean_label = QLabel("  ✓  No smells detected!")
        self._clean_label.setObjectName("cleanLabel")
        self._clean_label.setVisible(False)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        layout.setContentsMargins(2, 2, 2,2 )
        layout.addLayout(self._items_layout)
        layout.addWidget(self._clean_label)
        
    def populate(self, detections: list):
        self._clear()
        if not detections:
            self._clean_label.setVisible(True)
            return
        self._clean_label.setVisible(False)
        for d in detections:
            self._items_layout.addWidget(self._builder.build(d))
    
    def clear(self):
        self._clear()
        self._clean_label.setVisible(False)
        
    def _clear(self):
        while self._items_layout.count():
            item = self._items_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
# =============================
# ===== SMELL CARD HEADER =====
# =============================

class SmellCardHeader:
    def build(self, info: SmellInfo, callbacks: CardCallbacks) -> tuple[QHBoxLayout, QPushButton, QLabel]:
        toggle_btn = QPushButton(f"▾ {info.display_name}")
        toggle_btn.setObjectName("smellHeader")
        toggle_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        toggle_btn.setFixedHeight(40)
        toggle_btn.clicked.connect(callbacks.on_toggle)
        
        badge = QLabel("-")
        badge.setObjectName("badgeRed")
        badge.setAlignment(Qt.AlignCenter)
        badge.setFixedHeight(22)
        badge.setStyleSheet(_BADGE_EMPTY)
        
        tips_btn = QPushButton("💡  Refactoring Tips")
        tips_btn.setObjectName("tipsBtn")
        tips_btn.setFixedHeight(32)
        tips_btn.setCursor(Qt.PointingHandCursor)
        tips_btn.clicked.connect(callbacks.on_tips)
        
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(toggle_btn)
        row.addWidget(badge)
        row.addWidget(tips_btn)
        return row, toggle_btn, badge

# ======================
# ===== SMELL CARD =====
# ======================

class SmellCard(QFrame):
    def __init__(self, info: SmellInfo, parent=None):
        super().__init__(parent)
        self.setObjectName("smellCard")
        self.smell_name = info.smell_name
        self.display_name = info.display_name
        self._expanded = True
        self._card_body = SmellCardBody(DetectionItemBuilder(info.smell_name))
        
        callbacks = CardCallbacks(self._toggle, lambda: TipsDialog(self.smell_name, self).exec())
        header_row, self._toggle_btn, self._badge = SmellCardHeader().build(info, callbacks)
        
        outer = QVBoxLayout(self)
        outer.setSpacing(6)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.addLayout(header_row)
        outer.addWidget(self._card_body)
        
    def _toggle(self):
        self._expanded = not self._expanded
        self._card_body.setVisible(self._expanded)
        arrow = "▾" if self._expanded else "▸"
        self._toggle_btn.setText(f"{arrow} {self.display_name}")
        
    def set_results(self, detections: list):
        self._card_body.populate(detections)
        style, text = ((_BADGE_SMELLY, f"{len(detections)} found") if detections else (_BADGE_CLEAN, "Clean"))
        self._badge.setStyleSheet(style)
        self._badge.setText(text)
    
    def reset(self):
        self._card_body.clear()
        self._badge.setText("-")
        self._badge.setStyleSheet(_BADGE_EMPTY)

# ==========================
# ===== PREDICT WORKER =====
# ==========================

def _import_smell_module(path, err_signal):
    spec = importlib.util.spec_from_file_location("smell_detector_model_lrfs", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    
    if not mod.train_or_load_all(force_retrain=False):
        err_signal.emit("No models loaded. Ensure dataset CVs are present.")
    return mod

class PredictWorker(QThread):
    results = Signal(object)
    message = Signal(str)
    error   = Signal(str)
    
    _MODULE_FILE = "smell_detector_model_lrfs.py"
    
    def __init__(self, target_path: str):
        super().__init__()
        self.target_path = target_path
        
    def run(self):
        try:
            module = self._load_module()
            if module is None:
                return
            self.message.emit("Analysing...")
            um = module._load_um()
            print(module)
            self.results.emit(module.predict_path(self.target_path, module.train_or_load_all(), um))
        except Exception:
            self.error.emit(traceback.format_exc())
    
    def _load_module(self):
        module_path = _app_dir() / self._MODULE_FILE
        if not module_path.exists():
            self.error.emit(f"{self._MODULE_FILE} not found. \nPlace it next to app,py: \n{module_path.parent}")
            return None
        self.message.emit("Loading models...")
        return _import_smell_module(module_path, self.error)
    
# ==============================
# ===== INPUT CARD BUILDER =====
# ==============================

class InputCardBuilder:
    def build(self, window: "MainWindow") -> QFrame:
        window.path_label = QLabel("No file or folder selected.")
        window.path_label.setObjectName("pathLabel")
        window.path_label.setWordWrap(True)
        window.path_label.setMinimumHeight(32)
        
        browse_row = QHBoxLayout()
        browse_row.setSpacing(8)
        browse_row.addWidget(self._browse_btn("📄 Browse File", window._browse_file))
        browse_row.addWidget(self._browse_btn("📁 Browse Folder", window._browse_folder))
        browse_row.addStretch()
        
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setSpacing(10)
        layout.addWidget(_section_label("SELECT TARGET"))
        layout.addWidget(window.path_label)
        layout.addLayout(browse_row)
        return card
    
    @staticmethod
    def _browse_btn(text: str, slot) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("browseBtn")
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(slot)
        return btn
    
# =================================
# ===== RESULTS PANER BUILDER =====
# =================================

class ResultsPanelBuilder:
    SMELL_CARDS = [
        ("LongMethod", "Long Method"),
        ("LongParameterList", "Long Parameter List"),
        ("LargeClass", "Large Class")
    ]
    
    def build(self, window: "MainWindow", layout: QVBoxLayout):
        layout.addWidget(_section_label("RESULTS"))
        window.cards = {}
        for smell_name, display_name in self.SMELL_CARDS:
            card = SmellCard(SmellInfo(smell_name, display_name))
            window.cards[smell_name] = card
            layout.addWidget(card)

# =============================
# ===== TITLE BAR BUILDER =====
# =============================

class TitleBarBuilder:
    def build(self, window: "MainWindow") -> QWidget:
        title = QLabel("Python Code Smell Detector")
        title.setObjectName("appTitle")
        
        info_btn = QPushButton("i")
        info_btn.setObjectName("infoBtn")
        info_btn.setCursor(Qt.PointingHandCursor)
        info_btn.clicked.connect(lambda: InfoDialog(window).exec())
        
        bar = QWidget()
        bar.setObjectName("titleBar")
        bar.setFixedHeight(60)
        
        tb = QHBoxLayout(bar)
        tb.setContentsMargins(20, 0, 20, 0)
        tb.addWidget(title)
        tb.addStretch()
        tb.addWidget(info_btn)
        return bar
    
# ===========================
# ===== RUN ROW BUILDER =====
# ===========================

class RunRowBuilder:
    def build(self, window: "MainWindow") -> QHBoxLayout:
        window.run_btn = QPushButton("▶ Run Analysis")
        window.run_btn.setObjectName("runBtn")
        window.run_btn.setFixedHeight(42)
        window.run_btn.setCursor(Qt.PointingHandCursor)
        window.run_btn.setEnabled(False)
        window.run_btn.clicked.connect(window._run)
        
        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("clearBtn")
        clear_btn.setFixedHeight(42)
        clear_btn.setFixedWidth(80)
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.clicked.connect(window._clear)
        
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(window.run_btn, stretch=1)
        row.addWidget(clear_btn)
        return row
    
# ==================================
# ===== MAIN WINDOW UI BUILDER =====
# ==================================

class ShiftScrollArea(QScrollArea):
    def wheelEvent(self, event):
        if event.modifiers() == Qt.ShiftModifier or event.angleDelta().x() != 0:
            # Horizontal scroll
            delta = event.angleDelta().y() // 2 or event.angleDelta().x()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta
            )
        else:
            # Default vertical scroll
            super().wheelEvent(event)
            
class MainWindowUI:
    def build(self, window: "MainWindow"):
        central = QWidget()
        window.setCentralWidget(central)
        
        root = QVBoxLayout(central)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(TitleBarBuilder().build(window))
        root.addWidget(self._scroll_area(window))
        window.statusBar().showMessage("Ready — Select a file or folder to begin.")
        
    def _scroll_area(self, window: "MainWindow") -> QScrollArea:
        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setSpacing(12)
        cl.setContentsMargins(16, 16, 16, 16)
        cl.addWidget(InputCardBuilder().build(window))
        cl.addLayout(RunRowBuilder().build(window))
        cl.addWidget(self._progress_bar(window))
        ResultsPanelBuilder().build(window, cl)
        cl.addStretch()
        
        scroll = ShiftScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidget(content)
        return scroll
    
    def _progress_bar(self, window: "MainWindow") -> QProgressBar:
        window.progress = QProgressBar()
        window.progress.setRange(0, 0)
        window.progress.setFixedHeight(6)
        window.progress.setVisible(False)
        return window.progress
    
# ============================
# ===== ANALYSIS HANDLER =====
# ============================

def _dispatch_results(cards: dict, results) -> None:
    if results is None or results.empty:
        for card in cards.values(): card.set_results([])
        return
    for smell_name, card in cards.items():
        sub = results[results["Smell"] == smell_name]
        card.set_results(sub[sub["Prediction"] != "Clean"].to_dict("records"))

def _reset_run_ui(w) -> None:
    w.run_btn.setEnabled(True)
    w.progress.setVisible(False)
    
class AnalysisHandler:
    def __init__(self, window: "MainWindow"):
        self._window = window
        self._worker: PredictWorker | None = None
    
    def run(self, target: str):
        w = self._window
        w.run_btn.setEnabled(False)
        w.progress.setVisible(True)
        for card in w.cards.values(): card.reset()
        
        self._worker = PredictWorker(target)
        self._worker.message.connect(w.statusBar().showMessage)
        self._worker.results.connect(self._on_results)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()
        
    def _on_results(self, results):
        _dispatch_results(self._window.cards, results)
        
    def _on_finished(self):
        _reset_run_ui(self._window)
        self._window.statusBar().showMessage("Analysis complete.")
    
    def _on_error(self, msg: str):
        _reset_run_ui(self._window)
        self._window.statusBar().showMessage("Error.")
        QMessageBox.critical(self._window, "Error", msg)
        
# =======================
# ===== MAIN WINDOW =====
# =======================

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyCSD")
        self.resize(820, 740)
        self._target: str | None = None
        self.cards: dict[str, SmellCard] = {}
        self._analysis: AnalysisHandler = AnalysisHandler(self)
        MainWindowUI().build(self)
        
    def _browse_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select a Python File", "", "Python Files (*.py)")
        if path:
            self._set_path(path)
            
    def _browse_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Select a folder")
        if path:
            self._set_path(path)
            
    def _set_path(self, path: str):
        self._target = path
        self.path_label.setText(path)
        self.run_btn.setEnabled(True)
        self.statusBar().showMessage(f"Selected: {path}")
        
    def _run(self):
        if not self._target:
            QMessageBox.warning(self, "No target", "Please select a file or folder first.")
            return
        self._analysis.run(self._target)
        
    def _clear(self):
        for card in self.cards.values():
            card.reset()
        self._target = None
        self.path_label.setText("No file or folder selected.")
        self.run_btn.setEnabled(False)
        self.statusBar().showMessage("Ready.")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)
    
    window = MainWindow()
    window.show()
    window.raise_()
    window.activateWindow()
    
    screen = QGuiApplication.primaryScreen().availableGeometry()
    frame = window.frameGeometry()
    frame.moveCenter(screen.center())
    window.move(frame.topLeft())
    sys.exit(app.exec())
    
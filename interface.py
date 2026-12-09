import sys
import os
import re
import threading

import main as jarvis_core

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel,
    QPushButton, QLineEdit, QTextEdit, QFileDialog,
    QVBoxLayout, QHBoxLayout, QFrame
)

from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QPainter, QColor, QPen


# Shared lock: prevents voice and text commands
# from changing Jarvis conversation simultaneously.
command_lock = threading.Lock()

MAX_FILE_CHARS = 20000


# --------------------------------------------------
# HOLOGRAM
# --------------------------------------------------

class Hologram(QWidget):

    def __init__(self):
        super().__init__()

        self.angle = 0
        self.setMinimumSize(300, 300)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(40)

    def animate(self):
        self.angle = (self.angle + 2) % 360
        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        cx = self.width() // 2
        cy = self.height() // 2

        painter.setPen(QPen(QColor(0, 170, 255, 100), 2))

        for radius in [55, 85, 115]:

            painter.drawEllipse(
                cx - radius,
                cy - radius,
                radius * 2,
                radius * 2
            )

        painter.save()

        painter.translate(cx, cy)
        painter.rotate(self.angle)

        painter.setPen(QPen(QColor(0, 220, 255), 3))

        painter.drawEllipse(-100, -100, 200, 200)

        painter.drawLine(-125, 0, 125, 0)
        painter.drawLine(0, -125, 0, 125)

        painter.restore()

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 190, 255, 180))
        painter.drawEllipse(cx - 22, cy - 22, 44, 44)

        painter.setPen(QColor(0, 220, 255))
        painter.drawText(
            cx - 45,
            cy + 155,
            "J.A.R.V.I.S"
        )


# --------------------------------------------------
# FILE READER
# --------------------------------------------------

def read_file(file_path):

    extension = os.path.splitext(file_path)[1].lower()

    if extension in [".txt", ".md", ".csv", ".json", ".log"]:

        with open(file_path, "r", encoding="utf-8", errors="replace") as file:
            content = file.read()

    elif extension == ".pdf":

        from pypdf import PdfReader

        reader = PdfReader(file_path)

        content = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    elif extension == ".docx":

        from docx import Document

        document = Document(file_path)

        content = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

    else:
        raise ValueError("This file format is not supported.")

    if not content.strip():
        raise ValueError("No readable text was found in this file.")

    if len(content) > MAX_FILE_CHARS:
        content = content[:MAX_FILE_CHARS]
        content += "\n\n[File content shortened to fit the context limit.]"

    return content


# --------------------------------------------------
# DRAG AND DROP CHAT AREA
# --------------------------------------------------

class DropChat(QTextEdit):

    file_dropped = Signal(str)

    def __init__(self):
        super().__init__()

        self.setAcceptDrops(True)
        self.setReadOnly(True)

    def dragEnterEvent(self, event):

        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):

        for url in event.mimeData().urls():

            if url.isLocalFile():
                self.file_dropped.emit(url.toLocalFile())

        event.acceptProposedAction()


# --------------------------------------------------
# TEXT COMMAND WORKER
# --------------------------------------------------

class CommandWorker(QThread):

    response_ready = Signal(str, str)
    status_changed = Signal(str)

    def __init__(self, command, file_context=""):
        super().__init__()

        self.command = command
        self.file_context = file_context

    def run(self):

        self.status_changed.emit("PROCESSING")

        final_command = self.command

        if self.file_context:

            final_command = (
                "Use the following uploaded file as context "
                "when answering my question.\n\n"
                f"{self.file_context}\n\n"
                f"My question: {self.command}"
            )

        try:

            with command_lock:

                response, should_exit = (
                    jarvis_core.process_command(final_command)
                )

            if should_exit:
                self.response_ready.emit(
                    self.command,
                    response
                )
                self.status_changed.emit("READY")
                return

            jarvis_core.speak(response)

            self.response_ready.emit(
                self.command,
                response
            )

        except Exception as error:

            self.response_ready.emit(
                self.command,
                f"Error: {error}"
            )

        self.status_changed.emit("READY")


# --------------------------------------------------
# CONTINUOUS WAKE WORD WORKER
# --------------------------------------------------

class VoiceWorker(QThread):

    recognized = Signal(str)
    response_ready = Signal(str, str)
    status_changed = Signal(str)

    def __init__(self):
        super().__init__()

        self.running = True
        self.awake = False
        self.file_context = ""

    def stop(self):
        self.running = False

    def set_file_context(self, context):
        self.file_context = context

    def run(self):

        self.status_changed.emit(
            "STANDBY - SAY HEY JARVIS"
        )

        while self.running:

            try:

                # Keep listening while waiting for wake word.
                text = jarvis_core.listen_and_transcribe()

                if not self.running:
                    break

                if not text:
                    continue

                text = text.strip()
                lowered = text.lower()

                # --------------------------------------
                # STANDBY MODE
                # --------------------------------------

                if not self.awake:

                    wake_found = any(
                        phrase in lowered
                        for phrase in jarvis_core.WAKE_PHRASES
                    )

                    if not wake_found:
                        continue

                    self.awake = True

                    self.status_changed.emit(
                        "JARVIS ACTIVATED"
                    )

                    self.recognized.emit(text)

                    # Remove wake phrase from command.
                    command = lowered

                    for phrase in jarvis_core.WAKE_PHRASES:
                        command = command.replace(phrase, "")

                    command = command.strip(" ,.!?")

                    jarvis_core.speak("Yes, I'm listening.")

                    if not command:
                        continue

                    text = command

                # --------------------------------------
                # ACTIVE MODE
                # --------------------------------------

                self.recognized.emit(text)

                lowered = text.lower().strip()

                final_command = text

                if self.file_context:

                    final_command = (
                        "Use this uploaded file as context:\n\n"
                        f"{self.file_context}\n\n"
                        f"My question: {text}"
                    )

                self.status_changed.emit("PROCESSING VOICE")

                with command_lock:

                    response, should_exit = (
                        jarvis_core.process_command(final_command)
                    )

                self.response_ready.emit(text, response)

                jarvis_core.speak(response)

                if should_exit:

                    self.awake = False
                    self.running = False

                    self.status_changed.emit(
                        "VOICE ASSISTANT STOPPED"
                    )

                    break

                if lowered in jarvis_core.SLEEP_PHRASES:

                    self.awake = False

                    self.status_changed.emit(
                        "STANDBY - SAY HEY JARVIS"
                    )

                else:

                    self.status_changed.emit(
                        "JARVIS ACTIVE - LISTENING"
                    )

            except Exception as error:

                self.status_changed.emit(
                    f"VOICE ERROR: {error}"
                )


# --------------------------------------------------
# MAIN WINDOW
# --------------------------------------------------

class JarvisWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("J.A.R.V.I.S - Personal AI")
        self.resize(1250, 750)

        self.pending_file_context = ""
        self.attached_files = []

        self.setStyleSheet("""
            QMainWindow {
                background-color: #050b18;
            }

            QWidget {
                color: #00cfff;
                font-family: Segoe UI;
                font-size: 14px;
            }

            QFrame {
                background-color: #081528;
                border: 1px solid #075b85;
                border-radius: 12px;
            }

            QPushButton {
                background-color: #063451;
                color: #00d9ff;
                border: 1px solid #00aaff;
                border-radius: 7px;
                padding: 10px;
            }

            QPushButton:hover {
                background-color: #075b85;
            }

            QLineEdit {
                background-color: #061323;
                border: 1px solid #008bc4;
                border-radius: 7px;
                padding: 12px;
                color: white;
            }

            QTextEdit {
                background-color: #061323;
                border: 1px solid #075b85;
                border-radius: 8px;
                color: #d6f5ff;
                padding: 10px;
            }

            QLabel {
                color: #00cfff;
            }
        """)

        self.create_interface()

        # Automatically start continuous listening.
        self.voice_worker = VoiceWorker()

        self.voice_worker.recognized.connect(
            self.on_voice_recognized
        )

        self.voice_worker.response_ready.connect(
            self.show_response
        )

        self.voice_worker.status_changed.connect(
            self.update_status
        )

        self.voice_worker.start()

    # --------------------------------------------------
    # INTERFACE DESIGN
    # --------------------------------------------------

    def create_interface(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(15, 15, 15, 15)

        # LEFT PANEL

        left_panel = QFrame()
        left_panel.setFixedWidth(220)

        left_layout = QVBoxLayout(left_panel)

        title = QLabel("J.A.R.V.I.S")
        title.setStyleSheet(
            "font-size: 25px; font-weight: bold;"
        )

        left_layout.addWidget(title)

        left_layout.addSpacing(25)

        left_layout.addWidget(QLabel("SYSTEM CONTROL"))

        self.system_status = QLabel("INITIALIZING...")
        self.system_status.setWordWrap(True)

        left_layout.addWidget(self.system_status)

        left_layout.addSpacing(20)

        left_layout.addWidget(
            QLabel("AI MODEL: OLLAMA")
        )

        left_layout.addWidget(
            QLabel("MODEL: JARVIS")
        )

        left_layout.addWidget(
            QLabel("VOICE: EDGE TTS")
        )

        left_layout.addStretch()

        # CENTRE PANEL

        centre_panel = QFrame()
        centre_layout = QVBoxLayout(centre_panel)

        heading = QLabel("ARTIFICIAL INTELLIGENCE")
        heading.setAlignment(Qt.AlignCenter)

        heading.setStyleSheet(
            "font-size: 20px; font-weight: bold;"
        )

        centre_layout.addWidget(heading)

        self.hologram = Hologram()
        centre_layout.addWidget(self.hologram)

        self.status_label = QLabel(
            "STANDBY - SAY HEY JARVIS"
        )

        self.status_label.setAlignment(Qt.AlignCenter)

        centre_layout.addWidget(self.status_label)

        # RIGHT PANEL

        right_panel = QFrame()
        right_panel.setFixedWidth(420)

        right_layout = QVBoxLayout(right_panel)

        chat_title = QLabel("COMMUNICATION")
        chat_title.setStyleSheet(
            "font-size: 20px; font-weight: bold;"
        )

        right_layout.addWidget(chat_title)

        self.chat = DropChat()

        self.chat.setPlaceholderText(
            "Chat with Jarvis...\n"
            "You can also drag and drop a file here."
        )

        self.chat.file_dropped.connect(
            self.load_file
        )

        right_layout.addWidget(self.chat)

        # ATTACHMENT STATUS

        self.file_label = QLabel("NO FILE ATTACHED")
        self.file_label.setWordWrap(True)

        right_layout.addWidget(self.file_label)

        # TEXT INPUT

        self.input_box = QLineEdit()

        self.input_box.setPlaceholderText(
            "Type your message..."
        )

        self.input_box.returnPressed.connect(
            self.send_message
        )

        right_layout.addWidget(self.input_box)

        # BUTTONS

        button_layout = QHBoxLayout()

        self.send_button = QPushButton("SEND")
        self.send_button.clicked.connect(
            self.send_message
        )

        self.attach_button = QPushButton("ATTACH")
        self.attach_button.clicked.connect(
            self.choose_file
        )

        button_layout.addWidget(self.send_button)
        button_layout.addWidget(self.attach_button)

        right_layout.addLayout(button_layout)

        # ADD PANELS

        main_layout.addWidget(left_panel, 1)
        main_layout.addWidget(centre_panel, 2)
        main_layout.addWidget(right_panel, 2)

    # --------------------------------------------------
    # CHAT DISPLAY
    # --------------------------------------------------

    def add_message(self, sender, message):

        self.chat.append(
            f"<b>{sender}:</b><br>{message}<br>"
        )

    def send_message(self):

        command = self.input_box.text().strip()

        if not command:
            return

        self.input_box.clear()

        self.add_message("YOU", command)

        worker = CommandWorker(
            command,
            self.pending_file_context
        )

        self.pending_file_context = ""
        self.file_label.setText("NO FILE ATTACHED")

        self.current_worker = worker

        worker.response_ready.connect(
            self.show_response
        )

        worker.status_changed.connect(
            self.update_status
        )

        worker.start()

    def on_voice_recognized(self, text):

        self.add_message("YOU (VOICE)", text)

    def show_response(self, question, response):

        self.add_message("JARVIS", response)

    # --------------------------------------------------
    # FILE UPLOAD
    # --------------------------------------------------

    def choose_file(self):

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select files",
            "",
            (
                "Supported Files "
                "(*.txt *.md *.csv *.json *.log *.pdf *.docx)"
            )
        )

        for file_path in files:
            self.load_file(file_path)

    def load_file(self, file_path):

        try:

            content = read_file(file_path)

            filename = os.path.basename(file_path)

            self.pending_file_context = (
                f"Filename: {filename}\n"
                f"File content:\n{content}"
            )

            self.attached_files.append(filename)

            self.file_label.setText(
                f"ATTACHED: {filename}"
            )

            # Share the latest attachment with voice commands too.
            if hasattr(self, "voice_worker"):
                self.voice_worker.set_file_context(
                    self.pending_file_context
                )

            self.add_message(
                "SYSTEM",
                f"File attached successfully: {filename}. "
                "Ask Jarvis a question about it."
            )

        except ImportError:

            self.add_message(
                "SYSTEM",
                "Missing file reader package. Run:\n"
                "python -m pip install pypdf python-docx"
            )

        except Exception as error:

            self.add_message(
                "SYSTEM",
                f"Could not read file: {error}"
            )

    # --------------------------------------------------
    # STATUS
    # --------------------------------------------------

    def update_status(self, status):

        self.status_label.setText(status)
        self.system_status.setText(status)

    # --------------------------------------------------
    # CLOSE
    # --------------------------------------------------

    def closeEvent(self, event):

        self.voice_worker.stop()

        self.voice_worker.wait(9000)

        event.accept()


# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = JarvisWindow()
    window.show()

    sys.exit(app.exec())
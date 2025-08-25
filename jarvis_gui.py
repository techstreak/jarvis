import sys
import multiprocessing
import queue
import time
import keyboard
import threading
import vosk
import pyaudio
import json
from PyQt6.QtWidgets import (
    QMainWindow, QLineEdit, QPushButton, QMenu, QSlider, QWidgetAction, QApplication,
    QLabel, QWidget, QHBoxLayout, QSizeGrip, QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut, QMovie, QColor

from config import INITIAL_SIZE, INITIAL_OPACITY, STAY_ON_TOP, WAKE_WORD

# -----------------------------
# Voice Recognition
# -----------------------------
class AudioRecorder(threading.Thread):
    def __init__(self, command_queue, status_queue, model_path="vosk-model-small-en-us-0.15"):
        super().__init__()
        self.command_queue = command_queue
        self.status_queue = status_queue
        self.model = vosk.Model(model_path)
        self.running = threading.Event()
        self.pyaudio_instance = pyaudio.PyAudio()

    def run(self):
        self.running.set()
        
        try:
            while self.running.is_set():
                self.status_queue.put({"type": "gif_change", "payload": "idle"})
                self.status_queue.put({"type": "status_update", "payload": "Listening for wake word 'J.A.R.V.I.S.'..."})
                wake_word_detected = self.listen_for_wake_word()
                
                if wake_word_detected and self.running.is_set():
                    self.status_queue.put({"type": "status_update", "payload": "Wake word detected! Please speak your command."})
                    self.status_queue.put({"type": "gif_change", "payload": "listening"})
                    command = self.record_command()
                    
                    if command:
                        self.command_queue.put({"type": "voice_command", "payload": command})
                    
        finally:
            self.pyaudio_instance.terminate()

    def listen_for_wake_word(self):
        stream = self.pyaudio_instance.open(format=pyaudio.paInt16, channels=1, rate=16000, input=True, frames_per_buffer=8000)
        rec = vosk.KaldiRecognizer(self.model, 16000)
        try:
            while self.running.is_set():
                data = stream.read(4000, exception_on_overflow=False)
                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    text = result.get('text', '')
                    if WAKE_WORD.lower() in text.lower():
                        return True
        finally:
            stream.stop_stream()
            stream.close()
        return False
        
    def record_command(self):
        self.status_queue.put({"type": "status_update", "payload": "Listening for command..."})
        stream = self.pyaudio_instance.open(format=pyaudio.paInt16, channels=1, rate=16000, input=True, frames_per_buffer=8000)
        rec = vosk.KaldiRecognizer(self.model, 16000)
        start_time = time.time()
        timeout = 5
        
        try:
            while time.time() - start_time < timeout:
                data = stream.read(4000, exception_on_overflow=False)
                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result())
                    text = result.get('text', '')
                    if text:
                        return text
        finally:
            stream.stop_stream()
            stream.close()
        
        return ""
    
    def stop(self):
        self.running.clear()
        self.status_queue.put({"type": "status_update", "payload": "Voice recognition is shutting down."})

# -----------------------------
# GUI Elements
# -----------------------------
class OutputWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool 
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(
             """
    QMainWindow { 
        background-color: rgba(10, 10, 20, 0.9); 
        border: 2px solid #00FFFF; 
        border-radius: 10px; 
        border-top: 1px dashed #00FFFF;
        border-bottom: 1px dashed #00FFFF;
    }
    QLabel { 
        color: #00FFFF; 
        font-size: 14px; 
        font-family: 'Consolas', 'Monospace'; 
        padding: 10px; 
    }
    """
        )
        self.label = QLabel("", self)
        self.label.setWordWrap(True)
        self.setCentralWidget(self.label)
        self.resize(420, 120)
        self.hide()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.hide)

    def show_for_duration(self, text: str, ms: int = 2500):
        self.label.setText(text)
        self.adjustSize()
        self.show()
        self._timer.start(ms)

class CommandListWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool 
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(
            """
            QMainWindow { background-color: rgba(26,26,26,0.9); border: 2px solid #00FFFF; border-radius: 10px; }
            QLabel { color: #FFFFFF; font-size: 14px; font-weight: bold; padding: 10px; }
            """
        )
        self.label = QLabel(self)
        self.label.setWordWrap(True)
        self.setCentralWidget(self.label)
        self.hide()

    def update_list(self, command_list_string, x, y):
        self.label.setText(command_list_string)
        self.adjustSize()
        self.move(x, y - self.height() - 5)
        self.show()

class CommandBox(QMainWindow):
    command_sent = pyqtSignal(str)

    def __init__(self, parent_orb, command_queue, output_queue, command_list_window):
        super().__init__(parent_orb)
        self.parent_orb = parent_orb
        self.command_queue = command_queue
        self.output_queue = output_queue
        self.command_list_window = command_list_window

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(360, 44)
        self.hide()

        self.text_input = QLineEdit(self)
        self.text_input.setPlaceholderText("Type a command number or phrase… (menu / reload)")
        self.text_input.setFixedSize(self.width() - 50, self.height())
        self.text_input.setStyleSheet(
            """
            QLineEdit { background-color: #333333; color: #00FFFF; border: 1px solid #00FFFF; border-radius: 8px; padding: 6px; }
            """
        )
        self.text_input.returnPressed.connect(self.process_command)
        self.text_input.editingFinished.connect(self.hide_windows)

        self.menu_button = QPushButton("…", self)
        self.menu_button.setFixedSize(40, 40)
        self.menu_button.move(self.width() - 40, 0)
        self.menu_button.setStyleSheet(
            """
            QPushButton { background-color: #1a1a1a; color: #FFFFFF; border: 1px solid #00FFFF; border-radius: 8px; font-size: 16px; }
            QPushButton:hover { background-color: #00FFFF; color: #1a1a1a; }
            """
        )
        self.menu_button.clicked.connect(self.show_three_dot_menu)

    def process_command(self):
        text = self.text_input.text().strip()
        self.hide_windows()
        if not text:
            self.hide(); return
        self.command_queue.put({"type": "text_command", "payload": text})
        self.text_input.clear(); self.hide()

    def hide_windows(self):
        self.command_list_window.hide()
        self.hide()

    def show_three_dot_menu(self):
        context_menu = QMenu(self)
        context_menu.setStyleSheet(
            """
            QMenu { background-color: #1a1a1a; border: 1px solid #00FFFF; border-radius: 8px; color: #FFFFFF; }
            QMenu::item { padding: 8px 16px; }
            QMenu::item:selected { background-color: #00FFFF; color: #1a1a1a; }
            QMenu::separator { height: 1px; background-color: #00FFFF; margin: 4px 0; }
            """
        )
        opacity_menu = context_menu.addMenu("Opacity")
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(20, 100)
        slider.setValue(int(self.parent_orb.windowOpacity() * 100))
        slider.valueChanged.connect(lambda val: self.parent_orb.setWindowOpacity(val / 100.0))
        slider_action = QWidgetAction(self)
        slider_action.setDefaultWidget(slider)
        opacity_menu.addAction(slider_action)

        context_menu.addSeparator()
        quit_action = context_menu.addAction("Quit J.A.R.V.I.S.")
        quit_action.triggered.connect(QApplication.quit)
        pos = self.mapToGlobal(self.menu_button.pos())
        context_menu.exec(pos)

    def showEvent(self, event):
        self.raise_(); self.activateWindow(); self.text_input.setFocus()
        self.command_queue.put({"type": "text_command", "payload": "menu"})
        super().showEvent(event)

class JarvisOrb(QMainWindow):
    def __init__(self, command_queue, output_queue):
        super().__init__()
        self.command_queue = command_queue
        self.output_queue = output_queue

        self.output_window = OutputWindow()
        self.command_list_window = CommandListWindow()

        self.output_check_timer = QTimer(self)
        self.output_check_timer.timeout.connect(self.check_output_queue)
        self.output_check_timer.start(75)

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(150, 150)
        self.resize(INITIAL_SIZE[0], INITIAL_SIZE[1])
        self.setWindowOpacity(INITIAL_OPACITY)
        self.setStyleSheet("QMainWindow { background-color: transparent; border: none; }")

        self.gif_label = QLabel(self)
        self.setCentralWidget(self.gif_label)
        try:
            self.movie_start = QMovie(GIF_START)
            self.movie_idle = QMovie(GIF_IDLE)
            self.movie_listening = QMovie(GIF_LISTENING)
            self.gif_label.setMovie(self.movie_start)
            self.movie_start.start()
            self.movie_start.finished.connect(self.play_idle_animation)
        except Exception:
            self.movie_start = None
            self.movie_idle = None
            self.movie_listening = None

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 0)
        shadow.setColor(QColor("#00FFFF"))
        self.gif_label.setGraphicsEffect(shadow)

        self.grip = QSizeGrip(self)
        self.grip.setStyleSheet("background-color: transparent;")

        self.command_box = CommandBox(self, self.command_queue, self.output_queue, self.command_list_window)

        self.hotkey_queue = queue.Queue()
        self.setup_global_hotkey()

        self.center()
        
        self.audio_recorder = AudioRecorder(self.command_queue, self.output_queue)
        self.audio_recorder.daemon = True
        self.audio_recorder.start()
    
    def setup_global_hotkey(self):
        try:
            keyboard.add_hotkey('home', self._global_hotkey_handler, suppress=True)
            print("Global hotkey 'Home' is listening...")
        except Exception as e:
            print(f"Error setting up global hotkey: {e}")

    def _global_hotkey_handler(self):
        self.hotkey_queue.put('home_pressed')
    
    def check_hotkey_queue(self):
        try:
            while True:
                hotkey_event = self.hotkey_queue.get_nowait()
                if hotkey_event == 'home_pressed':
                    self.toggle_text_input()
        except queue.Empty:
            pass

    def check_output_queue(self):
        try:
            while True:
                message = self.output_queue.get_nowait()
                if message is None:
                    continue
                
                if isinstance(message, dict):
                    if message.get("type") == "menu_list":
                        if self.command_box.isVisible():
                            self.command_list_window.update_list(message.get("payload", ""), self.command_box.x(), self.command_box.y())
                    elif message.get("type") == "status_update":
                        self.output_window.show_for_duration(message.get("payload", ""))
                    elif message.get("type") == "gif_change":
                        if message.get("payload") == "listening":
                            if self.movie_listening:
                                self.gif_label.setMovie(self.movie_listening)
                                self.movie_listening.start()
                        elif message.get("payload") == "idle":
                            if self.movie_idle:
                                self.gif_label.setMovie(self.movie_idle)
                                self.movie_idle.start()
                elif isinstance(message, str):
                    self.output_window.show_for_duration(str(message))

        except queue.Empty:
            pass
        finally:
            self.check_hotkey_queue()

    def play_idle_animation(self):
        if self.gif_label.movie():
            self.gif_label.movie().setScaledSize(self.size())
            if self.movie_idle:
                self.gif_label.setMovie(self.movie_idle)
                self.movie_idle.start()

    def center(self):
        screen_geo = self.screen().geometry()
        self.move((screen_geo.width() - self.width()) // 2, (screen_geo.height() - self.height()) // 2)

    def toggle_text_input(self):
        QTimer.singleShot(0, self._toggle_text_input_gui)

    def _toggle_text_input_gui(self):
        screen_geo = QApplication.primaryScreen().geometry()
        box_width = self.command_box.width()
        box_height = self.command_box.height()
        x_pos = screen_geo.width() - box_width - 20
        y_pos = screen_geo.height() - box_height - 60
        self.command_box.move(x_pos, y_pos)
        if self.command_box.isHidden():
            self.command_box.show()
            self.command_box.raise_()
            self.command_box.activateWindow()
            self.command_box.text_input.setFocus()
        else:
            self.command_box.hide()
            self.command_list_window.hide()
            self.command_box.text_input.clearFocus()

    def resizeEvent(self, event):
        self.grip.move(self.width() - self.grip.width(), self.height() - self.grip.height())
        if self.gif_label.movie():
            self.gif_label.movie().setScaledSize(self.size())
        super().resizeEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if getattr(self, 'old_pos', None) is not None and event.buttons() == Qt.MouseButton.LeftButton:
            delta = QPoint(event.globalPosition().toPoint() - self.old_pos)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self.old_pos = None
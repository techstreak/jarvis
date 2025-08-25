import math
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QRadialGradient
from PyQt6.QtCore import Qt, QTimer

class JarvisOrbWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.idle_rotations = [0, 0, 0]  # Angles for idle state
        self.listening_rotations = [0, 0, 0] # Angles for listening state
        self.state = "idle"

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16) # ~60 FPS
        
    def set_state(self, new_state):
        self.state = new_state
        self.update()

    def update_animation(self):
        # Translate CSS @keyframes into rotation logic
        # spin: 360 degrees in 5 seconds (5000ms), 360/5000 * 16ms = 1.152 degrees per frame
        self.idle_rotations[0] += 1.152  # outermost
        self.idle_rotations[1] -= 2.057  # middle (reverse)
        self.idle_rotations[2] += 1.152 # middle2 (reverse)
        
        # spin2: 360 degrees in 3.5 seconds (3500ms), 360/3500 * 16ms = 1.64 degrees per frame
        self.listening_rotations[0] -= 1.64 # middle (reverse)
        self.listening_rotations[1] += 1.152 # middle2 (reverse)
        self.listening_rotations[2] += 1.64 # inner
        
        # Keep rotations within 0-360 degrees
        for i in range(len(self.idle_rotations)):
            self.idle_rotations[i] %= 360
        for i in range(len(self.listening_rotations)):
            self.listening_rotations[i] %= 360

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        center_x = self.width() // 2
        center_y = self.height() // 2
        
        # Draw the main dark background circle
        painter.setPen(QPen(QColor("#0088ff"), 5))
        painter.setBrush(QColor("#000000"))
        painter.drawEllipse(center_x - 150, center_y - 150, 300, 300)

        # Draw the static outer circle
        painter.setPen(QPen(QColor("#0088ff"), 5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(center_x - 125, center_y - 125, 250, 250)
        
        # Drawing the animated parts based on the state
        if self.state == "listening":
            self._draw_listening_state(painter, center_x, center_y)
        else: # idle state
            self._draw_idle_state(painter, center_x, center_y)

    def _draw_listening_state(self, painter, x, y):
        # Draw the middle and inner circles for the listening animation
        
        # middle (spin2 reverse)
        painter.save()
        painter.translate(x, y)
        painter.rotate(self.listening_rotations[0])
        painter.setPen(QPen(QColor("#005aa8"), 12))
        painter.drawArc(-107, -107, 214, 214, 0 * 16, -180 * 16)
        painter.restore()

        # middle2 (spin reverse)
        painter.save()
        painter.translate(x, y)
        painter.rotate(self.listening_rotations[1])
        painter.setPen(QPen(QColor("#005aa8"), 6))
        painter.drawArc(-107, -107, 214, 214, 90 * 16, 180 * 16)
        painter.restore()

        # inner (spin2)
        painter.save()
        painter.translate(x, y)
        painter.rotate(self.listening_rotations[2] + 45)
        painter.setPen(QPen(QColor("#0088ff"), 5))
        painter.drawArc(-70, -70, 140, 140, 0 * 16, 180 * 16)
        painter.restore()

        # innermost
        painter.save()
        painter.translate(x, y)
        painter.rotate(-self.listening_rotations[1])
        painter.setPen(QPen(QColor("#0088ff"), 13))
        painter.drawEllipse(-57, -57, 115, 115)
        painter.restore()
        
    def _draw_idle_state(self, painter, x, y):
        # Draw circles for the idle animation
        
        # outermost
        painter.save()
        painter.translate(x, y)
        painter.rotate(self.idle_rotations[0])
        pen = QPen(QColor("#0088ff"), 10)
        painter.setPen(pen)
        painter.drawArc(-127, -127, 255, 255, 180 * 16, 270 * 16)
        painter.restore()

        # middle
        painter.save()
        painter.translate(x, y)
        painter.rotate(self.idle_rotations[1])
        painter.setPen(QPen(QColor("#005aa8"), 12))
        painter.drawArc(-107, -107, 215, 215, 0 * 16, -180 * 16)
        painter.restore()

        # middle2
        painter.save()
        painter.translate(x, y)
        painter.rotate(self.idle_rotations[2])
        painter.setPen(QPen(QColor("#005aa8"), 6))
        painter.drawArc(-107, -107, 215, 215, 90 * 16, 180 * 16)
        painter.restore()

        # inner (static)
        painter.setPen(QPen(QColor("#0088ff"), 5))
        painter.drawEllipse(x - 70, y - 70, 140, 140)

        # innermost3
        painter.setBrush(QBrush(QColor("#0088ff")))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(x - 17, y - 17, 35, 35)
        
        # innermost2
        painter.setPen(QPen(QColor("#0088ff"), 13))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(x - 40, y - 40, 80, 80)

        # innermost
        painter.save()
        painter.translate(x, y)
        painter.rotate(self.idle_rotations[0])
        painter.setPen(QPen(QColor("#0088ff"), 13))
        painter.drawArc(-57, -57, 115, 115, 90 * 16, 180 * 16)
        painter.restore()
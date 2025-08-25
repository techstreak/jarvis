import sys
import multiprocessing
import queue
import time
import keyboard
from PyQt6.QtWidgets import QApplication

from jarvis_brain import run_brain
from jarvis_gui import JarvisOrb

# Text-only launcher. Keeps brain in a separate process and GUI in main.

def run_gui(command_queue, output_queue):
    app = QApplication(sys.argv)
    orb = JarvisOrb(command_queue, output_queue)
    orb.show()
    sys.exit(app.exec())

if __name__ == '__main__':
    command_queue = multiprocessing.Queue()
    output_queue = multiprocessing.Queue()

    brain_process = multiprocessing.Process(target=run_brain, args=(command_queue, output_queue), daemon=True)
    brain_process.start()

    run_gui(command_queue, output_queue)
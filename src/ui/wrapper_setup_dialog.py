"""Interactive, pipe-only sign-in for the included local Wrapper."""
import json

from PyQt6.QtCore import QProcess, QProcessEnvironment, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPlainTextEdit,
                            QPushButton, QInputDialog, QLineEdit)

from core import wrapper_lite, wrapper_control


class WrapperSetupDialog(QDialog):
    completed = pyqtSignal(bool)

    def __init__(self, port, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Local Wrapper · Apple Music Sign In")
        self.resize(620, 370)
        self.port = port
        self._buffer = b""
        self._errors = b""
        self._cancelled = False
        self._done = False
        self._was_running = wrapper_lite.running()
        self.process = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYINSTALLER_RESET_ENVIRONMENT", "1")
        self.process.setProcessEnvironment(env)
        self.process.readyReadStandardOutput.connect(self._read_output)
        self.process.readyReadStandardError.connect(self._read_errors)
        self.process.finished.connect(self._finished)
        self.process.errorOccurred.connect(self._process_error)
        layout = QVBoxLayout(self)
        message = QLabel("The local Wrapper and its runtime are included. Sign in with your Apple Music account. "
                         "Your password is sent directly to the local sign-in process and is not saved by apmyx.")
        message.setWordWrap(True)
        layout.addWidget(message)
        self.progress = QPlainTextEdit()
        self.progress.setReadOnly(True)
        self.progress.setMaximumBlockCount(100)
        layout.addWidget(self.progress)
        self.close_button = QPushButton("Cancel")
        self.close_button.clicked.connect(self.reject)
        layout.addWidget(self.close_button)
        QTimer.singleShot(0, self._start)

    def _start(self):
        if self._cancelled:
            return
        action = "login" if wrapper_lite.installed() else "setup"
        arguments = wrapper_lite.command(action, self.port) + ["--gui"]
        self.progress.appendPlainText("Preparing the local Wrapper. The first start can take several minutes…")
        self.process.start(arguments[0], arguments[1:])

    def _read_errors(self):
        self._errors += bytes(self.process.readAllStandardError())
        self._errors = self._errors[-12000:]

    def _read_output(self):
        self._buffer += bytes(self.process.readAllStandardOutput())
        while b"\n" in self._buffer:
            line, self._buffer = self._buffer.split(b"\n", 1)
            try:
                event = json.loads(line)
            except (ValueError, UnicodeDecodeError):
                continue
            if event.get("event") == "status":
                self.progress.appendPlainText(event["message"])
            elif event.get("event") == "prompt":
                self._answer(event)

    def _answer(self, event):
        if self._cancelled:
            return
        kind = event.get("kind")
        labels = {"email": "Apple ID email", "password": "Apple ID password", "code": "Six-digit verification code"}
        mode = QLineEdit.EchoMode.Password if kind == "password" else QLineEdit.EchoMode.Normal
        value, accepted = QInputDialog.getText(self, "Apple Music Sign In", labels.get(kind, "Sign in"), mode)
        if not accepted:
            self.process.write((json.dumps({"cancel": True}) + "\n").encode())
            self.reject()
            return
        self.process.write((json.dumps({"value": value}) + "\n").encode())
        value = None

    def _process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.progress.appendPlainText("The included Wrapper helper could not start: " + self.process.errorString())
            self._done = True
            self.close_button.setText("Close")
            self.completed.emit(False)

    def _finished(self, code, status):
        self._read_output()
        self._read_errors()
        success = code == 0 and not self._cancelled
        self._done = True
        if success:
            if not self._was_running:
                wrapper_control.started["applemusicdecrypt"] = (("launcher",), self.port)
            self.progress.appendPlainText("Signed in. The local Wrapper is ready.")
        elif self._cancelled:
            self.progress.appendPlainText("Sign-in cancelled. You can try again from Settings → Wrapper.")
        else:
            self.progress.appendPlainText(self._errors.decode("utf-8", errors="replace").strip() or "Sign-in did not complete. Please try again.")
        self.close_button.setEnabled(True)
        self.close_button.setText("Done" if success else "Close")
        self.completed.emit(success)

    def reject(self):
        if self._done or self.process.state() == QProcess.ProcessState.NotRunning:
            self._cancelled = True
            if not self._done:
                self._done = True
                self.completed.emit(False)
            return super().reject()
        if not self._cancelled:
            self._cancelled = True
            self.progress.appendPlainText("Cancelling and saving the Wrapper session…")
            self.close_button.setEnabled(False)
            self.process.closeWriteChannel()
            self.process.terminate()

    def closeEvent(self, event):
        if not self._done and self.process.state() != QProcess.ProcessState.NotRunning:
            self.reject()
            event.ignore()
        else:
            super().closeEvent(event)

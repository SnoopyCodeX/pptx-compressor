from PyQt5 import QtWidgets, QtCore, QtGui

class MarqueeLabel(QtWidgets.QLabel):
    def __init__(self, text="", parent=None, speed=30):
        super().__init__(text, parent)
        self.speed = speed  # pixels per second
        self.offset = 0
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.update_offset)
        self.setText(text)
        self.setAlignment(QtCore.Qt.AlignVCenter | QtCore.Qt.AlignLeft)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.setMouseTracking(True)

    def setText(self, text):
        super().setText(text)
        self.offset = 0
        self.update()

    def enterEvent(self, event):
        # Start scrolling only if text is wider than label
        if self.fontMetrics().horizontalAdvance(self.text()) > self.width():
            self.timer.start(30)
        super().enterEvent(event)

    def leaveEvent(self, event):
        # Stop scrolling when mouse leaves
        self.timer.stop()
        self.offset = 0
        self.update()
        super().leaveEvent(event)

    def resizeEvent(self, event):
        # Reset offset when resizing
        self.offset = 0
        super().resizeEvent(event)

    def update_offset(self):
        self.offset += 1
        if self.offset > self.fontMetrics().horizontalAdvance(self.text()):
            self.offset = 0
        self.update()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        text_width = self.fontMetrics().horizontalAdvance(self.text())
        if text_width <= self.width():
            # Draw normally if it fits
            painter.drawText(self.rect(), QtCore.Qt.AlignVCenter | QtCore.Qt.AlignLeft, self.text())
        else:
            # Scrolling text
            x = -self.offset
            y = (self.height() + self.fontMetrics().ascent() - self.fontMetrics().descent()) // 2
            painter.drawText(x, y, self.text())
            painter.drawText(x + text_width + 50, y, self.text())  # space before looping

"""SZM Library Converter visual theme."""

STYLESHEET = """
QMainWindow, QWidget {
    background-color: #181b20;
    color: #e5e7eb;
    font-size: 13px;
}

QFrame#Sidebar {
    background-color: #202329;
    border-right: 1px solid #363b43;
}

QFrame#Panel {
    background-color: #24282f;
    border: 1px solid #363b43;
    border-radius: 8px;
}

QLabel#Brand {
    color: #d3ae6b;
    font-size: 23px;
    font-weight: bold;
}

QLabel#Heading {
    color: #d3ae6b;
    font-size: 24px;
    font-weight: bold;
}

QLabel#Muted {
    color: #9299a3;
}

QLabel#Success {
    color: #73b895;
}

QPushButton {
    background-color: #30353d;
    color: #e5e7eb;
    border: 1px solid #454b54;
    border-radius: 5px;
    padding: 10px 16px;
}

QPushButton:hover {
    background-color: #3b414a;
    border-color: #d3ae6b;
}

QPushButton:disabled {
    color: #656b74;
    background-color: #24282f;
}

QPushButton#Primary {
    background-color: #d3ae6b;
    color: #181b20;
    font-weight: bold;
}

QPushButton#Primary:hover {
    background-color: #e2bf80;
}

QPushButton#Primary:disabled {
    background-color: #514a3e;
    color: #9299a3;
}

QListWidget {
    background-color: #202329;
    border: none;
    outline: none;
}

QListWidget::item {
    padding: 15px 12px;
    margin: 3px;
    border-radius: 5px;
}

QListWidget::item:selected {
    background-color: #403a30;
    color: #d3ae6b;
}

QListWidget::item:hover {
    background-color: #30353d;
}

QLineEdit, QComboBox {
    background-color: #181b20;
    border: 1px solid #454b54;
    border-radius: 5px;
    padding: 10px;
}

QProgressBar {
    color: #000000;
    font-weight: bold;
    background-color: #9299a3;
    border: none;
    border-radius: 4px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #d3ae6b;
    border-radius: 4px;
}

QStatusBar {
    background-color: #202329;
    color: #9299a3;
}
"""

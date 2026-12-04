from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QLineEdit,
)

app=QApplication([])
window = QWidget()
layout=QVBoxLayout()
name_input = QLineEdit()

def on_click():
    label.setText("button clicked")
    

window.setWindowTitle("cliker")
window.resize(500, 300)


label= QLabel("Click this button")
button = QPushButton("click")

    
button.clicked.connect(on_click)


layout.addWidget(label)
layout.addWidget(button)



window.setLayout(layout)
window.show()
app.exec_()
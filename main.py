import sys
import os
from PyQt6 import uic
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox, QDialog, QFileDialog
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
import db

STYLE = """
QMainWindow {
    background-color: #f4f6f8;
}
QLabel#labelTitle, QLabel#labelHeader {
    font-size: 18px;
    font-weight: 600;
    color: #2b2f3a;
}
QLineEdit, QTextEdit, QListWidget {
    background-color: #ffffff;
    border: 1px solid #cbd3df;
    padding: 6px;
    border-radius: 6px;
    font-size: 14px;
}
QPushButton {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #5fb7ff, stop:1 #4a8fe8);
    color: white;
    border-radius: 6px;
    padding: 6px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #3b78d6;
}
QListWidget::item {
    padding: 8px;
}
QLabel {
    color: #333333;
}
"""

class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi('ui_login.ui', self)
        self.setStyleSheet(STYLE)
        self.pushButtonLogin.clicked.connect(self.handle_login)
        self.pushButtonRegister.clicked.connect(self.handle_register)
        self.statusLabel.setText('')
        self.profilePic.setScaledContents(True)
        try:
            pix = QPixmap(os.path.join('images', 'profile.png'))
            if not pix.isNull():
                self.profilePic.setPixmap(pix.scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio))
        except Exception:
            pass

    def handle_login(self):
        username = self.lineEditUser.text().strip()
        password = self.lineEditPass.text().strip()
        if not username or not password:
            self.statusLabel.setText('Введите имя пользователя и пароль')
            return
        user_id = db.validate_user(username, password)
        if user_id:
            self.open_main(user_id)
        else:
            self.statusLabel.setText('Неверные данные или пользователь не зарегистрирован')

    def handle_register(self):
        username = self.lineEditUser.text().strip()
        password = self.lineEditPass.text().strip()
        if not username or not password:
            self.statusLabel.setText('Введите имя пользователя и пароль для регистрации')
            return
        created = db.create_user(username, password)
        if created:
            self.statusLabel.setText('Регистрация успешна. Теперь войдите.')
        else:
            self.statusLabel.setText('Пользователь с таким именем уже существует')

    def open_main(self, user_id):
        self.hide()  # вместо close() — чтобы не разрушать объект окна
        self.main = MainWindow(user_id, self)  # передаём ссылку на себя
        self.main.show()


class NoteDialog(QDialog):
    def __init__(self, parent=None, note=None):
        super().__init__(parent)
        uic.loadUi('ui_note.ui', self)
        self.setStyleSheet(STYLE)
        self.note = note
        if note:
            self.lineEditTitle.setText(note.get('title') or '')
            self.textEditContent.setPlainText(note.get('content') or '')
        self.btnSave.clicked.connect(self.accept)
        self.btnCancel.clicked.connect(self.reject)

    def get_data(self):
        title = self.lineEditTitle.text().strip() or 'Без названия'
        content = self.textEditContent.toPlainText()
        return title, content


class MainWindow(QMainWindow):
    def __init__(self, user_id, login_window):
        super().__init__()
        uic.loadUi('ui_main.ui', self)
        self.setStyleSheet(STYLE)
        self.user_id = user_id
        self.login_window = login_window  # сохраняем ссылку
        user = db.get_user_by_id(user_id)
        self.labelHeader.setText(f'Заметки пользователя: {user.get("username")}')
        self.labelUserInfo.setText(f'ID: {user.get("id")}   Зарегистрирован: {user.get("created_at")}')
        self.load_notes()
        self.listWidgetNotes.currentItemChanged.connect(self.display_selected)
        self.btnAdd.clicked.connect(self.add_note)
        self.btnEdit.clicked.connect(self.edit_note)
        self.btnDelete.clicked.connect(self.delete_note)
        self.btnExport.clicked.connect(self.export_csv)
        self.btnImport.clicked.connect(self.import_csv)
        self.btnLogout.clicked.connect(self.logout)
        self.textEditNote.setReadOnly(False)
        self.listWidgetNotes.setSelectionMode(self.listWidgetNotes.SelectionMode.SingleSelection)

    def load_notes(self):
        self.listWidgetNotes.clear()
        notes = db.get_notes_for_user(self.user_id)
        self.notes_cache = notes
        for n in notes:
            title = n.get('title') or 'Без названия'
            created = n.get('updated_at') or ''
            display = f'{title}   [{created[:19]}]'
            self.listWidgetNotes.addItem(display)

    def display_selected(self):
        idx = self.listWidgetNotes.currentRow()
        if idx < 0:
            self.textEditNote.setPlainText('')
            return
        note = self.notes_cache[idx]
        self.textEditNote.setPlainText(note.get('content') or '')

    def add_note(self):
        dlg = NoteDialog(self)
        if dlg.exec() == 1:
            title, content = dlg.get_data()
            db.add_note(self.user_id, title, content)
            self.load_notes()

    def edit_note(self):
        idx = self.listWidgetNotes.currentRow()
        if idx < 0:
            QMessageBox.information(self, 'Внимание', 'Выберите заметку для редактирования')
            return
        note = self.notes_cache[idx]
        dlg = NoteDialog(self, note)
        if dlg.exec() == 1:
            title, content = dlg.get_data()
            db.update_note(note['id'], title, content)
            self.load_notes()

    def delete_note(self):
        idx = self.listWidgetNotes.currentRow()
        if idx < 0:
            QMessageBox.information(self, 'Внимание', 'Выберите заметку для удаления')
            return
        note = self.notes_cache[idx]
        confirm = QMessageBox.question(
            self, 'Подтвердите', f'Удалить заметку "{note.get("title")}"?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if confirm == QMessageBox.StandardButton.Yes:
            db.delete_note(note['id'])
            self.load_notes()

    def export_csv(self):
        filename, _ = QFileDialog.getSaveFileName(self, 'Сохранить CSV', '', 'CSV Files (*.csv)')
        if not filename:
            return
        ok = db.export_notes_to_csv(self.user_id, filename)
        if ok:
            QMessageBox.information(self, 'Экспорт', 'Экспорт выполнен успешно')
        else:
            QMessageBox.warning(self, 'Ошибка', 'Не удалось сохранить файл')

    def import_csv(self):
        filename, _ = QFileDialog.getOpenFileName(self, 'Открыть CSV', '', 'CSV Files (*.csv)')
        if not filename:
            return
        created = db.import_notes_from_csv(self.user_id, filename)
        QMessageBox.information(self, 'Импорт', f'Импортировано записей: {created}')
        self.load_notes()

    def logout(self):
        self.hide()
        self.login_window.show()


if __name__ == '__main__':
    db.initialize_database()
    app = QApplication(sys.argv)
    window = LoginWindow()
    window.show()
    sys.exit(app.exec())

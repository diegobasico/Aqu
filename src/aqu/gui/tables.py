"""Tablas Qt con portapapeles TSV compatible con Excel."""
import csv
import io
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, Signal
from PySide6.QtGui import QKeySequence, QColor
from PySide6.QtWidgets import QApplication, QTableView, QMenu, QAbstractItemView, QMessageBox, QStyledItemDelegate, QComboBox, QHeaderView
from .inputs import parse_cell, paste_cells, SOILS
from .exports import display_value


class GridModel(QAbstractTableModel):
    invalid = Signal(str)

    def __init__(self, headers, rows, editable=False, parent=None, shades=None):
        super().__init__(parent)
        self.headers = list(headers)
        self.rows = [list(r) for r in rows]
        self.editable = editable
        self.shades = shades or set()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        value = self.rows[index.row()][index.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            return display_value(value, self.headers[index.column()])
        if role == Qt.ItemDataRole.EditRole:
            return '' if value is None else str(value)
        if role == Qt.ItemDataRole.BackgroundRole and (index.row(), index.column()) in self.shades:
            return QColor('#F4EBD8')
        if role == Qt.ItemDataRole.ForegroundRole and (index.row(), index.column()) in self.shades:
            return QColor('#40382B')
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            return self.headers[section] if orientation == Qt.Orientation.Horizontal else str(section+1)
        return None

    def flags(self, index):
        flags = super().flags(index)
        return flags | Qt.ItemFlag.ItemIsEditable if index.isValid() and self.editable else flags

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not self.editable or not index.isValid() or role != Qt.ItemDataRole.EditRole:
            return False
        try:
            self.rows[index.row()][index.column()] = parse_cell(index.column(), value)
        except ValueError as exc:
            self.invalid.emit(f'Fila {index.row()+1}: {exc}')
            return False
        self.dataChanged.emit(index, index, [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole])
        return True

    def replace(self, rows):
        self.beginResetModel()
        self.rows = [list(r) for r in rows]
        self.endResetModel()

    def paste(self, top, left, text):
        if not self.editable:
            return
        self.replace(paste_cells(self.rows, top, left, text))


class SoilDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QComboBox(parent)
        editor.addItems(['', *SOILS])
        editor.setEditable(False)
        return editor

    def setEditorData(self, editor, index):
        editor.setCurrentText(index.data(Qt.ItemDataRole.EditRole) or '')

    def setModelData(self, editor, model, index):
        model.setData(index, editor.currentText(), Qt.ItemDataRole.EditRole)


class Grid(QTableView):
    def __init__(self, model, parent=None):
        super().__init__(parent)
        self.setModel(model)
        self.setWordWrap(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        header = self.horizontalHeader()
        header.setStretchLastSection(False)
        header.setResizeContentsPrecision(-1)  # Todas las filas, no solo las visibles.
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.resizeColumnsToContents()
        if model.editable:
            self.setItemDelegateForColumn(2, SoilDelegate(self))
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.setAlternatingRowColors(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)
        model.invalid.connect(lambda message: QMessageBox.warning(self, 'Dato inválido', message))

    def copy(self, headers=False):
        indices = self.selectedIndexes()
        model = self.model()
        if not indices:
            return
        rows = range(min(i.row() for i in indices), max(i.row() for i in indices)+1)
        cols = range(min(i.column() for i in indices), max(i.column() for i in indices)+1)
        stream = io.StringIO()
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        if headers:
            writer.writerow([model.headers[c] for c in cols])
        for r in rows:
            writer.writerow([model.rows[r][c] if model.rows[r][c] is not None else '' for c in cols])
        QApplication.clipboard().setText(stream.getvalue())

    def paste(self):
        if not self.model().editable:
            return
        index = self.currentIndex()
        try:
            self.model().paste(max(0,index.row()), max(0,index.column()), QApplication.clipboard().text())
        except ValueError as exc:
            QMessageBox.warning(self, 'Pegado rechazado', str(exc))

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy(); return
        if event.matches(QKeySequence.StandardKey.Paste) and self.model().editable:
            self.paste(); return
        if event.key() == Qt.Key.Key_Delete and self.model().editable:
            for index in self.selectedIndexes():
                self.model().setData(index, '')
            return
        super().keyPressEvent(event)

    def menu(self, position):
        menu = QMenu(self)
        menu.addAction('Copiar selección', self.copy)
        menu.addAction('Copiar con encabezados', lambda: self.copy(True))
        menu.addAction('Seleccionar todo', self.selectAll)
        if self.model().editable:
            menu.addAction('Pegar', self.paste)
        menu.exec(self.viewport().mapToGlobal(position))

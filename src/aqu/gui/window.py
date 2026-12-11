"""Interfaz Qt; el motor y las memorias son compartidos con la CLI."""
import csv
import logging
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from collections.abc import Callable

from PySide6.QtCore import QObject, QThread, Qt, Signal, Slot, QLocale, QUrl, QDate, QSize, QTimer, QByteArray, QRectF, QEvent, QSettings
from PySide6.QtGui import QDoubleValidator, QPixmap, QKeySequence, QShortcut, QDesktopServices, QCursor, QIcon, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QFormLayout, QGroupBox, QCheckBox, QLabel, QLineEdit, QPushButton, QComboBox,
    QScrollArea, QMenu, QFileDialog, QMessageBox, QStackedWidget, QSizePolicy, QProgressBar, QDateEdit, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QToolButton,
)
from PySide6.QtSvg import QSvgRenderer
from .. import __version__
from ..compatibility import selection_error, toggle_error, selection_notices
from ..data import example_case
from ..parameters import spt_options, advanced_options, project_info, fs_criteria
from .exports import export_table, validate_export_destination
from ..excel import worksheet_name, DATA_ROW
from ..main import run, DEFAULT_FS, DEFAULT_SETTLEMENT
from ..memorias import generate
from ..presentation import method_label
from ..safety_factor import METHODS as FS_METHODS
from ..settlement import METHODS as SETTLEMENT_METHODS
from .inputs import COLUMNS, PARAMETERS, build_input
from .tables import Grid, GridModel


# Iconos vectoriales locales: el color se toma de la paleta de Qt, salvo
# la acción principal (azul). No dependen de fuentes ni archivos externos.
_ICON_PATHS = {
    'play': '<path d="M7 4.5 20 12 7 19.5Z" fill="currentColor" stroke="none"/>',
    'copy': '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M5 16H4V3h12v2"/>',
    'csv': '<path d="M5 3h10l4 4v14H5zM15 3v5h4M8 12h8M8 16h8"/><path d="M11 11v7"/>',
    'excel': '<path d="M5 3h10l4 4v14H5zM15 3v5h4M8 11h8v7H8zM8 14.5h8M12 11v7"/>',
    'pdf': '<path d="M5 3h10l4 4v14H5zM15 3v5h4M8 17l3-7 3 7M9 15h4M15 18h2"/>',
    'image': '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8" cy="9" r="1.5"/><path d="m4 17 5-5 4 4 3-6 5 7"/>',
    'zoom-out': '<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5M7 10h6"/>',
    'zoom-in': '<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5M7 10h6M10 7v6"/>',
    'actual': '<rect x="4" y="4" width="16" height="16" rx="1"/><path d="M8 10l2-2v8M13 10l2-2v8"/>',
    'fit': '<path d="M9 3H3v6M15 3h6v6M3 15v6h6M21 15v6h-6"/><rect x="7" y="7" width="10" height="10" rx="1"/>',
}


def action_icon(widget, name):
    color = '#2589e8' if name == 'play' else widget.palette().color(QPalette.ColorRole.ButtonText).name()
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
           'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
           'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
           + _ICON_PATHS[name] + '</svg>').replace('currentColor', color)
    renderer = QSvgRenderer(QByteArray(svg.encode('utf-8')))
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, 48, 48))
    painter.end()
    pixmap.setDevicePixelRatio(2.0)
    return QIcon(pixmap)


def toolbar_button(label, icon, callback, parent):
    button = QToolButton(parent)
    button.setText(label)
    button.setToolTip(label)
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    button.setIcon(action_icon(button, icon))
    button.setIconSize(QSize(18, 18))
    button.setMinimumHeight(30)
    button.clicked.connect(lambda _checked=False: callback())
    return button


def main_action(label, icon, callback, parent, *, primary=False):
    button = QPushButton(label, parent)
    button.setIcon(action_icon(button, icon))
    button.setIconSize(QSize(24, 24) if primary else QSize(20, 20))
    button.setMinimumHeight(42 if primary else 36)
    button.setMinimumWidth(205 if primary else 180)
    if primary:
        font = button.font()
        font.setBold(True)
        button.setFont(font)
    button.clicked.connect(callback)
    return button


class CompactCriteriaTable(QTableWidget):
    """Altura determinada por el encabezado y las tres filas, no por el área libre."""
    def __init__(self):
        super().__init__(3, 2)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setWordWrap(False)
        self.verticalHeader().hide()
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.horizontalHeader().setStretchLastSection(False)
        self.horizontalHeader().setResizeContentsPrecision(-1)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._height_timer = QTimer(self)
        self._height_timer.setSingleShot(True)
        self._height_timer.timeout.connect(self.fit_height)
        self.horizontalHeader().sectionResized.connect(self.schedule_height)

    def schedule_height(self, *_):
        self._height_timer.start(0)

    def fit_height(self):
        self.resizeRowsToContents()
        height = self.horizontalHeader().height() + sum(self.rowHeight(r) for r in range(self.rowCount())) + 2*self.frameWidth()
        if self.horizontalHeader().length() > self.viewport().width():
            height += self.horizontalScrollBar().sizeHint().height()
        if self.minimumHeight() != height or self.maximumHeight() != height:
            self.setFixedHeight(height)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.schedule_height()

    def showEvent(self, event):
        super().showEvent(event)
        self.schedule_height()


class Worker(QObject):
    progress = Signal(int, str)
    done = Signal(object)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, task: Callable):
        super().__init__()
        self.task = task

    @Slot()
    def execute(self):
        try:
            self.done.emit(self.task(self.progress.emit))
        except Exception as exc:
            self.failed.emit(f'{type(exc).__name__}: {exc}')
        finally:
            self.finished.emit()


class TaskWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.thread = None
        self.worker = None
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setFixedWidth(180)
        self.progress.setFormat('%p%')
        self.statusBar().addPermanentWidget(self.progress)
        self.progress.hide()

    @Slot(int, str)
    def update_progress(self, percent, message):
        self.progress.setValue(percent)
        self.statusBar().showMessage(message)

    def start_task(self, task, done, failed):
        if self.thread is not None:
            return
        self.update_progress(0, 'Preparando operación…')
        self.progress.show()
        self.thread = QThread(self)
        self.worker = Worker(task)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.execute)
        self.worker.progress.connect(self.update_progress)
        self.worker.done.connect(done)
        self.worker.failed.connect(failed)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.cleanup_task)
        self.thread.start()

    @Slot()
    def cleanup_task(self):
        if self.thread is not None:
            self.thread.deleteLater()
        self.thread = None
        self.worker = None
        self.progress.hide()
        self.task_finished()

    def task_finished(self):
        pass

    def closeEvent(self, event):
        if self.thread is not None:
            QMessageBox.information(self, 'Proceso activo', 'Hay una operación en curso.')
            event.ignore()
        else:
            super().closeEvent(event)


class MethodsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.selected = {f'fs:{n}' for n in DEFAULT_FS} | {f's:{n}' for n in DEFAULT_SETTLEMENT}
        self.boxes = {}
        layout = QVBoxLayout(self)
        for title, prefix, methods in [('Análisis de licuefacción', 'fs:', FS_METHODS), ('Estimación de asentamientos', 's:', SETTLEMENT_METHODS)]:
            group = QGroupBox(title)
            group_layout = QVBoxLayout(group)
            for name in methods:
                key = prefix + name
                box = QCheckBox(method_label(name))
                box.clicked.connect(lambda checked, k=key: self.toggle(k, checked))
                self.boxes[key] = box
                group_layout.addWidget(box)
            layout.addWidget(group)
        self.notes = QLabel()
        self.notes.setWordWrap(True)
        layout.addWidget(self.notes)
        layout.addWidget(QLabel('El índice de Iwasaki se calcula automáticamente por cada método de FS.'))
        layout.addStretch()
        self.refresh()

    def toggle(self, key, checked):
        if not toggle_error(key, self.selected):
            if checked:
                self.selected.add(key)
            else:
                self.selected.discard(key)
        self.refresh()

    def refresh(self):
        reasons = []
        for key, box in self.boxes.items():
            reason = toggle_error(key, self.selected)
            box.setChecked(key in self.selected)
            box.setEnabled(reason is None)
            box.setToolTip(reason or '')
            if reason and reason not in reasons:
                reasons.append(reason)
        reasons.extend(selection_notices(*self.methods()))
        self.notes.setText('Observaciones\n' + '\n'.join(f'{i}. {r}' for i,r in enumerate(reasons,1)) if reasons else '')
        self.notes.setVisible(bool(reasons))

    def methods(self):
        return ([n for n in FS_METHODS if f'fs:{n}' in self.selected],
                [n for n in SETTLEMENT_METHODS if f's:{n}' in self.selected])


class ProjectPage(QWidget):
    def __init__(self, data):
        super().__init__()
        info = project_info(data)
        layout = QFormLayout(self)
        self.name = QLineEdit(info['name']); self.engineer = QLineEdit(info['engineer'])
        self.date = QDateEdit(QDate.fromString(info['date'], Qt.DateFormat.ISODate))
        self.date.setCalendarPopup(True); self.date.setDisplayFormat('dd/MM/yyyy')
        layout.addRow('Nombre del proyecto', self.name)
        layout.addRow('Profesional responsable', self.engineer)
        layout.addRow('Fecha', self.date)

    def values(self):
        return dict(name=self.name.text().strip(), engineer=self.engineer.text().strip(), date=self.date.date().toString(Qt.DateFormat.ISODate))


class ParametersPage(QWidget):
    def __init__(self, data):
        super().__init__()
        self.edits = {}
        root = QVBoxLayout(self)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); root.addWidget(scroll)
        panel = QWidget(); scroll.setWidget(panel); content = QVBoxLayout(panel)

        def group(title):
            box = QGroupBox(title); form = QFormLayout(box); content.addWidget(box); return form
        def numeric(value):
            edit = QLineEdit('' if value is None else str(value))
            validator = QDoubleValidator(edit); validator.setLocale(QLocale.c())
            validator.setNotation(QDoubleValidator.Notation.StandardNotation); edit.setValidator(validator)
            return edit
        def combo(items, selected):
            box = QComboBox()
            for label, value in items: box.addItem(label, value)
            box.setCurrentIndex(box.findData(selected)); return box
        general = group('Condiciones sísmicas y geotécnicas')
        for key, label in PARAMETERS[:-2]:
            edit = numeric(data[key]); self.edits[key] = edit; general.addRow(label, edit)
        note = QLabel('Campo libre, terreno horizontal, sin sobrecarga superficial; presión de poros hidrostática. El perfil define profundidad y discretización.'); note.setWordWrap(True); general.addRow(note)
        spt = group('Características del ensayo SPT (Youd et al., 2001, tabla 2)')
        opts = spt_options(data)
        self.diameter = numeric(opts['borehole_mm']); spt.addRow('Diámetro de perforación (mm)', self.diameter)
        spt.addRow(QLabel('Diámetros admitidos: 65–115, 150 o 200 mm.'))
        self.sampler = combo([('Cuchara partida estándar con revestimiento', True), ('Cuchara partida sin revestimiento', False)], opts['liner']); spt.addRow('Muestreador y revestimiento', self.sampler)
        self.cs = combo([('1.10', 1.1),('1.20',1.2),('1.30',1.3)], opts['cs_unlined']); spt.addRow('CS sin revestimiento', self.cs)
        self.sampler.currentIndexChanged.connect(lambda: self.cs.setEnabled(not self.sampler.currentData())); self.cs.setEnabled(not opts['liner'])
        self.rod_mode = combo([('Profundidad del ensayo + longitud adicional', 'offset'), ('Longitud fija para todos los ensayos', 'fixed')], opts['rod_mode']); spt.addRow('Longitud de barras',self.rod_mode)
        self.rod_value = numeric(opts['rod_value']); spt.addRow('Longitud adicional o fija (m)',self.rod_value)
        note = QLabel('N-SPT de campo sin corregir; posición del ensayo: centro del estrato. Tokimatsu–Yoshimi conserva su normalización japonesa (no usa CB, CR ni CS de NCEER).'); note.setWordWrap(True); spt.addRow(note)
        criteria = group('Límites del factor de seguridad')
        for key,label in PARAMETERS[-2:]:
            edit=numeric(data[key]); self.edits[key]=edit; criteria.addRow(label,edit)
        self.criteria = CompactCriteriaTable()
        self.criteria.setHorizontalHeaderLabels(['Factor de seguridad','Interpretación'])
        criteria.addRow(self.criteria)
        def refresh_criteria():
            try:
                limits={k:float(self.edits[k].text()) for k,_ in PARAMETERS[-2:]}
                if not 0 < limits['limite_fs_inferior'] < limits['limite_fs_superior']: raise ValueError()
                rows=fs_criteria(limits)
            except ValueError:
                rows=[('—','Ingrese límites válidos y crecientes.')]*3
            for r,row in enumerate(rows):
                for c,value in enumerate(row): self.criteria.setItem(r,c,QTableWidgetItem(value))
            self.criteria.fit_height()
            self.criteria.schedule_height()
        for key,_ in PARAMETERS[-2:]: self.edits[key].textChanged.connect(refresh_criteria)
        refresh_criteria()
        note=QLabel('La condición marginal es un criterio académico de interpretación, no un límite normativo universal. El LPI conserva FS = 1 como umbral propio.'); note.setWordWrap(True); criteria.addRow(note)
        self.advanced_check=QCheckBox('Modificar parámetros avanzados (factores de resistencia)'); content.addWidget(self.advanced_check)
        advanced = group('Correcciones por confinamiento y esfuerzo cortante estático')
        defaults=advanced_options(data)
        self.youd_ksigma=numeric(defaults['youd_ksigma']); advanced.addRow('Kσ — Youd (2001)', self.youd_ksigma)
        self.bi_ksigma=numeric(defaults['bi_ksigma']); self.bi_ksigma.setPlaceholderText('Automático según BI2014'); advanced.addRow('Kσ — Boulanger e Idriss (2014)', self.bi_ksigma)
        self.kalpha=numeric(defaults['kalpha']); advanced.addRow('Kα — Youd y BI2014', self.kalpha)
        note=QLabel('Valores manuales: factores suministrados por el profesional, no cálculo de pendiente ni de esfuerzo cortante estático. BI2014 calcula Kσ si se deja vacío. No se transfieren a Tokimatsu–Yoshimi ni Tokimatsu–Seed.'); note.setWordWrap(True); advanced.addRow(note)
        box=advanced.parentWidget(); box.hide(); self.advanced_check.toggled.connect(box.setVisible)
        content.addStretch()

    def values(self):
        values={key: edit.text() for key, edit in self.edits.items()}
        values['spt_options']=dict(borehole_mm=self.diameter.text(), liner=self.sampler.currentData(), cs_unlined=self.cs.currentData(), rod_mode=self.rod_mode.currentData(), rod_value=self.rod_value.text())
        if self.advanced_check.isChecked():
            values['advanced']=dict(youd_ksigma=self.youd_ksigma.text(), bi_ksigma=self.bi_ksigma.text() or None, kalpha=self.kalpha.text())
        else:
            values['advanced']=advanced_options({})
        return values


class SPTPage(QWidget):
    def __init__(self, data):
        super().__init__()
        layout = QVBoxLayout(self)
        note = QLabel('Pegue bloques de Excel sin encabezados desde la celda inicial (Ctrl+V). '
                      'Las filas se amplían automáticamente. SUCS limitado al alcance del motor.')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.model = GridModel([label for _,label in COLUMNS],
                               [[layer.get(key) for key,_ in COLUMNS] for layer in data['layers']], True, self)
        self.grid = Grid(self.model)
        layout.addWidget(self.grid)
        actions = QHBoxLayout()
        for label, callback in [('Agregar fila', self.add), ('Eliminar filas seleccionadas', self.remove), ('Limpiar perfil', self.clear), ('Cargar ejemplo', self.example)]:
            button = QPushButton(label); button.clicked.connect(callback); actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)

    def add(self):
        self.model.replace(self.model.rows + [[None]*len(COLUMNS)])

    def remove(self):
        remove = {i.row() for i in self.grid.selectedIndexes()}
        self.model.replace([r for i,r in enumerate(self.model.rows) if i not in remove] or [[None]*len(COLUMNS)])

    def clear(self):
        self.model.replace([[None]*len(COLUMNS)])

    def example(self):
        self.model.replace([[layer.get(key) for key,_ in COLUMNS] for layer in example_case()['layers']])


class GraphView(QScrollArea):
    def __init__(self):
        super().__init__()
        self.pixmap = QPixmap()
        self.path = None
        self.zoom = 1.0
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label = QLabel('Sin gráfico disponible')
        self.label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWidget(self.label)
        self.setWidgetResizable(False)
        self.label.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.label.customContextMenuRequested.connect(self.menu)
        self.shortcut = QShortcut(QKeySequence.StandardKey.Copy, self)
        self.shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.shortcut.activated.connect(self.copy)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.label.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._pan = None
        self.label.installEventFilter(self)
        self.viewport().installEventFilter(self)

    def set_graph(self, path):
        self.path = path
        self.pixmap = QPixmap(str(path)) if path and path.is_file() else QPixmap()
        self.fit()

    def fit(self):
        self.zoom = 1.0
        self.update_image()

    def zoom_by(self, factor):
        self.zoom = min(16., max(.25, self.zoom*factor))
        self.update_image()

    def actual_size(self):
        if not self.pixmap.isNull():
            fit = min(self.viewport().width()/self.pixmap.width(), self.viewport().height()/self.pixmap.height())
            self.zoom = min(16., 1/max(fit,.001)); self.update_image()

    def update_image(self):
        if self.pixmap.isNull():
            self.label.clear(); self.label.setText('No hay gráfico para esta selección.'); self.label.resize(self.label.sizeHint()); return
        # Escalar desde la imagen original de 600 dpi, no desde un preview.
        base=self.pixmap.size().scaled(self.maximumViewportSize(),Qt.AspectRatioMode.KeepAspectRatio)
        target=QSize(max(1,min(self.pixmap.width()*2,int(base.width()*self.zoom))),max(1,min(self.pixmap.height()*2,int(base.height()*self.zoom))))
        scaled=self.pixmap.scaled(target,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        self.label.setPixmap(scaled); self.label.resize(scaled.size())

    def resizeEvent(self, event):
        super().resizeEvent(event); self.update_image()

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta=event.angleDelta().y()
            if delta: self.zoom_by(1.25 if delta>0 else .8)
            event.accept(); return
        super().wheelEvent(event)

    def eventFilter(self, watched, event):
        # Coordenadas globales: el contenido se mueve bajo el puntero.
        kind = event.type()
        if watched in (getattr(self, 'label', None), self.viewport()):
            if kind == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.MiddleButton and not self.pixmap.isNull():
                self._pan = (event.globalPosition(), self.horizontalScrollBar().value(), self.verticalScrollBar().value())
                self._pan_widget = watched
                watched.grabMouse()
                self.label.setCursor(Qt.CursorShape.ClosedHandCursor)
                self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
                return True
            if getattr(self, '_pan', None) is not None:
                if kind == QEvent.Type.MouseMove:
                    origin, x, y = self._pan
                    delta = event.globalPosition() - origin
                    self.horizontalScrollBar().setValue(x - round(delta.x()))
                    self.verticalScrollBar().setValue(y - round(delta.y()))
                    return True
                if (kind == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.MiddleButton) or kind in (QEvent.Type.UngrabMouse, QEvent.Type.Hide):
                    self._pan = None
                    if QWidget.mouseGrabber() is self._pan_widget:
                        self._pan_widget.releaseMouse()
                    self.label.unsetCursor()
                    self.viewport().unsetCursor()
                    return kind == QEvent.Type.MouseButtonRelease
        return super().eventFilter(watched, event)

    def copy(self):
        if not self.pixmap.isNull():
            QApplication.clipboard().setPixmap(self.pixmap)

    def menu(self, position):
        menu = QMenu(self)
        action = menu.addAction('Copiar gráfico', self.copy)
        action.setEnabled(not self.pixmap.isNull())
        menu.exec(self.label.mapToGlobal(position))




def read_table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        headers = next(reader, [])
        rows = list(reader)
    # Usar el mismo sombreado de la exportación Excel (sin exponer booleanos).
    from openpyxl import load_workbook
    workbook = load_workbook(path.parent.parent/'excel'/'resultados.xlsx', read_only=False)
    shades = set()
    try:
        sheet = workbook[worksheet_name(path.stem)[:31]]
        for r, values in enumerate(rows):
            for c in range(len(values)):
                fill = sheet.cell(r+DATA_ROW,c+1).fill
                if fill.patternType == 'solid' and fill.fgColor.type == 'rgb' and str(fill.fgColor.rgb).endswith('F4EBD8'):
                    shades.add((r,c))
    finally:
        workbook.close()
    return headers, rows, shades


class ResultPage(QWidget):
    def __init__(self, entries):
        super().__init__()
        self.entries = entries
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.method = QComboBox(); self.mode = QComboBox()
        for label, _, _ in entries:
            self.method.addItem(label)
        self.mode.addItems(['Tabla', 'Gráfico'])
        controls.addWidget(QLabel('Resultado')); controls.addWidget(self.method, 1)
        controls.addWidget(QLabel('Vista')); controls.addWidget(self.mode)
        layout.addLayout(controls)
        self.stack = QStackedWidget()
        self.grid = Grid(GridModel([], [], parent=self))
        self.graph = GraphView()
        self.stack.addWidget(self.grid); self.stack.addWidget(self.graph)
        self.table_actions = QWidget()
        table_bar = QHBoxLayout(self.table_actions); table_bar.setContentsMargins(0, 0, 0, 0)
        for label, icon, callback in [
            ('Copiar', 'copy', self.grid.copy),
            ('Guardar CSV…', 'csv', lambda: self.save_table('.csv')),
            ('Guardar Excel…', 'excel', lambda: self.save_table('.xlsx')),
            ('Guardar PDF…', 'pdf', lambda: self.save_table('.pdf')),
        ]:
            table_bar.addWidget(toolbar_button(label, icon, callback, self.table_actions))
        table_bar.addStretch(); layout.addWidget(self.table_actions)
        self.graph_actions = QWidget()
        graph_bar = QHBoxLayout(self.graph_actions); graph_bar.setContentsMargins(0, 0, 0, 0)
        for label, icon, callback in [
            ('Alejar', 'zoom-out', lambda: self.graph.zoom_by(.8)),
            ('Acercar', 'zoom-in', lambda: self.graph.zoom_by(1.25)),
            ('100 %', 'actual', self.graph.actual_size),
            ('Ajustar', 'fit', self.graph.fit),
            ('Copiar', 'copy', self.graph.copy),
            ('Guardar imagen…', 'image', self.save_graph),
        ]:
            graph_bar.addWidget(toolbar_button(label, icon, callback, self.graph_actions))
        graph_bar.addStretch(); layout.addWidget(self.graph_actions); self.graph_actions.hide()
        layout.addWidget(self.stack, 1)
        self.note = QLabel('Seleccione las celdas y pulse Ctrl+C. Crema: estimación preliminar. En gráficos, pulse Ctrl+C o use el menú contextual; arrastre con el botón central para desplazar la imagen.'); self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.method.currentIndexChanged.connect(self.refresh)
        self.mode.currentIndexChanged.connect(self.switch)
        if entries:
            self.refresh()
        else:
            self.method.setEnabled(False); self.mode.setEnabled(False); self.table_actions.hide(); self.note.setText('No hay resultados de este tipo en la corrida.')

    def refresh(self):
        index = self.method.currentIndex()
        if index < 0:
            return
        _, table, graph = self.entries[index]
        headers, rows, shades = read_table(table)
        old_model = self.grid.model()
        self.grid.setModel(GridModel(headers, rows, parent=self, shades=shades))
        self.grid.resizeColumnsToContents()
        old_model.deleteLater()
        self.graph.set_graph(None)
        available = graph is not None and graph.is_file()
        item = self.mode.model().item(1)
        if item is not None:
            item.setEnabled(available)
        if not available:
            self.mode.setCurrentIndex(0)
        self.switch()

    def switch(self):
        is_graph=self.mode.currentIndex()==1
        self.table_actions.setVisible(not is_graph and bool(self.entries)); self.graph_actions.setVisible(is_graph and bool(self.entries))
        if is_graph and self.entries:
            path=self.entries[self.method.currentIndex()][2]
            if self.graph.path != path: self.graph.set_graph(path)
        self.stack.setCurrentIndex(self.mode.currentIndex())
        self.stack.currentWidget().setFocus()

    def save_table(self, suffix):
        if not self.entries: return
        title,source,_=self.entries[self.method.currentIndex()]
        fmt={'.csv':'CSV (*.csv)','.xlsx':'Excel (*.xlsx)','.pdf':'PDF (*.pdf)'}[suffix]
        name,_=QFileDialog.getSaveFileName(self,'Guardar tabla',save_dialog_path(source.stem+suffix),fmt)
        if not name: return
        window=self.window()
        destination=window.export_destination(Path(name).with_suffix(suffix))
        if destination is None: return
        model=self.grid.model(); headers=list(model.headers); rows=[list(r) for r in model.rows]; shades=set(model.shades)
        def task(progress):
            progress(10,'Exportando tabla…'); export_table(source,destination,title,headers,rows,shades); progress(100,'Tabla guardada'); return destination
        window.start_view_export(task)

    def save_graph(self):
        source=self.graph.path
        if not source: return
        name,kind=QFileDialog.getSaveFileName(self,'Guardar gráfico',save_dialog_path(source.name),'PNG (*.png);;PDF (*.pdf)')
        if not name: return
        suffix='.pdf' if kind.startswith('PDF') else '.png'
        destination=self.window().export_destination(Path(name).with_suffix(suffix))
        if destination is None: return
        original=source.with_suffix(suffix)
        def task(progress):
            progress(10,'Guardando gráfico…')
            if original.resolve()!=destination.resolve(): shutil.copy2(original,destination)
            progress(100,'Gráfico guardado'); return destination
        self.window().start_view_export(task)



def export_pdf(folder, destination, progress):
    logger = logging.Logger('aqu.gui.memory', level=logging.INFO)
    handler = logging.FileHandler(folder/'aqu.log', encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s'))
    logger.addHandler(handler)
    try:
        logger.info('Generando memoria desde GUI')
        source = generate(folder, progress=lambda p, msg: progress(int(p * .90), msg))
        progress(90, 'Guardando memoria PDF')
        if source.resolve() != destination.resolve():
            shutil.copy2(source, destination)
        logger.info('Memoria exportada: %s', destination)
        progress(100, 'Memoria PDF guardada')
        return destination
    except Exception:
        logger.exception('Error de exportación de memoria')
        raise
    finally:
        handler.close(); logger.removeHandler(handler)


def export_excel(folder, destination, progress):
    progress(0, 'Preparando libro de Excel')
    source = folder/'excel'/'resultados.xlsx'
    progress(50, 'Guardando libro de Excel')
    if source.resolve() != destination.resolve():
        shutil.copy2(source, destination)
    progress(100, 'Libro de Excel guardado')
    return destination


def save_dialog_path(filename):
    directory = Path(str(QSettings('Canotila', 'Aqu').value('exports/last_directory', str(Path.home()))))
    return str((directory if directory.is_dir() else Path.home()) / filename)


def remember_export(path):
    settings = QSettings('Canotila', 'Aqu')
    settings.setValue('exports/last_directory', str(Path(path).resolve().parent))
    settings.sync()


class ResultsWindow(TaskWindow):
    def __init__(self, folder, workspace, parent=None):
        super().__init__(parent)
        self.folder = folder
        self.workspace = workspace
        self.session_root = parent.session_root
        self.setWindowTitle('Aqu — Resultados'); self.resize(1200, 790)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        central = QWidget(); layout = QVBoxLayout(central); self.setCentralWidget(central)
        csv_dir, png = folder/'csv', folder/'png'
        fs = [(method_label(p.stem[3:]),p,png/f'{p.stem}.png') for p in sorted(csv_dir.glob('fs_*.csv')) if p.stem != 'fs_todos']
        fs += [(method_label(p.stem[3:])+' — SPT, esfuerzos y CSR/CRR',p,png/f'diagnostico_{p.stem[3:]}.png') for _,p,_ in fs if (png/f'diagnostico_{p.stem[3:]}.png').is_file()]
        lpi = [(method_label(p.stem.removeprefix("lpi_iwasaki_")),p,png/f'{p.stem}.png') for p in sorted(csv_dir.glob('lpi_iwasaki_*.csv'))]
        settlements = [(method_label(p.stem.removeprefix('settlement_')),p,png/f'{p.stem}.png') for p in sorted(csv_dir.glob('settlement_*.csv'))]
        comparisons = []
        for name,label,graph in [('resumen_fs','Factores de seguridad','comparacion_fs'), ('resumen_asent_parcial','Asentamientos','comparacion_asentamientos'), ('resumen_lpi','Índice de potencial de licuefacción (LPI)','lpi_iwasaki')]:
            p = csv_dir/f'{name}.csv'
            if p.is_file(): comparisons.append((label,p,png/f'{graph}.png'))
        tabs = self.tabs = QTabWidget(); tabs.addTab(ResultPage(fs),'Licuefacción'); tabs.addTab(ResultPage(settlements),'Asentamientos'); tabs.addTab(ResultPage(lpi),'LPI'); tabs.setTabToolTip(2, 'Índice de potencial de licuefacción'); tabs.addTab(ResultPage(comparisons),'Comparaciones')
        layout.addWidget(tabs)
        bar = QHBoxLayout(); bar.addStretch()
        self.export = main_action('Generar memoria de cálculo…', 'pdf', self.save_pdf, self); bar.addWidget(self.export)
        self.export_excel_button = main_action('Guardar resultados…', 'excel', self.save_excel, self); bar.addWidget(self.export_excel_button)
        layout.addLayout(bar)
        self.statusBar().showMessage('Resultados disponibles. Seleccione una tabla, gráfico o exportación.')

    def start_view_export(self, task):
        if self.thread is not None: return
        self.tabs.setEnabled(False); self.export.setEnabled(False); self.export_excel_button.setEnabled(False)
        self.start_task(task,self.view_export_done,self.view_export_failed)

    @Slot(object)
    def view_export_done(self, path):
        remember_export(path)
        self.statusBar().showMessage('Archivo guardado correctamente.')

    @Slot(str)
    def view_export_failed(self, message):
        self.statusBar().showMessage('Exportación incompleta.'); QMessageBox.critical(self,'Error de exportación',message)

    def export_destination(self, path):
        try:
            return validate_export_destination(path, self.session_root)
        except ValueError as exc:
            self.statusBar().showMessage("Seleccione un destino permanente.")
            QMessageBox.warning(self, "Destino no válido", str(exc))
            return None

    def save_pdf(self):
        self.statusBar().showMessage('En espera del destino del PDF…')
        name, _ = QFileDialog.getSaveFileName(self, 'Generar memoria de cálculo', save_dialog_path('memoria.pdf'), 'PDF (*.pdf)')
        if not name:
            self.statusBar().showMessage('Exportación de PDF cancelada.')
            return
        destination = Path(name)
        if destination.suffix.lower() != '.pdf': destination = destination.with_suffix('.pdf')
        destination = self.export_destination(destination)
        if destination is None: return
        self.export.setEnabled(False); self.export_excel_button.setEnabled(False); self.tabs.setEnabled(False)
        self.start_task(lambda progress: export_pdf(self.folder, destination, progress), self.pdf_done, self.pdf_failed)

    @Slot(object)
    def pdf_done(self, path):
        remember_export(path)
        self.statusBar().showMessage('Memoria PDF guardada. Abriendo visor…')
        if QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve()))):
            self.statusBar().showMessage('Memoria PDF guardada. Solicitud de apertura enviada.')
        else:
            self.statusBar().showMessage('PDF guardado; no se pudo abrir el visor.')
            QMessageBox.warning(self, 'Memoria guardada', f'No se pudo abrir el PDF automáticamente. Archivo guardado en:\n{path}')

    @Slot(str)
    def pdf_failed(self, message):
        self.statusBar().showMessage('No se generó el PDF.'); QMessageBox.critical(self, 'Error de memoria', message)

    def save_excel(self):
        self.statusBar().showMessage('En espera del destino del Excel…')
        name, _ = QFileDialog.getSaveFileName(self, 'Guardar resultados', save_dialog_path('resultados.xlsx'), 'Excel (*.xlsx)')
        if not name:
            self.statusBar().showMessage('Exportación de Excel cancelada.')
            return
        destination = Path(name)
        if destination.suffix.lower() != '.xlsx':
            destination = destination.with_suffix('.xlsx')
        destination = self.export_destination(destination)
        if destination is None: return
        self.export.setEnabled(False); self.export_excel_button.setEnabled(False); self.tabs.setEnabled(False)
        self.start_task(lambda progress: export_excel(self.folder, destination, progress), self.excel_done, self.excel_failed)

    @Slot(object)
    def excel_done(self, path):
        remember_export(path)
        self.statusBar().showMessage('Libro de Excel guardado. Abriendo aplicación…')
        if QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.resolve()))):
            self.statusBar().showMessage('Libro de Excel guardado. Solicitud de apertura enviada.')
        else:
            self.statusBar().showMessage('Excel guardado; no se pudo abrir automáticamente.')
            QMessageBox.warning(self, 'Excel guardado', f'No se pudo abrir el archivo automáticamente. Archivo guardado en:\n{path}')

    @Slot(str)
    def excel_failed(self, message):
        self.statusBar().showMessage('No se pudo guardar el libro de Excel.')
        QMessageBox.critical(self, 'Error de Excel', message)

    def task_finished(self):
        self.export.setEnabled(True)
        self.export_excel_button.setEnabled(True)
        self.tabs.setEnabled(True)


    def closeEvent(self, event):
        super().closeEvent(event)
        if event.isAccepted():
            self.workspace.cleanup()


class MainWindow(TaskWindow):
    def __init__(self, session_root):
        super().__init__()
        self.setWindowTitle(f'Aqu {__version__} — Análisis de licuefacción'); self.resize(1100, 720)
        self.results = []
        self.session_root = session_root
        self.pending_workspace = None
        data = example_case()
        central = QWidget(); layout = QVBoxLayout(central); self.setCentralWidget(central)
        self.tabs = QTabWidget(); self.methods = MethodsPage(); self.project = ProjectPage(data); self.params = ParametersPage(data); self.spt = SPTPage(data)
        for page,title in [(self.project,'Datos del proyecto'),(self.methods,'Métodos'),(self.params,'Parámetros'),(self.spt,'Datos SPT')]: self.tabs.addTab(page,title)
        layout.addWidget(self.tabs)
        bar = QHBoxLayout(); bar.addStretch()
        self.statusBar().showMessage('En espera de datos y selección de métodos.')
        self.calculate = main_action('Ejecutar análisis', 'play', self.analyze, self, primary=True); bar.addWidget(self.calculate); layout.addLayout(bar)

    def analyze(self):
        try:
            # Al mover el foco se confirma cualquier edición de celda pendiente.
            self.calculate.setFocus()
            data = build_input({**self.params.values(), 'project': self.project.values()}, self.spt.model.rows)
            fs, settlements = self.methods.methods()
            if not fs and not settlements: raise ValueError('Seleccione al menos un método.')
            if error := selection_error(fs, settlements): raise ValueError(error)
        except ValueError as exc:
            QMessageBox.warning(self, 'Revisar entradas', str(exc)); return
        if self.thread is not None: return
        try:
            self.pending_workspace = TemporaryDirectory(prefix='corrida-', dir=self.session_root, ignore_cleanup_errors=True)
        except OSError as exc:
            QMessageBox.critical(self, 'Error de almacenamiento temporal', str(exc)); return
        root = Path(self.pending_workspace.name)
        self.tabs.setEnabled(False); self.calculate.setEnabled(False)
        self.start_task(lambda progress: run(data, fs, settlements, root, generate_memory=False, progress=progress), self.analysis_done, self.analysis_failed)

    @Slot(object)
    def analysis_done(self, folder):
        self.statusBar().showMessage('Análisis completado. En espera de una nueva corrida.')
        workspace, self.pending_workspace = self.pending_workspace, None
        try:
            window = ResultsWindow(folder, workspace, self)
        except Exception as exc:
            workspace.cleanup()
            self.analysis_failed(f"{type(exc).__name__}: {exc}")
            return
        self.results.append(window)
        window.destroyed.connect(lambda *_: self.results.remove(window) if window in self.results else None)
        show_centered(window, self.screen(), 1200, 790)

    @Slot(str)
    def analysis_failed(self, message):
        details = ''
        if self.pending_workspace is not None:
            # El registro sigue disponible como detalle del error, incluso después de limpiar.
            for log in Path(self.pending_workspace.name).glob('resultados_*/aqu.log'):
                try:
                    details = log.read_text(encoding='utf-8', errors='replace')
                except OSError:
                    pass
            self.pending_workspace.cleanup()
            self.pending_workspace = None
        self.statusBar().showMessage('Análisis incompleto. Revise el mensaje de error.')
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Critical)
        dialog.setWindowTitle('Error de análisis')
        dialog.setText(message)
        if details:
            dialog.setDetailedText(details)
        dialog.exec()

    def task_finished(self):
        self.tabs.setEnabled(True); self.calculate.setEnabled(True)

    def closeEvent(self,event):
        if self.thread is not None or any(window.thread is not None for window in self.results):
            QMessageBox.information(self, 'Proceso activo', 'Hay una operación en curso.'); event.ignore(); return
        for window in list(self.results):
            window.close()
        super().closeEvent(event)


def show_centered(window, screen, width, height):
    screen=screen or QApplication.primaryScreen()
    if screen:
        available=screen.availableGeometry()
        window.resize(min(width,int(available.width()*.92)),min(height,int(available.height()*.90)))
        window.move(available.center()-window.rect().center())
    window.show()


def configure_application(app):
    app.setApplicationName('Aqu')
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / 'assets' / 'aqu.ico')))


def launch():
    if sys.platform == 'win32':
        # Identidad estable para la barra de tareas, incluso al ejecutar con uv.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Canotila.Aqu')
    app = QApplication(sys.argv)
    configure_application(app)
    with TemporaryDirectory(prefix="Aqu-", ignore_cleanup_errors=True) as directory:
        window = MainWindow(Path(directory))
        show_centered(window, QApplication.screenAt(QCursor.pos()), 1100, 800)
        code = app.exec()
    sys.exit(code)

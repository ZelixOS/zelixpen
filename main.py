import sys
import math
from dataclasses import dataclass, field
from language_support import LanguagePreference, LANGUAGE_NAMES, apply_qt_language
from PyQt6.QtCore import Qt, QPoint, QRect, QSize, QSizeF, QMarginsF, QSaveFile, QIODevice
from PyQt6.QtGui import QIcon, QPixmap, QPageSize, QPdfWriter, QPainter, QPen, QColor, QPolygon, QGuiApplication, QImage, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QHBoxLayout, QVBoxLayout, QLayout, QInputDialog,
    QColorDialog, QSlider, QLabel, QFrame, QFileDialog, QMessageBox, QComboBox
)
from theme_support import SystemTheme

TRANSLATIONS = {'en': {'pointer': 'Pointer',
        'pen': 'Pen',
        'line': 'Line',
        'arrow': 'Arrow',
        'rect': 'Rectangle',
        'circle': 'Circle',
        'eraser': 'Eraser',
        'pointer_tip': 'Use applications underneath; select a drawing tool to resume.',
        'color': 'Choose color',
        'width': 'Width:',
        'undo': 'Undo (Ctrl+Z)',
        'redo': 'Redo (Ctrl+Shift+Z)',
        'save_tip': 'Save the drawing as a transparent PNG',
        'clear': 'Clear screen',
        'close': 'Exit (Esc)',
        'clear_confirm': 'Clear all drawings?',
        'save': 'Save drawing',
        'save_error_title': 'Save error',
        'save_error': 'The drawing could not be saved.',
        'language_error': 'Could not save the language preference.',
        'language': 'Language'},
 'tr': {'pointer': 'İmleç',
        'pen': 'Kalem',
        'line': 'Çizgi',
        'arrow': 'Ok',
        'rect': 'Kutu',
        'circle': 'Daire',
        'eraser': 'Silgi',
        'pointer_tip': 'Alttaki uygulamaları kullan; çizime dönmek için bir araç seç.',
        'color': 'Renk seç',
        'width': 'Kalınlık:',
        'undo': 'Geri al (Ctrl+Z)',
        'redo': 'Yinele (Ctrl+Shift+Z)',
        'save_tip': 'Çizimi şeffaf PNG olarak kaydet',
        'clear': 'Ekranı temizle',
        'close': 'Çıkış (Esc)',
        'clear_confirm': 'Tüm çizimler temizlensin mi?',
        'save': 'Çizimi kaydet',
        'save_error_title': 'Kaydetme hatası',
        'save_error': 'Çizim kaydedilemedi.',
        'language_error': 'Dil tercihi kaydedilemedi.',
        'language': 'Dil'},
 'es': {'pointer': 'Puntero',
        'pen': 'Lápiz',
        'line': 'Línea',
        'arrow': 'Flecha',
        'rect': 'Rectángulo',
        'circle': 'Círculo',
        'eraser': 'Borrador',
        'pointer_tip': 'Usa las aplicaciones debajo; elige una herramienta para volver a dibujar.',
        'color': 'Elegir color',
        'width': 'Grosor:',
        'undo': 'Deshacer (Ctrl+Z)',
        'redo': 'Rehacer (Ctrl+Mayús+Z)',
        'save_tip': 'Guardar el dibujo como PNG transparente',
        'clear': 'Limpiar pantalla',
        'close': 'Salir (Esc)',
        'clear_confirm': '¿Borrar todos los dibujos?',
        'save': 'Guardar dibujo',
        'save_error_title': 'Error al guardar',
        'save_error': 'No se pudo guardar el dibujo.',
        'language_error': 'No se pudo guardar la preferencia de idioma.',
        'language': 'Idioma'}}

# Keys are shared so switching languages never changes the selected tool or page.
for key, labels in {
    'marker': ('Highlighter', 'Fosforlu', 'Resaltador'),
    'triangle': ('Triangle', 'Üçgen', 'Triángulo'),
    'text': ('Text', 'Metin', 'Texto'),
    'laser': ('Laser', 'Lazer', 'Láser'),
    'board': ('Background', 'Zemin', 'Fondo'),
    'transparent': ('Desktop', 'Masaüstü', 'Escritorio'),
    'white': ('Whiteboard', 'Beyaz tahta', 'Pizarra blanca'),
    'dark': ('Chalkboard', 'Kara tahta', 'Pizarra negra'),
    'grid': ('Squared', 'Kareli', 'Cuadrícula'),
    'ruled': ('Ruled', 'Çizgili', 'Rayado'),
    'dots': ('Dotted', 'Noktalı', 'Punteado'),
    'axes': ('Coordinates', 'Koordinat', 'Coordenadas'),
    'staff': ('Music staff', 'Porte', 'Pentagrama'),
    'image': ('Image…', 'Görsel…', 'Imagen…'),
    'image_error': ('Cannot open image.', 'Görsel açılamadı.', 'No se puede abrir la imagen.'),
    'previous': ('Previous page', 'Önceki sayfa', 'Página anterior'),
    'next': ('Next page', 'Sonraki sayfa', 'Página siguiente'),
    'new': ('New page', 'Yeni sayfa', 'Página nueva'),
    'pdf': ('Save all pages as PDF', 'Tüm sayfaları PDF olarak kaydet', 'Guardar todas las páginas en PDF'),
    'save_tip': ('Save page as PNG', 'Sayfayı PNG olarak kaydet', 'Guardar página en PNG'),
    'clear_confirm': ('Clear this page?', 'Bu sayfanın çizimleri silinsin mi?', '¿Borrar esta página?'),
    'collapse': ('Compact toolbar', 'Araç çubuğunu küçült', 'Barra compacta'),
    'expand': ('Expand toolbar', 'Araç çubuğunu aç', 'Ampliar barra'),
}.items():
    for language, label in zip(('en', 'tr', 'es'), labels):
        TRANSLATIONS[language][key] = label


@dataclass
class Page:
    background: str = 'transparent'
    image: QImage = field(default_factory=QImage)
    shapes: list = field(default_factory=list)
    redo: list = field(default_factory=list)


class FloatingToolbar(QFrame):
    """One movable window remains interactive in pointer mode."""
    tools = {'pointer': '↖', 'pen': '✎', 'marker': '▰', 'eraser': '⌫',
             'line': '╱', 'arrow': '→', 'rect': '□', 'circle': '○',
             'triangle': '△', 'text': 'T', 'laser': '◎'}

    def __init__(self, canvas):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint)
        self.canvas = canvas
        self.drag_position = QPoint()
        self.compact = False
        self.setStyleSheet("""
            FloatingToolbar { background:#15171d; border:1px solid #414652; border-radius:12px }
            QPushButton, QComboBox { background:#252932; color:#f4f5fa; border:1px solid #383d48;
                padding:4px 6px; border-radius:7px; font-size:15px; min-height:32px }
            QPushButton:hover { background:#394051; border-color:#828fa7 }
            QPushButton:checked { background:#2064c5; color:white; border-color:#73aafa }
            QPushButton:disabled { color:#737986 }
            QLabel { color:#dddfe9; font-size:14px }
            QSlider::groove:horizontal { background:#596174; height:5px; border-radius:2px }
            QSlider::handle:horizontal { background:#b0d0ff; width:21px; margin:-9px 0; border-radius:10px }
        """)
        root = QVBoxLayout(self)
        root.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
        root.setContentsMargins(9, 9, 9, 9)
        root.setSpacing(6)
        self.rows = []
        for _ in range(3):
            row = QHBoxLayout()
            row.setSpacing(5)
            root.addLayout(row)
            self.rows.append(row)
        primary, colors, pages = self.rows
        primary.addWidget(QLabel('  ⠿  '))
        self.actions = {}

        def button(row, key, symbol, slot):
            btn = QPushButton(symbol)
            btn.setMinimumWidth(42)
            btn.clicked.connect(slot)
            row.addWidget(btn)
            setattr(self, 'btn_' + key, btn)
            self.actions[key] = btn
            return btn

        for key, symbol in self.tools.items():
            btn = button(primary, key, symbol, lambda _, k=key: self.set_mode(k))
            btn.setCheckable(True)
        self.btn_pen.setChecked(True)
        button(primary, 'collapse', '−', self.toggle_compact)
        button(primary, 'close', '×', canvas.close_application)
        self.swatches = []
        for value in ('#ef4444', '#ffb020', '#ffe13c', '#23b77c', '#3182f6', '#984de8', '#171923', '#ffffff'):
            btn = QPushButton()
            btn.setFixedWidth(42)
            btn.setAccessibleName(value)
            btn.setIcon(self.swatch(value))
            btn.setIconSize(QSize(26, 26))
            btn.clicked.connect(lambda _, v=value: self.set_color(QColor(v)))
            colors.addWidget(btn)
            self.swatches.append(btn)
        button(colors, 'color', '◈', self.choose_color)
        self.width_label = QLabel()
        colors.addWidget(self.width_label)
        self.slider_width = QSlider(Qt.Orientation.Horizontal)
        self.slider_width.setRange(2, 30)
        self.slider_width.setValue(canvas.pen_width)
        self.slider_width.setMinimumWidth(95)
        self.slider_width.valueChanged.connect(self.change_width)
        colors.addWidget(self.slider_width)
        button(colors, 'undo', '↶', canvas.undo)
        button(colors, 'redo', '↷', canvas.redo)
        self.background = QComboBox()
        for key in ('transparent', 'white', 'dark', 'grid', 'ruled', 'dots', 'axes', 'staff', 'image'):
            self.background.addItem('', key)
        self.background.activated.connect(self.select_background)
        pages.addWidget(self.background)
        button(pages, 'previous', '‹', lambda: canvas.goto(canvas.index - 1))
        self.counter = QLabel()
        pages.addWidget(self.counter)
        button(pages, 'next', '›', lambda: canvas.goto(canvas.index + 1))
        button(pages, 'new', '+', canvas.new_page)
        pages.addStretch()
        button(pages, 'save', 'PNG', canvas.save_canvas)
        button(pages, 'pdf', 'PDF', canvas.save_pdf)
        button(pages, 'clear', '⌧', canvas.clear_canvas)
        self.language_combo = QComboBox()
        for code, name in LANGUAGE_NAMES.items():
            self.language_combo.addItem(code.upper(), code)
            self.language_combo.setItemData(self.language_combo.count()-1, name, Qt.ItemDataRole.ToolTipRole)
        self.language_combo.activated.connect(lambda i: canvas.set_language(self.language_combo.itemData(i)))
        pages.addWidget(self.language_combo)
        self.system_theme = SystemTheme(self)
        self.retranslate_ui()

    @staticmethod
    def swatch(value):
        icon = QPixmap(26, 26)
        icon.fill(Qt.GlobalColor.transparent)
        painter = QPainter(icon)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor('#8991a3'))
        painter.setBrush(QColor(value))
        painter.drawEllipse(1, 1, 24, 24)
        painter.end()
        return QIcon(icon)

    def retranslate_ui(self):
        t = self.canvas.t
        for key, btn in self.actions.items():
            tip = {'pointer': 'pointer_tip', 'save': 'save_tip'}.get(key, key)
            btn.setAccessibleName(t(key))
            btn.setToolTip(t(tip))
        self.language_combo.setCurrentIndex(self.language_combo.findData(self.canvas.language_preference.language))
        self.language_combo.setAccessibleName(t('language'))
        self.background.setAccessibleName(t('board'))
        self.slider_width.setAccessibleName(t('width'))
        for i in range(self.background.count()):
            self.background.setItemText(i, t(self.background.itemData(i)))
        self.change_width(self.canvas.pen_width)
        self.refresh()

    def refresh(self):
        c = self.canvas
        active = 'pointer' if c.pointer_mode else c.current_mode
        for name, symbol in self.tools.items():
            btn = self.actions[name]
            btn.setChecked(name == active)
            btn.setText(symbol + (' ' + c.t(name) if name in ('pen', active) else ''))
        self.btn_color.setIcon(self.swatch(c.current_color))
        self.counter.setText(f'{c.index + 1} / {len(c.pages)}')
        self.btn_previous.setEnabled(c.index > 0)
        self.btn_next.setEnabled(c.index + 1 < len(c.pages))
        self.background.setCurrentIndex(self.background.findData(c.page.background))
        self.btn_undo.setEnabled(bool(c.shapes))
        self.btn_redo.setEnabled(bool(c.redo_stack))
        self.btn_collapse.setToolTip(c.t('expand' if self.compact else 'collapse'))
        if c.tracked_screen:
            self.layout().activate()
            c.fit_screen(c.tracked_screen.geometry())

    def toggle_compact(self):
        self.compact = not self.compact
        for row in self.rows[1:]:
            for i in range(row.count()):
                widget = row.itemAt(i).widget()
                if widget:
                    widget.setVisible(not self.compact)
        self.btn_collapse.setText('+' if self.compact else '−')
        self.refresh()
        self.layout().activate()
        if self.canvas.tracked_screen:
            self.canvas.fit_screen(self.canvas.tracked_screen.geometry())

    def set_mode(self, mode):
        self.canvas.cancel_stroke()
        if mode != 'pointer':
            self.canvas.current_mode = mode
        self.canvas.set_pointer_mode(mode == 'pointer')
        self.refresh()

    def set_color(self, color):
        if color.isValid():
            self.canvas.current_color = color
            self.refresh()

    def choose_color(self):
        self.set_color(QColorDialog.getColor(self.canvas.current_color, self, self.canvas.t('color')))

    def change_width(self, val):
        self.canvas.pen_width = val
        self.width_label.setText(f'{val} px')

    def select_background(self, index):
        kind = self.background.itemData(index)
        if kind == 'image':
            path, _ = QFileDialog.getOpenFileName(self, self.canvas.t('image'), '', 'PNG / JPEG / WebP (*.png *.jpg *.jpeg *.webp)')
            if not path or not self.canvas.set_background(kind, QImage(path)):
                self.refresh()
                if path:
                    QMessageBox.warning(self, self.canvas.t('board'), self.canvas.t('image_error'))
        else:
            self.canvas.set_background(kind)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.windowHandle().startSystemMove():
                event.accept()
                return
            self.drag_position = event.globalPosition().toPoint() - self.mapToGlobal(QPoint(0, 0))
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            position = event.globalPosition().toPoint() - self.drag_position
            self.move(self.parentWidget().mapFromGlobal(position) if self.parentWidget() else position)
            event.accept()


class Canvas(QWidget):
    """KDE Plasma Wayland Uyumlu Tam Ekran Katmanı"""
    def __init__(self):
        super().__init__()
        self.language_preference = LanguagePreference('pen')
        apply_qt_language(self.language_preference.language)

        # Plasma Wayland için kritik pencere bayrakları
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.WindowDoesNotAcceptFocus |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)

        # Tüm bağlı ekran alanını otomatik kapla
        screen_geometry = QGuiApplication.primaryScreen().geometry()
        self.setGeometry(screen_geometry)

        # Çizim değişkenleri
        self.drawing = False
        self.start_point = QPoint()
        self.current_point = QPoint()
        
        self.pages = [Page()]
        self.index = 0
        self.ink = None
        self.pointer_mode = False
        self.current_mode = "pen"
        self.current_color = QColor(235, 77, 75)
        self.pen_width = 4
        self.current_freehand_points = []

        self.tracked_screen = None
        self.toolbar = FloatingToolbar(self)
        self.pointer_toolbar = self.toolbar
        self.toolbar.adjustSize()
        self.toolbar.move(screen_geometry.topLeft() + QPoint(40, 40))
        for sequence, action in (("Ctrl+Z", self.undo), ("Ctrl+Shift+Z", self.redo), ("Ctrl+N", self.new_page), ("Ctrl+S", self.save_canvas), ("Esc", self.close_application)):
            shortcut = QShortcut(QKeySequence(sequence), self.toolbar)
            shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
            shortcut.activated.connect(action)
        QGuiApplication.instance().primaryScreenChanged.connect(self.track_screen)
        self.track_screen(QGuiApplication.primaryScreen())
        self.show()
        self.toolbar.winId()
        self.toolbar.windowHandle().setTransientParent(self.windowHandle())
        self.toolbar.show()

    def track_screen(self, screen):
        if self.tracked_screen is not None:
            self.tracked_screen.geometryChanged.disconnect(self.fit_screen)
        self.tracked_screen = screen
        if screen is not None:
            screen.geometryChanged.connect(self.fit_screen)
            self.fit_screen(screen.geometry())

    def fit_screen(self, geometry):
        self.setGeometry(geometry)
        x = max(geometry.x(), min(self.toolbar.x(), geometry.right() - self.toolbar.width() + 1))
        y = max(geometry.y(), min(self.toolbar.y(), geometry.bottom() - self.toolbar.height() + 1))
        self.toolbar.move(x, y)

    def t(self, key):
        return TRANSLATIONS[self.language_preference.language].get(key, TRANSLATIONS['en'].get(key, key))

    def set_language(self, code):
        saved = self.language_preference.set_language(code)
        apply_qt_language(code)
        self.toolbar.retranslate_ui()
        self.toolbar.adjustSize()
        if not saved:
            QMessageBox.warning(self.toolbar, self.t("language"), self.t("language_error"))

    def set_pointer_mode(self, enabled):
        if self.pointer_mode == enabled:
            return
        self.pointer_mode = enabled
        self.drawing = False
        self.current_freehand_points = []
        self.windowHandle().setFlag(Qt.WindowType.WindowTransparentForInput, enabled)
        self.toolbar.raise_()
        self.update()

    def close_application(self):
        self.toolbar.close()
        self.close()
        QApplication.instance().quit()

    @property
    def page(self):
        return self.pages[self.index]

    @property
    def shapes(self):
        return self.page.shapes

    @shapes.setter
    def shapes(self, value):
        self.page.shapes = value
        self.ink = None

    @property
    def redo_stack(self):
        return self.page.redo

    @redo_stack.setter
    def redo_stack(self, value):
        self.page.redo = value

    def cancel_stroke(self):
        self.drawing = False
        self.current_freehand_points = []
        self.update()

    def goto(self, index):
        if 0 <= index < len(self.pages):
            self.cancel_stroke()
            self.index = index
            self.ink = None
            self.toolbar.refresh()

    def new_page(self):
        background = self.page.background
        self.pages.append(Page('white' if background == 'image' else background))
        self.goto(len(self.pages) - 1)

    def set_background(self, kind, image=None):
        if kind == 'image' and (image is None or image.isNull()):
            return False
        if self.pointer_mode and kind != 'transparent':
            self.toolbar.set_mode(self.current_mode)
        self.page.background = kind
        self.page.image = image if kind == 'image' else QImage()
        self.toolbar.refresh()
        self.update()
        return True

    def stroke(self):
        return dict(type=self.current_mode, color=QColor(self.current_color),
                    width=self.pen_width, start=self.start_point, end=self.current_point,
                    points=self.current_freehand_points)

    def commit(self, shape):
        self.shapes.append(shape)
        self.redo_stack.clear()
        if self.ink is not None:
            self.add_ink(self.ink, shape)
        self.toolbar.refresh()
        self.update()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self.pointer_mode:
            return
        self.start_point = self.current_point = event.position().toPoint()
        if self.current_mode == 'text':
            value, ok = QInputDialog.getMultiLineText(self.toolbar, self.t('text'), self.t('text'))
            if ok and value.strip():
                self.commit(dict(self.stroke(), text=value))
            return
        self.drawing = True
        if self.current_mode in ('pen', 'marker', 'eraser'):
            self.current_freehand_points = [self.start_point]
        self.update()

    def mouseMoveEvent(self, event):
        if self.drawing and event.buttons() & Qt.MouseButton.LeftButton:
            self.current_point = event.position().toPoint()
            if self.current_freehand_points and self.current_point != self.current_freehand_points[-1]:
                self.current_freehand_points.append(self.current_point)
            self.update()

    def mouseReleaseEvent(self, event):
        if self.drawing and event.button() == Qt.MouseButton.LeftButton:
            self.current_point = event.position().toPoint()
            if self.current_freehand_points and self.current_point != self.current_freehand_points[-1]:
                self.current_freehand_points.append(self.current_point)
            if self.current_mode != 'laser':
                self.commit(self.stroke())
            self.cancel_stroke()

    def draw_background(self, painter, page):
        kind = page.background
        if kind == 'transparent':
            return
        painter.fillRect(self.rect(), QColor('#173832' if kind == 'dark' else '#ffffff'))
        if kind == 'image':
            size = page.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
            target = QRect(QPoint(), size)
            target.moveCenter(self.rect().center())
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(target, page.image)
        if kind == 'staff':
            painter.setPen(QPen(QColor('#58657b'), 1))
            for top in range(44, self.height() - 64, 144):
                for i in range(5):
                    painter.drawLine(24, top + i * 16, self.width() - 24, top + i * 16)
        if kind == 'axes':
            cx, cy = self.width() // 2, self.height() // 2
            for x in range(cx % 32, self.width(), 32):
                painter.setPen(QColor('#c4d3e8'))
                painter.drawLine(x, 0, x, self.height())
                painter.setPen(QColor('#364765'))
                painter.drawLine(x, cy - 5, x, cy + 5)
            for y in range(cy % 32, self.height(), 32):
                painter.setPen(QColor('#c4d3e8'))
                painter.drawLine(0, y, self.width(), y)
                painter.setPen(QColor('#364765'))
                painter.drawLine(cx - 5, y, cx + 5, y)
            painter.setPen(QPen(QColor('#364765'), 2))
            self.draw_arrow(painter, QPoint(0, cy), QPoint(self.width()-8, cy), 2)
            self.draw_arrow(painter, QPoint(cx, self.height()), QPoint(cx, 8), 2)
        if kind in ('grid', 'ruled', 'dots'):
            painter.setPen(QPen(QColor('#b5cbe5'), 1 if kind != 'dots' else 3))
            step = 44 if kind == 'ruled' else 32
            for y in range(step, self.height(), step):
                if kind == 'dots':
                    painter.drawPoints(QPolygon([QPoint(x, y) for x in range(step, self.width(), step)]))
                else:
                    painter.drawLine(0, y, self.width(), y)
            if kind == 'grid':
                for x in range(step, self.width(), step):
                    painter.drawLine(x, 0, x, self.height())

    def add_ink(self, image, shape):
        if shape['type'] == 'clear':
            image.fill(Qt.GlobalColor.transparent)
            return
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw_shape(painter, shape)
        painter.end()

    def render_ink(self, page):
        ink = QImage(self.size(), QImage.Format.Format_ARGB32_Premultiplied)
        ink.fill(Qt.GlobalColor.transparent)
        for shape in page.shapes:
            self.add_ink(ink, shape)
        return ink

    def paint_page(self, painter, page, preview=False):
        # Keep erasing confined to the ink layer, including during a drag.
        if page is self.page:
            if self.ink is None or self.ink.size() != self.size():
                self.ink = self.render_ink(page)
            ink = self.ink
        else:
            ink = self.render_ink(page)
        self.draw_background(painter, page)
        if preview and self.drawing and self.current_mode == 'eraser':
            ink = QImage(ink)
            self.add_ink(ink, self.stroke())
        painter.drawImage(0, 0, ink)
        if preview and self.drawing and self.current_mode != 'eraser':
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            self.draw_shape(painter, self.stroke())

    def render_page(self, page):
        result = QImage(self.size(), QImage.Format.Format_ARGB32_Premultiplied)
        result.fill(Qt.GlobalColor.transparent)
        painter = QPainter(result)
        self.paint_page(painter, page)
        painter.end()
        return result

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.fillRect(event.rect(), Qt.GlobalColor.transparent)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        if not self.pointer_mode or self.page.background == 'transparent':
            self.paint_page(painter, self.page, preview=True)
        painter.end()

    def draw_shape(self, painter, shape):
        stype = shape["type"]
        width = shape["width"]
        color = QColor(shape["color"])
        if stype == 'marker':
            color.setAlpha(92)
            width = max(14, 4 * width)

        if stype == "eraser":
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            pen = QPen(QColor(0, 0, 0, 255), width * 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        else:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            pen = QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        start = shape["start"]
        end = shape["end"]

        if stype in ('pen', 'marker', 'eraser'):
            pts = shape['points']
            if len(pts) == 1:
                painter.drawPoint(pts[0])
            else:
                painter.drawPolyline(QPolygon(pts))
        elif stype == 'triangle':
            painter.drawPolygon(QPolygon([QPoint((start.x()+end.x())//2, start.y()),
                                          QPoint(start.x(), end.y()), end]))
        elif stype == 'text':
            font = painter.font()
            font.setPixelSize(max(20, width * 5))
            painter.setFont(font)
            painter.drawText(QRect(start, self.rect().bottomRight()),
                             Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap, shape['text'])
        elif stype == 'laser':
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 24, 46, 76))
            painter.drawEllipse(end, 23, 23)
            painter.setBrush(QColor('#ff1832'))
            painter.drawEllipse(end, 9, 9)
        elif stype == "line":
            painter.drawLine(start, end)
        elif stype == "rect":
            rect = QRect(start, end).normalized()
            painter.drawRect(rect)
        elif stype == "circle":
            rect = QRect(start, end).normalized()
            painter.drawEllipse(rect)
        elif stype == "arrow":
            self.draw_arrow(painter, start, end, width)

    def draw_arrow(self, painter, start, end, width):
        painter.drawLine(start, end)
        delta = end - start
        if math.hypot(delta.x(), delta.y()) < 5:
            return
        
        angle = math.atan2(-delta.y(), delta.x())
        arrow_size = 15 + width
        
        p1 = end - QPoint(int(math.cos(angle + math.pi / 6) * arrow_size),
                          int(-math.sin(angle + math.pi / 6) * arrow_size))
        p2 = end - QPoint(int(math.cos(angle - math.pi / 6) * arrow_size),
                          int(-math.sin(angle - math.pi / 6) * arrow_size))

        arrow_head = QPolygon([end, p1, p2])
        painter.setBrush(painter.pen().color())
        painter.drawPolygon(arrow_head)

    def undo(self):
        if self.shapes:
            self.redo_stack.append(self.shapes.pop())
            self.ink = None
            self.toolbar.refresh()
            self.update()

    def redo(self):
        if self.redo_stack:
            self.shapes.append(self.redo_stack.pop())
            self.ink = None
            self.toolbar.refresh()
            self.update()

    def clear_canvas(self):
        if not self.shapes or self.shapes[-1]['type'] == 'clear':
            return
        answer = QMessageBox.question(self.toolbar, self.t("clear"), self.t("clear_confirm"))
        if answer == QMessageBox.StandardButton.Yes:
            self.commit({'type': 'clear'})

    def save_canvas(self):
        path, _ = QFileDialog.getSaveFileName(self.toolbar, self.t("save"), "zelixpen.png", "PNG (*.png)")
        if path:
            if not path.lower().endswith('.png'):
                path += '.png'
            if not self.render_page(self.page).save(path, 'PNG'):
                QMessageBox.warning(self.toolbar, self.t('save_error_title'), self.t('save_error'))

    def export_pdf(self, path):
        output = QSaveFile(path)
        if not output.open(QIODevice.OpenModeFlag.WriteOnly):
            return False
        writer = QPdfWriter(output)
        writer.setResolution(96)
        writer.setPageSize(QPageSize(QSizeF(self.width() * 25.4 / 96, self.height() * 25.4 / 96),
                                     QPageSize.Unit.Millimeter))
        writer.setPageMargins(QMarginsF())
        painter = QPainter(writer)
        if not painter.isActive():
            output.cancelWriting()
            return False
        for i, page in enumerate(self.pages):
            if i and not writer.newPage():
                painter.end()
                output.cancelWriting()
                return False
            painter.drawImage(QRect(0, 0, writer.width(), writer.height()), self.render_page(page))
        painter.end()
        del writer
        return output.commit()

    def save_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self.toolbar, self.t('pdf'), 'zelixpen.pdf', 'PDF (*.pdf)')
        if path:
            if not path.lower().endswith('.pdf'):
                path += '.pdf'
            if not self.export_pdf(path):
                QMessageBox.warning(self.toolbar, self.t('save_error_title'), self.t('save_error'))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setDesktopFileName("zelixpen")
    canvas = Canvas()
    sys.exit(app.exec())

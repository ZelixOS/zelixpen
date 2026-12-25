import sys
import math
from dataclasses import dataclass, field
from language_support import LanguagePreference, LANGUAGE_NAMES, apply_qt_language
from PyQt6.QtCore import Qt, QPoint, QRect, QSize, QSizeF, QMarginsF, QSaveFile, QIODevice
from PyQt6.QtGui import QIcon, QPixmap, QPageSize, QPdfWriter, QPainter, QPen, QColor, QPolygon, QGuiApplication, QImage, QKeySequence, QShortcut
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QHBoxLayout, QVBoxLayout, QLayout, QSizePolicy, QInputDialog,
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


class ToolbarCombo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(self.palette().buttonText().color(), 2))
        x, y = self.width() - 14, self.height() // 2
        painter.drawPolyline(QPolygon([QPoint(x-4, y-2), QPoint(x, y+2), QPoint(x+4, y-2)]))
        painter.end()


class FloatingToolbar(QFrame):
    """One movable window remains interactive in pointer mode."""
    # Each path uses the same 24-unit grid, independent of the desktop font.
    icons = {
        'pointer': 'M4 3L20 13L13 14L10 21Z',
        'pen': 'M4 16L16 4Q18 2 20 4T20 8L8 20L3 21Z M14 6L18 10 M4 16L8 20',
        'marker': 'M7 12L16 3L21 8L12 17Z M8 13L4 17L7 20L11 16 M3 21H18',
        'eraser': 'M3 14L13 4Q14 3 15 4L21 10L11 20H8Z M7 10L15 17 M10 20H21',
        'line': 'M5 19L19 5 M4 19H6 M18 5H20',
        'arrow': 'M4 20L20 4M9 4H20V15',
        'rect': 'M3 5H21V19H3Z',
        'circle': 'M21 12A9 9 0 1 0 3 12A9 9 0 1 0 21 12',
        'triangle': 'M12 3L22 20H2Z',
        'text': 'M4 8V4H20V8 M12 4V20 M8 20H16',
        'laser': 'M15 12A3 3 0 1 0 9 12A3 3 0 1 0 15 12 M12 2V5 M12 19V22 M2 12H5 M19 12H22 M5 5L7 7 M17 17L19 19 M5 19L7 17 M17 7L19 5',
        'undo': 'M9 4L3 10L9 16 M4 10H15Q21 10 21 16V19',
        'redo': 'M15 4L21 10L15 16 M20 10H9Q3 10 3 16V19',
        'clear': 'M3 6H21 M9 6V3H15V6 M6 6L7 21H17L18 6 M10 10V17 M14 10V17',
        'close': 'M6 6L18 18 M6 18L18 6',
        'collapse': 'M5 12H19', 'expand': 'M5 12H19 M12 5V19',
        'previous': 'M15 5L8 12L15 19', 'next': 'M9 5L16 12L9 19',
    }
    tools = ('pointer', 'pen', 'marker', 'eraser', 'line', 'arrow',
             'rect', 'circle', 'triangle', 'text', 'laser')

    def __init__(self, canvas):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint)
        self.canvas = canvas
        self.drag_position = QPoint()
        self.compact = False
        self.actions = {}
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet("""
            QFrame#rail { background:#171b24; border:1px solid #394152; border-radius:16px }
            QPushButton, QComboBox { color:#edf1fc; background:transparent;
                border:1px solid transparent; border-radius:9px; font-size:14px; font-weight:550 }
            QPushButton:hover { background:#313b4d }
            QPushButton:checked, QPushButton:pressed { background:#215fce; color:white }
            QPushButton:disabled { color:#777f91 }
            QComboBox, QPushButton[export="true"] { background:#252c3b; padding-left:4px }
            QComboBox::drop-down { border:none; width:22px }
            QComboBox QAbstractItemView { padding:5px; font-size:15px }
            QComboBox QAbstractItemView::item { min-height:36px }
            QLabel { color:#cbd4ea; font-size:13px }
            QFrame#divider { background:#3c4351 }
            QSlider::groove:horizontal { background:#596174; height:5px; border-radius:2px }
            QSlider::sub-page:horizontal { background:#4989fe; border-radius:2px }
            QSlider::handle:horizontal { background:#89b4ff; width:18px; margin:-7px 0; border-radius:9px }
        """)
        outer = QVBoxLayout(self)
        outer.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
        outer.setContentsMargins(0, 0, 0, 0)
        rail = QFrame()
        rail.setObjectName('rail')
        rail.setFixedWidth(148)
        outer.addWidget(rail)
        root = QVBoxLayout(rail)
        self.rail_layout = root
        root.setContentsMargins(9, 6, 9, 9)
        root.setSpacing(3)

        def row(parent):
            layout = QHBoxLayout()
            layout.setSpacing(2)
            parent.addLayout(layout)
            return layout

        def divider(parent):
            rule = QFrame()
            rule.setObjectName('divider')
            rule.setFixedHeight(1)
            parent.addWidget(rule)

        def button(layout, key, slot, label=''):
            btn = QPushButton(label)
            btn.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            btn.setIconSize(QSize(23, 23))
            btn.clicked.connect(slot)
            layout.addWidget(btn, 1)
            setattr(self, 'btn_' + key, btn)
            self.actions[key] = btn
            return btn

        header = row(root)
        handle = QLabel('⠿')
        handle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        handle.setStyleSheet('font-size:22px; color:#969fb5')
        handle.setCursor(Qt.CursorShape.SizeAllCursor)
        header.addWidget(handle, 1)
        button(header, 'collapse', self.toggle_compact)
        button(header, 'close', canvas.close_application)
        divider(root)

        for group in (('pointer',), ('pen',), ('marker', 'eraser'), ('line', 'arrow'),
                      ('rect', 'circle'), ('triangle', 'text'), ('laser', 'color')):
            line = row(root)
            for key in group:
                if key == 'color':
                    button(line, key, self.choose_color)
                else:
                    btn = button(line, key, lambda _, k=key: self.set_mode(k))
                    btn.setCheckable(True)
        history = row(root)
        button(history, 'undo', canvas.undo)
        button(history, 'redo', canvas.redo)
        button(history, 'clear', canvas.clear_canvas)

        self.extra = QWidget()
        root.addWidget(self.extra)
        lower = QVBoxLayout(self.extra)
        lower.setContentsMargins(0, 0, 0, 0)
        lower.setSpacing(3)
        divider(lower)
        self.swatches = []
        for i, value in enumerate(('#ef4444', '#ff9924', '#ffe13c', '#23b77c',
                                   '#3182f6', '#984de8', '#171923', '#ffffff')):
            if i % 4 == 0:
                colors = row(lower)
            btn = QPushButton()
            btn.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            btn.setAccessibleName(value)
            btn.setIcon(self.swatch(value))
            btn.setIconSize(QSize(24, 24))
            btn.clicked.connect(lambda _, v=value: self.set_color(QColor(v)))
            colors.addWidget(btn, 1)
            self.swatches.append(btn)
        width = row(lower)
        self.slider_width = QSlider(Qt.Orientation.Horizontal)
        self.slider_width.setRange(2, 30)
        self.slider_width.setValue(canvas.pen_width)
        self.slider_width.valueChanged.connect(self.change_width)
        width.addWidget(self.slider_width, 1)
        self.width_label = QLabel()
        self.width_label.setFixedWidth(42)
        self.width_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        width.addWidget(self.width_label)
        divider(lower)
        self.background = ToolbarCombo()
        for key in ('transparent', 'white', 'dark', 'grid', 'ruled', 'dots', 'axes', 'staff', 'image'):
            self.background.addItem('', key)
        self.background.activated.connect(self.select_background)
        lower.addWidget(self.background)
        pages = row(lower)
        button(pages, 'previous', lambda: canvas.goto(canvas.index - 1))
        self.counter = QLabel()
        self.counter.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pages.addWidget(self.counter)
        button(pages, 'next', lambda: canvas.goto(canvas.index + 1))
        new = row(lower)
        button(new, 'new', canvas.new_page)
        exports = row(lower)
        button(exports, 'save', canvas.save_canvas, 'PNG').setProperty('export', True)
        button(exports, 'pdf', canvas.save_pdf, 'PDF').setProperty('export', True)
        self.language_combo = ToolbarCombo()
        for code, name in LANGUAGE_NAMES.items():
            self.language_combo.addItem(name, code)
        self.language_combo.activated.connect(lambda i: canvas.set_language(self.language_combo.itemData(i)))
        lower.addWidget(self.language_combo)
        self.system_theme = SystemTheme(self)
        self.system_theme.on_change = self.refresh_icons
        self.refresh_icons()
        self.fit_height(QGuiApplication.primaryScreen().availableGeometry().height())
        self.retranslate_ui()

    def fit_height(self, height):
        # Fifteen button and combo rows, two colour rows and the width slider.
        size = max(22, min(49, (height - 106) // 17))
        if getattr(self, '_sizing', None) == (size, self.compact):
            return
        self._sizing = (size, self.compact)
        for btn in self.actions.values():
            btn.setFixedHeight(size)
            btn.setIconSize(QSize(20, 20) if size < 28 else QSize(23, 23))
        for btn in self.swatches:
            btn.setFixedHeight(min(size, 36))
        self.slider_width.setFixedHeight(min(size, 34))
        for combo in (self.background, self.language_combo):
            combo.setFixedHeight(size)
        self.extra.layout().activate()
        self.rail_layout.invalidate()
        self.rail_layout.activate()
        self.layout().invalidate()
        self.layout().activate()

    def refresh_icons(self):
        for key, btn in self.actions.items():
            if key == 'collapse' and self.compact:
                key = 'expand'
            if key not in self.icons:
                continue
            icon = QIcon()
            for state, color in ((QIcon.State.Off, '#e2e8f6' if self.system_theme.dark else '#293448'),
                                 (QIcon.State.On, '#ffffff')):
                svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
                       f'<path d="{self.icons[key]}" fill="none" stroke="{color}" '
                       'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>')
                pixmap = QPixmap(48, 48)
                pixmap.fill(Qt.GlobalColor.transparent)
                painter = QPainter(pixmap)
                QSvgRenderer(svg.encode()).render(painter)
                painter.end()
                icon.addPixmap(pixmap, QIcon.Mode.Normal, state)
            btn.setIcon(icon)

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
        for name in self.tools:
            self.actions[name].setChecked(name == active)
        self.btn_pointer.setText(' ' + c.t('pointer'))
        self.btn_pen.setText(' ' + c.t('pen'))
        self.btn_new.setText('+  ' + c.t('new'))
        self.btn_color.setIcon(self.swatch(c.current_color))
        self.counter.setText(f'{c.index + 1} / {len(c.pages)}')
        self.btn_previous.setEnabled(c.index > 0)
        self.btn_next.setEnabled(c.index + 1 < len(c.pages))
        self.background.setCurrentIndex(self.background.findData(c.page.background))
        self.btn_undo.setEnabled(bool(c.shapes))
        self.btn_redo.setEnabled(bool(c.redo_stack))
        self.btn_collapse.setToolTip(c.t('expand' if self.compact else 'collapse'))
        self.btn_collapse.setAccessibleName(self.btn_collapse.toolTip())
        if c.tracked_screen:
            c.fit_toolbar(c.tracked_screen.availableGeometry())

    def toggle_compact(self):
        self.compact = not self.compact
        self.extra.setVisible(not self.compact)
        self.refresh_icons()
        self.refresh()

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
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.toolbar.move(area.left() + 14, area.center().y() - self.toolbar.height() // 2)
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
            self.tracked_screen.availableGeometryChanged.disconnect(self.fit_toolbar)
        self.tracked_screen = screen
        if screen is not None:
            screen.geometryChanged.connect(self.fit_screen)
            screen.availableGeometryChanged.connect(self.fit_toolbar)
            self.fit_screen(screen.geometry())

    def fit_screen(self, geometry):
        self.setGeometry(geometry)
        self.fit_toolbar(self.tracked_screen.availableGeometry())

    def fit_toolbar(self, geometry):
        self.toolbar.fit_height(geometry.height())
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

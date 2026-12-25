"""Exercise the real Qt drawing pipeline with synthetic pointer input."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication, QMessageBox
from main import Canvas


class CanvasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        env = patch.dict(os.environ, XDG_CONFIG_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.c = Canvas()
        self.addCleanup(self.c.close_application)
        self.app.processEvents()

    def stroke(self, tool, start=QPoint(20, 64), end=QPoint(110, 64)):
        self.c.toolbar.set_mode(tool)
        QTest.mousePress(self.c, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(self.c, (start + end) / 2)
        QTest.mouseRelease(self.c, Qt.MouseButton.LeftButton, pos=end)
        self.app.processEvents()

    def test_marker_and_laser(self):
        self.stroke('marker')
        image = self.c.render_page(self.c.page)
        self.assertAlmostEqual(image.pixelColor(60, 64).alpha(), 92, delta=1)
        self.stroke('laser')
        self.assertEqual(self.c.render_page(self.c.page), image)
        self.assertEqual(len(self.c.shapes), 1)

    def test_eraser_and_clear_preserve_background(self):
        c = self.c
        c.set_background('grid')
        base = c.render_page(c.page)
        self.stroke('pen')
        drawing = c.render_page(c.page)
        self.assertNotEqual(base, drawing)
        self.stroke('eraser')
        self.assertEqual(base, c.render_page(c.page))
        c.undo()
        self.assertEqual(drawing, c.render_page(c.page))
        with patch('main.QMessageBox.question', return_value=QMessageBox.StandardButton.Yes):
            c.clear_canvas()
        self.assertEqual(base, c.render_page(c.page))
        c.undo()
        self.assertEqual(drawing, c.render_page(c.page))
        c.redo()
        self.assertEqual(base, c.render_page(c.page))

    def test_page_history_and_image(self):
        c = self.c
        image = QImage(40, 60, QImage.Format.Format_RGB32)
        image.fill(QColor('#3466a8'))
        self.assertTrue(c.set_background('image', image))
        self.assertFalse(c.set_background('image', QImage()))
        self.stroke('triangle', end=QPoint(130, 130))
        first = c.render_page(c.page)
        c.undo()
        c.new_page()
        self.assertFalse(c.redo_stack)
        self.assertEqual(c.page.background, 'white')
        self.stroke('line')
        c.goto(0)
        c.redo()
        self.assertEqual(first, c.render_page(c.page))
        c.goto(1)
        self.assertEqual(c.shapes[0]['type'], 'line')
        self.assertEqual(c.toolbar.counter.text(), '2 / 2')

    def test_pointer_and_languages(self):
        c = self.c
        c.set_background('dark')
        self.stroke('pen')
        c.toolbar.set_mode('pointer')
        self.assertTrue(c.windowHandle().flags() & Qt.WindowType.WindowTransparentForInput)
        self.assertEqual(c.grab().toImage().pixelColor(60, 64).alpha(), 0)
        c.toolbar.set_mode('pen')
        self.assertEqual(c.grab().toImage().pixelColor(60, 64).alpha(), 255)
        for language in ('es','tr','en'):
            c.set_language(language)
            for mode in c.toolbar.tools:
                c.toolbar.set_mode(mode)
                self.app.processEvents()
                self.assertLessEqual(c.toolbar.width(), 800)
        c.toolbar.toggle_compact()
        self.assertFalse(c.toolbar.background.isVisible())
        c.toolbar.toggle_compact()
        self.assertTrue(c.toolbar.background.isVisible())

    def test_vertical_toolbar_fits_and_collapses(self):
        toolbar = self.c.toolbar
        for height in (480, 600, 720, 768, 1080):
            toolbar.fit_height(height)
            self.app.processEvents()
            self.assertLessEqual(toolbar.width(), 150)
            self.assertLessEqual(toolbar.height(), height)
            self.assertGreater(toolbar.height(), toolbar.width())
            self.assertLess(toolbar.btn_pointer.y(), toolbar.btn_pen.y())
            self.assertLess(toolbar.btn_pen.y(), toolbar.btn_marker.y())
            bottom = toolbar.language_combo.mapTo(toolbar, toolbar.language_combo.rect().bottomLeft())
            self.assertTrue(toolbar.rect().contains(bottom))
        toolbar.fit_height(self.c.tracked_screen.availableGeometry().height())
        original = toolbar.size()
        toolbar.btn_collapse.click()
        self.assertLess(toolbar.height(), original.height())
        self.assertTrue(toolbar.btn_undo.isVisible())
        self.assertFalse(toolbar.background.isVisible())
        toolbar.btn_collapse.click()
        self.assertEqual(toolbar.size(), original)

    def test_templates_text_and_exports(self):
        c = self.c
        for name in ('white','grid','dots','ruled','axes','staff','dark'):
            c.set_background(name)
            self.assertEqual(c.render_page(c.page).pixelColor(100,100).alpha(),255)
        c.toolbar.set_mode('text')
        with patch('main.QInputDialog.getMultiLineText', return_value=('Ders 1', True)):
            QTest.mouseClick(c, Qt.MouseButton.LeftButton, pos=QPoint(20, 20))
        self.assertEqual(c.shapes[0]['text'], 'Ders 1')
        with patch('main.QFileDialog.getSaveFileName', return_value=(str(self.dir/'page'), '')):
            c.save_canvas()
        self.assertFalse(QImage(str(self.dir/'page.png')).isNull())
        c.new_page()
        self.stroke('arrow')
        path = self.dir/'ders.pdf'
        self.assertTrue(c.export_pdf(str(path)))
        self.assertTrue(path.read_bytes().startswith(b'%PDF'))
        if shutil.which('pdfinfo'):
            info = subprocess.check_output(['pdfinfo', path], text=True, env=dict(os.environ, LC_ALL='C'))
            self.assertRegex(info, r'Pages:\s+2\b')


if __name__ == '__main__':
    unittest.main()
